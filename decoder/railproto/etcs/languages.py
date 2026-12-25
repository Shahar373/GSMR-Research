"""The languages of the system versions, each derived from the tables of issue 3.6.0 by the differences the SRS prints.

    1.0, 1.1   SUBSET-026-6 issue 3.6.0, 6.5.1.5 to 6.5.1.7: exceptions for X = 1. Issue 2.3.0 defined 1.0 originally and
               is named where it goes beyond chapter 6.
    2.0, 2.1   issue 3.6.0, unchanged
    2.2, 2.3   issue 4.0.0, chapters 7 and 8 with the exceptions of 6.5.2.3
    3.0        issue 4.0.0, chapters 7 and 8

A session uses one version. If RBC and train differ only in Y, the lower one counts, also for what the train sends
[SUBSET-026-V400, 6.5.2.3.2 to 6.5.2.3.8].
"""

from __future__ import annotations

from dataclasses import replace
from functools import cache

from .schema import (_AXLE, _POSITION, ANY, B, BALISE, BR, COMMON_OPTIONAL, FROM_RIU_GENERAL, MESSAGES, OPAQUE, RBC, RIU, S,
                     TEXT, TRACK_PACKETS, TRAIN_PACKETS, _SUIT, _TEXT_HEAD, _TEXT_LEVEL, _TRACTION, Language, Repeat, When, _m, _p,
                     _profile, _t, variables)  # fmt: skip

VERSIONS = ("1.0", "1.1", "2.0", "2.1", "2.2", "2.3", "3.0")
V230, V360, V400 = "SUBSET-026-V230", "SUBSET-026-V360", "SUBSET-026-V400"


def _changed(base: dict, *new, without=()) -> dict:
    out = {n: d for n, d in base.items() if n not in without}
    out |= {d.number: d for d in new}
    return dict(sorted(out.items()))


def _with(base: dict, number: int, **changes):
    return replace(base[number], **changes)


# ---- X = 2, issue 3.6.0
def _version_2_1() -> Language:
    return Language("2.1", V360, variables(), TRACK_PACKETS, TRAIN_PACKETS, MESSAGES)


def _version_2_0() -> Language:
    return replace(_version_2_1(), version="2.0", messages=_changed(MESSAGES, _with(MESSAGES, 159, required=((3,),))))  # 6.5.2.3.2.2


# ---- X = 1
_STATIC_1 = ("D_STATIC", "V_STATIC", "Q_FRONT", Repeat(("NC_DIFF", "V_DIFF")))
_AXLE_1 = (*_AXLE[:3], Repeat(("M_AXLELOAD", "V_AXLELOAD")))
_SUIT_1 = (  # issue 2.3.0 lets a loading gauge follow; 6.5.1.7.6 forbids that value in packet 70
    "D_SUITABILITY", "Q_SUITABILITY", When("Q_SUITABILITY", (0,), ("M_LOADINGGAUGE",)),
    When("Q_SUITABILITY", (1,), ("M_AXLELOAD",)), When("Q_SUITABILITY", (2,), ("M_TRACTION",)),
)  # fmt: skip
_TEXT_1 = (
    S, "Q_TEXTCLASS", "Q_TEXTDISPLAY", "D_TEXTDISPLAY", "M_MODETEXTDISPLAY", *_TEXT_LEVEL,
    "L_TEXTDISPLAY", "T_TEXTDISPLAY", "M_MODETEXTDISPLAY", *_TEXT_LEVEL, "Q_TEXTCONFIRM",
)  # fmt: skip
_MODE_1 = ("D_MAMODE", "M_MAMODE", "V_MAMODE", "L_MAMODE", "L_ACKMAMODE")
# Packets for messages with optional content: listed in 6.5.1.6.6 or in 8.4.4.4.1.1 of issue 2.3.0
_COMMON_1 = (3, 5, 39, 51, 41, 42, 44, 45, 57, 58, 65, 66, 68, 70, 71, 72, 76, 79, 131, 138, 139, 140, 203, 206, 207, 239)


def _version_1(version: str) -> Language:
    t, k, m = TRACK_PACKETS, TRAIN_PACKETS, MESSAGES
    national = tuple(v for v in t[3].body[4:] if v != "V_NVLIMSUPERV")
    before_curves = ("V_NVSHUNT", "V_NVSTFF", "V_NVONSIGHT", "V_NVUNFIT", "V_NVREL", "D_NVROLL", "Q_NVSRBKTRG", "Q_NVEMRRLS",
                     "V_NVALLOWOVTRP", "V_NVSUPOVTRP", "D_NVOVTRP", "T_NVOVTRP", "D_NVPOTRP", "M_NVCONTACT", "T_NVCONTACT", "M_NVDERUN",
                     "D_NVSTFF", "Q_NVDRIVER_ADHES")  # fmt: skip
    curves = ("Q_NVGUIPERM", "Q_NVSBFBPERM", "Q_NVINHSMICPERM", "A_NVMAXREDADH1", "A_NVMAXREDADH2", "A_NVMAXREDADH3", "M_NVAVADH",
              "M_NVEBCL", "Q_NVKINT", national[-1])  # fmt: skip
    track = _changed(
        t,
        _with(t, 3, clause="6.5.1.5.4", body=(S, "D_VALIDNV", Repeat(("NID_C",)), *before_curves)),
        _with(t, 27, clause="6.5.1.5.6", body=(S, *_STATIC_1, Repeat(_STATIC_1))),
        _with(t, 39, clause="6.5.1.5.7", body=(S, "D_TRACTION", "M_TRACTION")),
        _with(t, 44, clause="6.5.1.5.9", body=("NID_XUSER", OPAQUE)),
        _with(t, 51, clause="6.5.1.5.10", body=(S, "Q_TRACKINIT", When("Q_TRACKINIT", (0,), (*_AXLE_1, Repeat(_AXLE_1))))),
        _with(t, 70, clause="6.5.1.5.14", body=_profile(_SUIT_1)),
        _with(t, 72, clause="6.5.1.5.15", body=(*_TEXT_1, "L_TEXT", TEXT)),
        _with(t, 76, clause=f"{V230}, 7.4.2.24", body=(*_TEXT_1, "Q_TEXT")),
        _with(t, 79, clause="6.5.1.5.17", body=(S, *_POSITION, Repeat(_POSITION))),
        _with(t, 80, clause="6.5.1.5.18", body=(S, *_MODE_1, Repeat(_MODE_1))),
        _p(200, "6.5.1.5.21", "Virtual Balise Cover marker", "סמן כיסוי בליסה וירטואלי", B, "NID_VBCMK"),
        _p(203, "6.5.1.5.22", "National Values for braking curves", "ערכים לאומיים לעקומות בלימה", BR, *curves),
        _p(206, "6.5.1.5.23", "Track Condition", "תנאי מסילה", ANY, *_profile(("D_TRACKCOND", "L_TRACKCOND", "M_TRACKCONDBC"))),
        _p(207, "6.5.1.5.24", "Route Suitability Data", "נתוני התאמת מסלול", ANY, *_profile(_SUIT)),
        _p(239, "6.5.1.5.25", "Track Condition Change of traction system", "תנאי מסילה: שינוי מערכת הנעה", ANY, S, "D_TRACTION", *_TRACTION),
        without=(0, 13, 40, 52, 64, 69, 88, 143, 180, 181),
    )
    train = _changed(
        k,
        _with(k, 11, clause="6.5.1.5.25.2", body=("NID_OPERATIONAL", "NC_TRAIN", "L_TRAIN", "V_MAXTRAIN", "M_LOADINGGAUGE", "M_AXLELOAD",
                                                  "M_AIRTIGHT", Repeat(("M_TRACTION",)), Repeat(("NID_NTC",)))),
        without=(2, 5),
    )  # fmt: skip
    common = _COMMON_1
    messages = _changed(
        m,
        _with(m, 3, optional=(21, 27, 49, 80, *common)),
        _with(m, 9, optional=(80,)),
        _with(m, 15, clause="6.5.1.6.7", body=("NID_EM", S, "Q_DIR", "D_EMERGENCYSTOP")),
        _with(m, 24, optional=tuple(dict.fromkeys((21, 27, *common, 254)))),
        _with(m, 28, optional=tuple(dict.fromkeys((49, *common)))),
        _with(m, 33, optional=(21, 27, 49, 80, *common)),
        _with(m, 34, clause="6.5.1.6.8", body=(S, "Q_DIR", "D_TAFDISPLAY", "L_TAFDISPLAY")),
        _with(m, 37, optional=(21, 27, 49, 80, *common)),
        _m(38, f"{V230}, 8.7.16", "Initiation of a communication session", "פתיחת שיחת תקשורת", media=(RBC, RIU)),
        _with(m, 132, clause="6.5.1.6.6.3", body=("Q_TRACKDEL",)),
        _with(m, 136, optional=(4, 44)),
        _with(m, 157, optional=(4, 44)),
        _with(m, 159, clause=f"{V230}, 8.6.17", required=(), optional=(3,)),  # required by 6.5.1.6.6.5, optional in issue 2.3.0
        without=(158,),
    )
    return Language(version, V360, variables("variables_x1.json"), track, train, messages, frozenset({6, 44, 65, 66, 145, 200, 254}), 200,
                    dict.fromkeys((2, 6, 135, 145, 200, 203, 206, 207, 239), "1.1"))  # 6.5.1.7.1 to 6.5.1.7.4  # fmt: skip


# ---- issue 4.0.0
_COMMON_4 = tuple(sorted({*COMMON_OPTIONAL, 31, 32, 67, 73, 74} - {72, 76}))
_SM_OPTIONAL = (3, 5, 31, 39, 40, 44, 45, 51, 58, 64, 65, 66, 67, 68, 69, 71, 73, 74, 79, 88, 131, 140)
_SUIT_4 = (*_SUIT[:3], When("Q_SUITABILITY", (1,), ("M_LINEAXLELOADCAT",)), _SUIT[4])
_CONSIST = tuple(f"L_CONSIST{side}ENGINE{kind}" for side in ("FRONT", "REAR") for kind in ("NOM", "MIN", "MAX"))


def _report_4(body: tuple) -> tuple:
    return tuple("Q_INTEGRITY" if x == "Q_LENGTH" else When("Q_INTEGRITY", x.values, x.body) if isinstance(x, When) and x.name == "Q_LENGTH" else x
                 for x in body)  # fmt: skip


def _version_3_0() -> Language:
    t, k, m = TRACK_PACKETS, TRAIN_PACKETS, MESSAGES
    track = _changed(
        t,
        _with(t, 15, en="Level 2 Movement Authority", he="הרשאת תנועה לרמה 2"),
        _p(31, "7.4.2.7.1", "RBC transition order for an RBC interfaced to FRMCS only", "הוראת מעבר ל-RBC המחובר ל-FRMCS בלבד", BR,
           S, "D_RBCTR", "NID_C", "NID_RBC", "Q_SLEEPSESSION"),
        _p(32, "7.4.2.7.2", "Session Management for an RBC interfaced to FRMCS only", "ניהול שיחה עם RBC המחובר ל-FRMCS בלבד", BR,
           "Q_RBC", "NID_C", "NID_RBC", "Q_SLEEPSESSION"),
        _with(t, 42, en="Session Management for an RBC interfaced to GSM-R", he="ניהול שיחה עם RBC המחובר ל-GSM-R"),
        _with(t, 45, en="Radio Network transition order", he="הוראת מעבר רשת רדיו", body=("Q_NETWORKTYPE", When("Q_NETWORKTYPE", (1, 2), ("NID_MN",)))),
        _with(t, 64, en="Inhibition of revocable TSRs from balises in level 2", he="השבתת הגבלות זמניות מבליסות ברמה 2"),
        _with(t, 66, media=BR),
        _with(t, 67, media=BR),
        _with(t, 70, body=_profile(_SUIT_4)),
        _p(73, "7.4.2.23", "Plain text message", "הודעת טקסט חופשי", BR, *_TEXT_HEAD, "L_TEXT", TEXT),
        _p(74, "7.4.2.24", "Fixed text message", "הודעת טקסט קבועה", BR, *_TEXT_HEAD, "Q_TEXT"),
        _with(t, 90, en="Track Ahead Free up to level 2 transition location", he="מסילה פנויה עד נקודת המעבר לרמה 2"),
        _with(t, 131, en="RBC transition order for an RBC interfaced to GSM-R", he="הוראת מעבר ל-RBC המחובר ל-GSM-R"),
        without=(72, 76),
    )  # fmt: skip
    train = _changed(
        k,
        _with(k, 0, body=_report_4(k[0].body)),
        _with(k, 1, body=_report_4(k[1].body)),
        _with(k, 9, en="Level 2 transition information", he="מידע על מעבר לרמה 2"),
        _t(10, "7.4.3.4.3", "Safe consist length information for Supervised Manoeuvre", "אורך הרכב הבטוח לתמרון מפוקח",
           "Q_SAFECONSISTLENGTH", When("Q_SAFECONSISTLENGTH", (1,), _CONSIST), media=(RBC,)),
        _t(12, "7.4.3.5.1", "Default train data for Supervised Manoeuvre", "נתוני רכבת ברירת מחדל לתמרון מפוקח",
           "NC_CDTRAIN", "NC_TRAIN", "V_MAXTRAIN", "M_LOADINGGAUGE", "M_AXLELOADCAT", "M_AIRTIGHT", "N_AXLE", Repeat(_TRACTION), media=(RBC,)),
        without=(3,),
    )  # fmt: skip
    general = tuple(dict.fromkeys((21, 27, *_COMMON_4, *FROM_RIU_GENERAL)))
    messages = _changed(
        m,
        _with(m, 3, optional=(21, 27, 49, 80, *_COMMON_4)),
        _m(4, "8.7.2.1", "SM Authorisation", "הרשאת תמרון מפוקח", "T_TRAIN", S, "D_REF", "V_SM", required=((15,), (21,), (27,)), optional=_SM_OPTIONAL),
        _m(5, "8.7.2.2", "SM Refused", "בקשת תמרון מפוקח נדחתה", "T_TRAIN"),
        _m(7, "8.7.3.1", "Acknowledgement of safe consist length information for SM", "אישור מידע על אורך הרכב הבטוח", "T_TRAIN"),
        _with(m, 24, optional=general),
        _with(m, 33, optional=(21, 27, 49, 80, *_COMMON_4)),
        _with(m, 37, optional=tuple(n for n in m[37].optional if n != 66)),
        replace(_m(38, "8.7.16", "Acknowledgement of session establishment", "אישור יצירת השיחה", media=(RBC, RIU)), located=False),
        _m(131, "8.6.2.1", "Request for Supervised Manoeuvre", "בקשת תמרון מפוקח", required=((0, 1), (10,)), optional=(12,)),
        _m(133, "8.6.3.1", "Safe consist length information for Supervised Manoeuvre", "מידע על אורך הרכב הבטוח לתמרון מפוקח", required=((0, 1), (10,))),
        _with(m, 150, body=("Q_DESK",)),
        _with(m, 157, body=("Q_STATUSLRBG",), optional=(4, 5, 10, 11, 44)),
        _with(m, 159, required=((2,),)),
    )  # fmt: skip
    return Language("3.0", V400, variables("variables_v400.json"), track, train, messages)


def _version_2_3() -> Language:
    new = _version_3_0()
    t, m = new.track_packets, new.messages
    track = _changed(
        t,
        _with(t, 45, clause="6.5.2.3.13.1", body=("NID_MN",)),
        _with(t, 51, clause="6.5.2.3.12.1"),
        _with(t, 67, clause="6.5.1.5.12.1", media=(BALISE,)),  # by 6.5.2.3.9.1
        _with(t, 70, clause="6.5.2.3.12.2", body=TRACK_PACKETS[70].body),
        _p(245, "6.5.2.3.16.2", "Radio Network type", "סוג רשת הרדיו", (BALISE, RBC, RIU), "Q_NETWORKTYPE"),
    )
    common = tuple(sorted({*_COMMON_4, 245} - {67}))  # 6.5.2.3.18.1
    messages = _changed(
        m,
        _with(m, 3, optional=(21, 27, 49, 80, *common)),
        _with(m, 4, optional=(*_SM_OPTIONAL, 245)),
        _with(m, 24, optional=tuple(dict.fromkeys((21, 27, *common, *FROM_RIU_GENERAL)))),
        _with(m, 33, optional=(21, 27, 49, 80, *common)),
    )
    return replace(new, version="2.3", variables=variables("variables_v400.json", "variables_v400_x2.json"), track_packets=track, messages=messages)


def _version_2_2() -> Language:
    new = _version_2_3()
    m = new.messages
    common = tuple(sorted({*_COMMON_4} - {31, 32, 67}))  # 6.5.2.3.15.1
    messages = _changed(
        m,
        _with(m, 3, optional=(21, 27, 49, 80, *common)),
        _with(m, 24, optional=tuple(dict.fromkeys((21, 27, *common, *FROM_RIU_GENERAL)))),
        _with(m, 33, optional=(21, 27, 49, 80, *common)),
        _with(m, 150, clause="6.5.1.6.6.3.2", body=()),
        _with(m, 157, optional=(4, 5, 11, 44)),  # 6.5.2.3.6.3
        without=(4, 5, 7, 38, 131, 133),  # 6.5.2.3.7.1, 6.5.2.3.8.1
    )
    return replace(new, version="2.2", variables=variables("variables_v400.json", "variables_v400_x2.json", "variables_v400_2.2.json"),
                   track_packets=_changed(new.track_packets, without=(31, 32, 245)), train_packets=_changed(new.train_packets, without=(10, 12)),
                   messages=messages)  # fmt: skip


@cache
def language(version: str) -> Language:
    if version not in VERSIONS:
        raise KeyError(version)
    if version[0] == "1":
        return _version_1(version)
    return {"2.0": _version_2_0, "2.1": _version_2_1, "2.2": _version_2_2, "2.3": _version_2_3, "3.0": _version_3_0}[version]()


def for_version(version: str) -> Language | None:
    """The language to use for a version, or None if no published document defines its content.

    3.1 and higher are "reserved for future use (this is a valid value)" and differ from 3.0 in Y only, so what 3.0 knows
    stays valid [SUBSET-026-V400, 3.17.3.11]. 1.2 to 1.15 and 2.4 to 2.15 are "not valid" [SUBSET-026-V400, 7.5.1.79].
    """
    if version in VERSIONS:
        return language(version)
    return language("3.0") if version.startswith("3.") else None
