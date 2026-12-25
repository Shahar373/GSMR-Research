"""Structure of ETCS packets and messages as data, with the clause that defines each one.

This file holds the language of system versions 2.0 and 2.1. Source: SUBSET-026-7 and -8, issue 3.6.0, and SUBSET-026-6
issue 3.6.0 for exchanges with trackside of version 2.0. ``languages.py`` derives the other versions from it.
Texts are our own short descriptions. ``tools/decoder/check_srs.py`` compares these tables with the published document.
A clause that names a document ("SUBSET-026-V230, 8.7.16") overrides the document of the language.

A body is a tuple of
    "NAME"            a variable
    When(name, values, body)   the body follows only if the last value of ``name`` is in ``values``
    Repeat(body)      N_ITER, then the body that many times
    TEXT              X_TEXT, as often as the last L_TEXT says
    OPAQUE            the rest of the packet has no definition in this specification
"""

from __future__ import annotations

import json
from collections.abc import Collection
from dataclasses import dataclass, field
from functools import cache
from importlib import resources

SPEC = "SUBSET-026-V360"
TEXT, OPAQUE = object(), object()
TO_TRAIN, TO_TRACK = "TO_TRAIN", "TO_TRACK"
BALISE, LOOP, RBC, RIU = "BALISE", "LOOP", "RBC", "RIU"
ANY = (BALISE, LOOP, RBC, RIU)


@dataclass(frozen=True, slots=True)
class VariableDef:
    name: str
    bits: int
    clause: str
    kind: str  # number, distance, signed_distance, enum, bitset, digits, version, balise_group, char, kr_length
    en: str
    he: str
    step: float = 1
    unit: str = ""
    max: int | None = None
    values: dict[int, str] | None = None
    spare: tuple[tuple[int, int], ...] = ()
    none: str | None = None  # bitset without any bit; None if that is a spare value


@cache
def variables(*files: str) -> dict[str, VariableDef]:
    """Variables of issue 3.6.0, changed by the entries of further files, which list only what differs."""
    merged: dict[str, dict] = {}
    for f in ("variables_v360.json", *files):
        doc = json.loads(resources.files(__package__).joinpath(f).read_text(encoding="utf-8"))
        for name in doc.get("withdrawn", ()):
            del merged[name]
        for name, d in doc["variables"].items():
            merged[name] = {**merged.get(name, {}), **d}
    out = {}
    for name, d in merged.items():
        d["values"] = {int(k): v for k, v in d.get("values", {}).items()}
        d["spare"] = tuple(tuple(r) for r in d.get("spare", ()))
        out[name] = VariableDef(name=name, **d)
    return out


@dataclass(frozen=True, slots=True)
class When:
    name: str
    values: Collection[int]
    body: tuple


@dataclass(frozen=True, slots=True)
class Repeat:
    body: tuple


@dataclass(frozen=True, slots=True)
class PacketDef:
    number: int
    direction: str
    clause: str
    en: str
    he: str
    media: tuple[str, ...]
    body: tuple
    plain: bool = False  # without Q_DIR and L_PACKET [7.3.3.5]
    chapter: str = "7"

    @property
    def header(self) -> tuple[str, ...]:
        if self.plain:
            return ("NID_PACKET",)
        return ("NID_PACKET", "Q_DIR", "L_PACKET") if self.direction == TO_TRAIN else ("NID_PACKET", "L_PACKET")


@dataclass(frozen=True, slots=True)
class MessageDef:
    number: int
    direction: str
    clause: str
    en: str
    he: str
    media: tuple[str, ...]
    body: tuple[str, ...] = ()
    required: tuple[tuple[int, ...], ...] = ()  # one packet of each tuple must be present
    optional: tuple[int, ...] = ()
    located: bool = True  # the header refers to a balise group

    @property
    def header(self) -> tuple[str, ...]:
        if self.direction == TO_TRACK:
            return ("NID_MESSAGE", "L_MESSAGE", "T_TRAIN", "NID_ENGINE")
        return ("NID_MESSAGE", "L_MESSAGE", "T_TRAIN", "M_ACK", *(("NID_LRBG",) if self.located else ()))


S = "Q_SCALE"
_GROUP = ("Q_NEWCOUNTRY", When("Q_NEWCOUNTRY", (1,), ("NID_C",)), "NID_BG")
_SECTION = ("Q_SECTIONTIMER", When("Q_SECTIONTIMER", (1,), ("T_SECTIONTIMER", "D_SECTIONTIMERSTOPLOC")))
_MA = (
    "V_EMA", "T_EMA", Repeat(("L_SECTION", *_SECTION)), "L_ENDSECTION", *_SECTION,
    "Q_ENDTIMER", When("Q_ENDTIMER", (1,), ("T_ENDTIMER", "D_ENDTIMERSTARTLOC")),
    "Q_DANGERPOINT", When("Q_DANGERPOINT", (1,), ("D_DP", "V_RELEASEDP")),
    "Q_OVERLAP", When("Q_OVERLAP", (1,), ("D_STARTOL", "T_OL", "D_OL", "V_RELEASEOL")),
)  # fmt: skip
_KV = ("V_NVKVINT", "M_NVKVINT", When("Q_NVKVINTSET", (1,), ("M_NVKVINT",)))
_KV_SET = ("Q_NVKVINTSET", When("Q_NVKVINTSET", (1,), ("A_NVP12", "A_NVP23")), *_KV, Repeat(_KV))
_DIFF = ("Q_DIFF", When("Q_DIFF", (0,), ("NC_CDDIFF",)), When("Q_DIFF", (1, 2), ("NC_DIFF",)), "V_DIFF")
_STATIC = ("D_STATIC", "V_STATIC", "Q_FRONT", Repeat(_DIFF))
_AXLE = ("D_AXLELOAD", "L_AXLELOAD", "Q_FRONT", Repeat(("M_AXLELOADCAT", "V_AXLELOAD")))
_LEVEL = ("M_LEVELTR", When("M_LEVELTR", (1,), ("NID_NTC",)))
_PBD = ("D_PBD", "Q_GDIR", "G_PBDSR", "Q_PBDSR", "D_PBDSR", "L_PBDSR")
_TRACTION = ("M_VOLTAGE", When("M_VOLTAGE", range(1, 16), ("NID_CTRACTION",)))
_SUIT = (
    "D_SUITABILITY", "Q_SUITABILITY", When("Q_SUITABILITY", (0,), ("M_LINEGAUGE",)),
    When("Q_SUITABILITY", (1,), ("M_AXLELOADCAT",)), When("Q_SUITABILITY", (2,), _TRACTION),
)  # fmt: skip
_TEXT_LEVEL = ("M_LEVELTEXTDISPLAY", When("M_LEVELTEXTDISPLAY", (1,), ("NID_NTC",)))
_TEXT_HEAD = (
    S, "Q_TEXTCLASS", "Q_TEXTDISPLAY", "D_TEXTDISPLAY", "M_MODETEXTDISPLAY", *_TEXT_LEVEL,
    "L_TEXTDISPLAY", "T_TEXTDISPLAY", "M_MODETEXTDISPLAY", *_TEXT_LEVEL, "Q_TEXTCONFIRM",
    When("Q_TEXTCONFIRM", (1, 2, 3), (
        "Q_CONFTEXTDISPLAY", "Q_TEXTREPORT", When("Q_TEXTREPORT", (1,), ("NID_TEXTMESSAGE", "NID_C", "NID_RBC")))),
)  # fmt: skip
_POSITION = (*_GROUP, "D_POSOFF", "Q_MPOSITION", "M_POSITION")
_MODE = ("D_MAMODE", "M_MAMODE", "V_MAMODE", "L_MAMODE", "L_ACKMAMODE", "Q_MAMODE")
_LINK = ("D_LINK", *_GROUP, "Q_LINKORIENTATION", "Q_LINKREACTION", "Q_LOCACC")


def _profile(entry: tuple) -> tuple:
    """A profile that is either empty or has a first element and further ones."""
    return (S, "Q_TRACKINIT", When("Q_TRACKINIT", (1,), ("D_TRACKINIT",)), When("Q_TRACKINIT", (0,), (*entry, Repeat(entry))))


def _report(*previous: str) -> tuple:
    return (S, "NID_LRBG", *previous, "D_LRBG", "Q_DIRLRBG", "Q_DLRBG", "L_DOUBTOVER", "L_DOUBTUNDER", "Q_LENGTH",
            When("Q_LENGTH", (1, 2), ("L_TRAININT",)), "V_TRAIN", "Q_DIRTRAIN", "M_MODE", "M_LEVEL",
            When("M_LEVEL", (1,), ("NID_NTC",)))  # fmt: skip


def _p(number, clause, en, he, media, *body, plain=False):
    return PacketDef(number, TO_TRAIN, clause, en, he, media, body, plain)


def _t(number, clause, en, he, *body, media=(RBC, RIU), chapter="7"):
    return PacketDef(number, TO_TRACK, clause, en, he, media, body, chapter=chapter)


B, BR = (BALISE,), (BALISE, RBC)
TRACK_PACKETS = {p.number: p for p in (
    _p(0, "7.4.2.0", "Virtual Balise Cover marker", "סמן כיסוי בליסה וירטואלי", B, "NID_VBCMK", plain=True),
    _p(2, "7.4.2.1", "System Version order", "הוראת גרסת מערכת", B, "M_VERSION"),
    _p(3, "7.4.2.1.1", "National Values", "ערכים לאומיים", BR,
       S, "D_VALIDNV", "NID_C", Repeat(("NID_C",)), "V_NVSHUNT", "V_NVSTFF", "V_NVONSIGHT", "V_NVLIMSUPERV", "V_NVUNFIT",
       "V_NVREL", "D_NVROLL", "Q_NVSBTSMPERM", "Q_NVEMRRLS", "Q_NVGUIPERM", "Q_NVSBFBPERM", "Q_NVINHSMICPERM",
       "V_NVALLOWOVTRP", "V_NVSUPOVTRP", "D_NVOVTRP", "T_NVOVTRP", "D_NVPOTRP", "M_NVCONTACT", "T_NVCONTACT", "M_NVDERUN",
       "D_NVSTFF", "Q_NVDRIVER_ADHES", "A_NVMAXREDADH1", "A_NVMAXREDADH2", "A_NVMAXREDADH3", "Q_NVLOCACC", "M_NVAVADH",
       "M_NVEBCL", "Q_NVKINT",
       When("Q_NVKINT", (1,), (*_KV_SET, Repeat(_KV_SET), "L_NVKRINT", "M_NVKRINT", Repeat(("L_NVKRINT", "M_NVKRINT")),
                               "M_NVKTINT"))),
    _p(5, "7.4.2.2", "Linking", "קישור בין קבוצות בליסות", ANY, S, *_LINK, Repeat(_LINK)),
    _p(6, "7.4.2.2.1", "Virtual Balise Cover order", "הוראת כיסוי בליסה וירטואלי", B,
       "Q_VBCO", "NID_VBCMK", "NID_C", When("Q_VBCO", (1,), ("T_VBC",))),
    _p(12, "7.4.2.3", "Level 1 Movement Authority", "הרשאת תנועה לרמה 1", (BALISE, LOOP, RIU), S, "V_MAIN", *_MA),
    _p(13, "7.4.2.3.1", "Staff Responsible distance information from loop", "מרחק נסיעה באחריות הצוות, מלולאה", (LOOP,),
       S, *_GROUP, *_GROUP, "D_SR", Repeat((*_GROUP, "D_SR"))),
    _p(15, "7.4.2.4", "Level 2/3 Movement Authority", "הרשאת תנועה לרמות 2 ו-3", (RBC,), S, *_MA),
    _p(16, "7.4.2.5", "Repositioning Information", "עדכון מיקום", B, S, "L_SECTION"),
    _p(21, "7.4.2.6", "Gradient Profile", "פרופיל שיפועים", ANY,
       S, "D_GRADIENT", "Q_GDIR", "G_A", Repeat(("D_GRADIENT", "Q_GDIR", "G_A"))),
    _p(27, "7.4.2.7", "International Static Speed Profile", "פרופיל מהירות סטטי בין-לאומי", ANY, S, *_STATIC, Repeat(_STATIC)),
    _p(39, "7.4.2.8", "Track Condition Change of traction system", "תנאי מסילה: שינוי מערכת הנעה", ANY,
       S, "D_TRACTION", *_TRACTION),
    _p(40, "7.4.2.8.1", "Track Condition Change of allowed current consumption", "תנאי מסילה: שינוי צריכת הזרם המותרת", ANY,
       S, "D_CURRENT", "M_CURRENT"),
    _p(41, "7.4.2.9", "Level Transition Order", "הוראת מעבר רמה", ANY,
       S, "D_LEVELTR", *_LEVEL, "L_ACKLEVELTR", Repeat((*_LEVEL, "L_ACKLEVELTR"))),
    _p(42, "7.4.2.10", "Session Management", "ניהול שיחה עם RBC", BR, "Q_RBC", "NID_C", "NID_RBC", "NID_RADIO", "Q_SLEEPSESSION"),
    _p(44, "7.4.2.11", "Data used by applications outside ERTMS/ETCS", "נתונים ליישומים שמחוץ ל-ERTMS/ETCS", ANY,
       "NID_XUSER", When("NID_XUSER", (102,), ("NID_NTC",)), OPAQUE),
    _p(45, "7.4.2.11.1", "Radio Network registration", "רישום לרשת רדיו", (BALISE, RBC, RIU), "NID_MN"),
    _p(46, "7.4.2.11.2", "Conditional Level Transition Order", "הוראת מעבר רמה מותנית", B, *_LEVEL, Repeat(_LEVEL)),
    _p(49, "7.4.2.12", "List of balises for SH Area", "רשימת בליסות לאזור עיתוק", ANY, Repeat(_GROUP)),
    _p(51, "7.4.2.13", "Axle Load Speed Profile", "פרופיל מהירות לפי עומס סרן", ANY, *_profile(_AXLE)),
    _p(52, "7.4.2.13.1", "Permitted Braking Distance Information", "מרחק בלימה מותר", ANY, *_profile(_PBD)),
    _p(57, "7.4.2.14", "Movement Authority Request Parameters", "פרמטרים לבקשת הרשאת תנועה", (RBC,),
       "T_MAR", "T_TIMEOUTRQST", "T_CYCRQST"),
    _p(58, "7.4.2.15", "Position Report Parameters", "פרמטרים לדיווח מיקום", (RBC,),
       S, "T_CYCLOC", "D_CYCLOC", "M_LOC", Repeat(("D_LOC", "Q_LGTLOC"))),
    _p(63, "7.4.2.16", "List of Balises in SR Authority", "רשימת בליסות בהרשאת SR", (RBC,), Repeat(_GROUP)),
    _p(64, "7.4.2.16.1", "Inhibition of revocable TSRs from balises in L2/3", "השבתת הגבלות זמניות מבליסות ברמה 2/3", (RBC,)),
    _p(65, "7.4.2.17", "Temporary Speed Restriction", "הגבלת מהירות זמנית", ANY, S, "NID_TSR", "D_TSR", "L_TSR", "Q_FRONT", "V_TSR"),
    _p(66, "7.4.2.18", "Temporary Speed Restriction Revocation", "ביטול הגבלת מהירות זמנית", ANY, "NID_TSR"),
    _p(67, "7.4.2.19", "Track Condition Big Metal Masses", "תנאי מסילה: גושי מתכת גדולים", B,
       S, "D_TRACKCOND", "L_TRACKCOND", Repeat(("D_TRACKCOND", "L_TRACKCOND"))),
    _p(68, "7.4.2.20", "Track Condition", "תנאי מסילה", ANY, *_profile(("D_TRACKCOND", "L_TRACKCOND", "M_TRACKCOND"))),
    _p(69, "7.4.2.20.1", "Track Condition Station Platforms", "תנאי מסילה: רציפי תחנה", ANY,
       *_profile(("D_TRACKCOND", "L_TRACKCOND", "M_PLATFORM", "Q_PLATFORM"))),
    _p(70, "7.4.2.21", "Route Suitability Data", "נתוני התאמת מסלול", ANY, *_profile(_SUIT)),
    _p(71, "7.4.2.22", "Adhesion Factor", "מקדם הידבקות", ANY, S, "D_ADHESION", "L_ADHESION", "M_ADHESION"),
    _p(72, "7.4.2.23", "Plain text message", "הודעת טקסט חופשי", BR, *_TEXT_HEAD, "L_TEXT", TEXT),
    _p(76, "7.4.2.24", "Fixed text message", "הודעת טקסט קבועה", BR, *_TEXT_HEAD, "Q_TEXT"),
    _p(79, "7.4.2.25", "Geographical Position Information", "מידע על מיקום גאוגרפי", BR, S, *_POSITION, Repeat(_POSITION)),
    _p(80, "7.4.2.26", "Mode profile", "פרופיל מצבים", ANY, S, *_MODE, Repeat(_MODE)),
    _p(88, "7.4.2.26.1", "Level Crossing information", "מידע על מפגש מסילתי", ANY,
       S, "NID_LX", "D_LX", "L_LX", "Q_LXSTATUS",
       When("Q_LXSTATUS", (1,), ("V_LX", "Q_STOPLX", When("Q_STOPLX", (1,), ("L_STOPLX",))))),
    _p(90, "7.4.2.26.2", "Track Ahead Free up to level 2/3 transition location", "מסילה פנויה עד נקודת המעבר לרמה 2/3", B, *_GROUP),
    _p(131, "7.4.2.27", "RBC transition order", "הוראת מעבר בין מרכזי RBC", BR,
       S, "D_RBCTR", "NID_C", "NID_RBC", "NID_RADIO", "Q_SLEEPSESSION"),
    _p(132, "7.4.2.28", "Danger for Shunting information", "מידע על סכנה לעיתוק", B, "Q_ASPECT"),
    _p(133, "7.4.2.29", "Radio infill area information", "מידע על אזור מידע משלים ברדיו", B,
       S, "Q_RIU", "NID_C", "NID_RIU", "NID_RADIO", "D_INFILL", "NID_C", "NID_BG"),
    _p(134, "7.4.2.30", "EOLM Packet", "חבילת EOLM: הודעה על לולאה", B, S, "NID_LOOP", "D_LOOP", "L_LOOP", "Q_LOOPDIR", "Q_SSCODE"),
    _p(135, "7.4.2.31", "Stop Shunting on desk opening", "הפסקת עיתוק בפתיחת עמדת נהיגה", B),
    _p(136, "7.4.2.32", "Infill location reference", "ייחוס מיקום למידע משלים", (BALISE, LOOP, RIU), *_GROUP),
    _p(137, "7.4.2.33", "Stop if in Staff Responsible", "עצירה במצב SR", B, "Q_SRSTOP"),
    _p(138, "7.4.2.34", "Reversing area information", "מידע על אזור נסיעה לאחור", ANY, S, "D_STARTREVERSE", "L_REVERSEAREA"),
    _p(139, "7.4.2.35", "Reversing supervision information", "פיקוח על נסיעה לאחור", ANY, S, "D_REVERSE", "V_REVERSE"),
    _p(140, "7.4.2.36", "Train running number from RBC", "מספר רכבת מה-RBC", (RBC,), "NID_OPERATIONAL"),
    _p(141, "7.4.2.37", "Default Gradient for Temporary Speed Restriction", "שיפוע ברירת מחדל להגבלות זמניות", B, "Q_GDIR", "G_TSR"),
    _p(143, "7.4.2.37.1", "Session Management with neighbouring Radio Infill Unit", "ניהול שיחה עם יחידת מידע משלים שכנה", (RIU,),
       "Q_RIU", "NID_C", "NID_RIU", "NID_RADIO"),
    _p(145, "7.4.2.37.2", "Inhibition of balise group message consistency reaction", "השבתת התגובה לשגיאת עקביות", B),
    _p(180, "7.4.2.37.3", "LSSMA display toggle order", "הוראת הצגה של המהירות המפוקחת הנמוכה", ANY,
       "Q_LSSMA", When("Q_LSSMA", (1,), ("T_LSSMA",))),
    _p(181, "7.4.2.37.4", "Generic LS function marker", "סמן כללי לפונקציית LS", B),
    _p(254, "7.4.2.38", "Default balise, loop or RIU information", "מידע ברירת מחדל של בליסה, לולאה או RIU", (BALISE, LOOP, RIU)),
    _p(255, "7.4.2.39", "End of Information", "סוף המידע", (BALISE, LOOP), plain=True),
)}  # fmt: skip

TRAIN_PACKETS = {p.number: p for p in (
    _t(0, "7.4.3.1", "Position Report", "דיווח מיקום", *_report()),
    _t(1, "7.4.3.2", "Position Report based on two balise groups", "דיווח מיקום לפי שתי קבוצות בליסות", *_report("NID_PRVLRBG")),
    _t(2, "7.4.3.3", "Onboard supported system versions", "גרסאות מערכת נתמכות ברכבת", "M_VERSION", Repeat(("M_VERSION",))),
    _t(3, "6.5.1.5.25.1", "On-board telephone numbers", "מספרי הטלפון של הציוד ברכבת", Repeat(("NID_RADIO",)), chapter="6"),
    _t(4, "7.4.3.4", "Error reporting", "דיווח שגיאה", "M_ERROR", media=(RBC,)),
    _t(5, "7.4.3.4.1", "Train running number", "מספר הרכבת", "NID_OPERATIONAL", media=(RBC,)),
    _t(9, "7.4.3.4.2", "Level 2/3 transition information", "מידע על מעבר לרמה 2/3", "NID_LTRBG", media=(RBC,)),
    _t(11, "7.4.3.5", "Validated train data", "נתוני רכבת מאומתים",
       "NC_CDTRAIN", "NC_TRAIN", "L_TRAIN", "V_MAXTRAIN", "M_LOADINGGAUGE", "M_AXLELOADCAT", "M_AIRTIGHT", "N_AXLE",
       Repeat(_TRACTION), Repeat(("NID_NTC",)), media=(RBC,)),
    _t(44, "7.4.3.6", "Data used by applications outside ERTMS/ETCS", "נתונים ליישומים שמחוץ ל-ERTMS/ETCS", "NID_XUSER", OPAQUE),
)}  # fmt: skip

# 8.4.4.4.1.1
COMMON_OPTIONAL = (3, 5, 39, 40, 51, 41, 42, 44, 45, 52, 57, 58, 64, 65, 66, 68, 69, 70, 71, 72, 76, 79, 88, 131, 138, 139, 140, 180)
FROM_RIU_GENERAL = (44, 45, 143, 180, 254)
_REPORT = ((0, 1),)
_R, _RR = (RBC,), (RBC, RIU)


def _m(number, clause, en, he, *body, media=_R, required=(), optional=()):
    return MessageDef(number, TO_TRAIN if number < 128 else TO_TRACK, clause, en, he, media, body, required, optional)


# 8.6 and 8.7; optional packets from 8.4.4.4.1 to 8.4.4.4.4
MESSAGES = {m.number: m for m in (
    _m(2, "8.7.1", "SR Authorisation", "הרשאת SR", S, "D_SR", optional=(63,)),
    _m(3, "8.7.2", "Movement Authority", "הרשאת תנועה", required=((15,),), optional=(21, 27, 49, 80, *COMMON_OPTIONAL)),
    _m(6, "8.7.3", "Recognition of exit from TRIP mode", "הכרה ביציאה ממצב TRIP"),
    _m(8, "8.7.4", "Acknowledgement of Train Data", "אישור נתוני רכבת", "T_TRAIN"),
    _m(9, "8.7.5", "Request to Shorten MA", "בקשה לקיצור הרשאת התנועה", required=((15,),), optional=(49, 80)),
    _m(15, "8.7.6", "Conditional Emergency Stop", "עצירת חירום מותנית", "NID_EM", S, "D_REF", "Q_DIR", "D_EMERGENCYSTOP"),
    _m(16, "8.7.7", "Unconditional Emergency Stop", "עצירת חירום בלתי מותנית", "NID_EM"),
    _m(18, "8.7.8", "Revocation of Emergency Stop", "ביטול עצירת חירום", "NID_EM"),
    _m(24, "8.7.9", "General message", "הודעה כללית", media=_RR,
       optional=tuple(dict.fromkeys((21, 27, *COMMON_OPTIONAL, *FROM_RIU_GENERAL)))),
    _m(27, "8.7.10", "SH Refused", "בקשת עיתוק נדחתה", "T_TRAIN"),
    _m(28, "8.7.11", "SH Authorised", "עיתוק אושר", "T_TRAIN", optional=(3, 44, 49)),
    _m(32, "8.7.12", "RBC/RIU System Version", "גרסת המערכת של RBC/RIU", "M_VERSION", media=_RR),
    _m(33, "8.7.13", "MA with Shifted Location Reference", "הרשאת תנועה עם נקודת ייחוס מוזזת", S, "D_REF", required=((15,),),
       optional=(21, 27, 49, 80, *COMMON_OPTIONAL)),
    _m(34, "8.7.14", "Track Ahead Free Request", "בקשת אישור שהמסילה לפנים פנויה", S, "D_REF", "Q_DIR", "D_TAFDISPLAY", "L_TAFDISPLAY"),
    _m(37, "8.7.15", "Infill MA", "הרשאת תנועה משלימה", media=(RIU,), required=((136,), (12,)),
       optional=(5, 21, 27, 39, 40, 41, 44, 49, 51, 52, 65, 66, 68, 69, 70, 71, 80, 88, 138, 139)),
    _m(39, "8.7.17", "Acknowledgement of termination of a communication session", "אישור סיום שיחת תקשורת", media=_RR),
    _m(40, "8.7.18", "Train Rejected", "הרכבת נדחתה"),
    _m(41, "8.7.19", "Train Accepted", "הרכבת התקבלה"),
    _m(43, "8.7.21", "SoM position report confirmed by RBC", "דיווח המיקום בתחילת הנסיעה אושר"),
    _m(45, "8.7.22", "Assignment of coordinate system", "הקצאת מערכת צירים", "Q_ORIENTATION"),
    _m(129, "8.6.1", "Validated Train Data", "נתוני רכבת מאומתים", required=(*_REPORT, (11,))),
    _m(130, "8.6.2", "Request for Shunting", "בקשת עיתוק", required=_REPORT),
    _m(132, "8.6.3", "MA Request", "בקשת הרשאת תנועה", "Q_MARQSTREASON", required=_REPORT, optional=(9,)),
    _m(136, "8.6.4", "Train Position Report", "דיווח מיקום רכבת", media=_RR, required=_REPORT, optional=(4, 5, 44)),
    _m(137, "8.6.5", "Request to shorten MA is granted", "הבקשה לקיצור ההרשאה אושרה", "T_TRAIN", required=_REPORT),
    _m(138, "8.6.6", "Request to shorten MA is rejected", "הבקשה לקיצור ההרשאה נדחתה", "T_TRAIN", required=_REPORT),
    _m(146, "8.6.7", "Acknowledgement", "אישור", "T_TRAIN", media=_RR),
    _m(147, "8.6.8", "Acknowledgement of Emergency Stop", "אישור עצירת חירום", "NID_EM", "Q_EMERGENCYSTOP", required=_REPORT),
    _m(149, "8.6.9", "Track Ahead Free Granted", "אושר שהמסילה לפנים פנויה", required=_REPORT),
    _m(150, "8.6.10", "End of Mission", "סיום משימה", required=_REPORT),
    _m(153, "8.6.11", "Radio infill request", "בקשת מידע משלים ברדיו", "NID_C", "NID_BG", "Q_INFILL", media=(RIU,), required=_REPORT),
    _m(154, "8.6.12", "No compatible version supported", "אין גרסה תואמת", media=_RR),
    _m(155, "8.6.13", "Initiation of a communication session", "פתיחת שיחת תקשורת", media=_RR),
    _m(156, "8.6.14", "Termination of a communication session", "סיום שיחת תקשורת", media=_RR),
    _m(157, "8.6.15", "SoM Position Report", "דיווח מיקום בתחילת נסיעה", "Q_STATUS", required=_REPORT, optional=(4, 5, 44)),
    _m(158, "8.6.16", "Text message acknowledged by driver", "הנהג אישר הודעת טקסט", "NID_TEXTMESSAGE", required=_REPORT),
    # 2.1: packet 2, or packet 3 from a train whose highest version is 2.0 [6.5.2.3.3.3]
    _m(159, "8.6.17", "Session Established", "השיחה נוצרה", media=_RR, required=((2, 3),)),
)}  # fmt: skip

BALISE_HEADER = ("Q_UPDOWN", "M_VERSION", "Q_MEDIA", "N_PIG", "N_TOTAL", "M_DUP", "M_MCOUNT", "NID_C", "NID_BG", "Q_LINK")  # 8.4.2.1
LOOP_HEADER = ("Q_UPDOWN", "M_VERSION", "Q_MEDIA", "NID_C", "NID_LOOP")  # 8.4.3.1

# Packets that a message may contain several times in the same direction [8.4.1.4, exceptions; 8.4.1.5.1]
REPEATABLE = {TO_TRAIN: {0, 6, 44, 65, 66, 88, 145, 254}, TO_TRACK: {44}}


# The same variable carries another name in another issue. Used when published rows are compared, never while decoding.
SYNONYMS = {"V_LOA": "V_EMA", "T_LOA": "T_EMA", "NID_STM": "NID_NTC", "Q_NVSRBKTRG": "Q_NVSBTSMPERM", "Q_INTEGRITY": "Q_LENGTH", "Q_STATUSLRBG": "Q_STATUS"}


@dataclass(frozen=True)
class Language:
    """Everything that depends on the system version."""

    version: str
    spec: str  # the issue whose text defines this version
    variables: dict[str, VariableDef]
    track_packets: dict[int, PacketDef]
    train_packets: dict[int, PacketDef]
    messages: dict[int, MessageDef]
    repeatable: frozenset[int] = frozenset(REPEATABLE[TO_TRAIN])
    first: int = 0  # packet that must open a telegram if it is used [8.4.2.3]
    since: dict[int, str] = field(default_factory=dict)  # packets that need a higher version of the same X

    def packets(self, direction: str) -> dict[int, PacketDef]:
        return self.track_packets if direction == TO_TRAIN else self.train_packets


def packets(direction: str) -> dict[int, PacketDef]:
    return TRACK_PACKETS if direction == TO_TRAIN else TRAIN_PACKETS
