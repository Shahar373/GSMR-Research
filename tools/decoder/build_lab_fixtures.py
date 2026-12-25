#!/usr/bin/env python3
"""Assemble the lab fixtures in decoder/fixtures/lab-etcs.json from the rows below.

The rows (name:bits=value) were typed from the packet tables of SUBSET-026-7 and the message tables of SUBSET-026-8. This
file must not import the packet definitions of the decoder: it only concatenates bits and counts lengths ("?"). All values,
identities and texts are invented. ``--check`` compares the file with the rows instead of writing it.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "decoder" / "fixtures" / "lab-etcs.json"

BALISE = "Q_UPDOWN:1=1 M_VERSION:7=33 Q_MEDIA:1=0 N_PIG:3=0 N_TOTAL:3=0 M_DUP:2=0 M_MCOUNT:8=255 NID_C:10=999 NID_BG:14=77 Q_LINK:1=1"
LOOP = "Q_UPDOWN:1=1 M_VERSION:7=33 Q_MEDIA:1=1 NID_C:10=999 NID_LOOP:14=5"
END = "NID_PACKET:8=255"


def down(number: int) -> str:
    return f"NID_PACKET:8={number} Q_DIR:2=1 L_PACKET:13=?"


def up(number: int) -> str:
    return f"NID_PACKET:8={number} L_PACKET:13=?"


def version(raw: int) -> str:
    """The telegram header with another system version."""
    return BALISE.replace("M_VERSION:7=33", f"M_VERSION:7={raw}")


def track_message(number: int) -> str:
    return f"NID_MESSAGE:8={number} L_MESSAGE:10=? T_TRAIN:32=12345 M_ACK:1=0 NID_LRBG:24=16367693"  # 999-77


def train_message(number: int) -> str:
    return f"NID_MESSAGE:8={number} L_MESSAGE:10=? T_TRAIN:32=12345 NID_ENGINE:24=4242"


def text(s: str) -> str:
    return f"L_TEXT:8={len(s)} " + " ".join(f"X_TEXT:8={b}" for b in s.encode("latin-1"))


ACCEPTED = {"verdict": "ACCEPTED", "issues": []}
NV = ("V_NVSHUNT:7=6 V_NVSTFF:7=8 V_NVONSIGHT:7=6 V_NVLIMSUPERV:7=20 V_NVUNFIT:7=20 V_NVREL:7=8 D_NVROLL:15=2 Q_NVSBTSMPERM:1=1 "
      "Q_NVEMRRLS:1=0 Q_NVGUIPERM:1=0 Q_NVSBFBPERM:1=0 Q_NVINHSMICPERM:1=0 V_NVALLOWOVTRP:7=0 V_NVSUPOVTRP:7=6 D_NVOVTRP:15=200 "
      "T_NVOVTRP:8=60 D_NVPOTRP:15=200 M_NVCONTACT:2=2 T_NVCONTACT:8=255 M_NVDERUN:1=1 D_NVSTFF:15=32767 Q_NVDRIVER_ADHES:1=0 "
      "A_NVMAXREDADH1:6=20 A_NVMAXREDADH2:6=14 A_NVMAXREDADH3:6=14 Q_NVLOCACC:6=12 M_NVAVADH:5=0 M_NVEBCL:4=9 ")  # fmt: skip

# id, container, declared version, note, rows, expectation. "values" are (variable, occurrence, value, unit, meaning).
FIXTURES = [
    ("p3-braking-factors", "BALISE", "", "Packet 3 with all three correction factor tables and nested iterations",
     f"""{BALISE} {down(3)} Q_SCALE:2=1 D_VALIDNV:15=300 NID_C:10=999 N_ITER:5=1 NID_C:10=998 {NV}
     Q_NVKINT:1=1 Q_NVKVINTSET:2=1 A_NVP12:6=18 A_NVP23:6=22 V_NVKVINT:7=0 M_NVKVINT:7=45 M_NVKVINT:7=48
     N_ITER:5=1 V_NVKVINT:7=20 M_NVKVINT:7=40 M_NVKVINT:7=44
     N_ITER:5=1 Q_NVKVINTSET:2=1 A_NVP12:6=16 A_NVP23:6=20 V_NVKVINT:7=0 M_NVKVINT:7=43 M_NVKVINT:7=46
     N_ITER:5=1 V_NVKVINT:7=24 M_NVKVINT:7=39 M_NVKVINT:7=42
     L_NVKRINT:5=0 M_NVKRINT:5=18 N_ITER:5=1 L_NVKRINT:5=6 M_NVKRINT:5=17 M_NVKTINT:5=20 {END}""",
     ACCEPTED | {"values": [["D_VALIDNV", 1, 300.0, "m", ""], ["V_NVSHUNT", 1, 30, "km/h", ""], ["A_NVP12", 1, 0.9, "m/s²", ""],
                            ["M_NVKVINT", 1, 0.9, "", ""], ["L_NVKRINT", 2, 200, "m", ""], ["NID_BG", 1, 77, "", ""]]}),
    ("p5-other-country", "BALISE", "", "Linking with a second group in another country",
     f"""{BALISE} {down(5)} Q_SCALE:2=0 D_LINK:15=1500 Q_NEWCOUNTRY:1=0 NID_BG:14=78 Q_LINKORIENTATION:1=1 Q_LINKREACTION:2=2 Q_LOCACC:6=5
     N_ITER:5=1 D_LINK:15=9000 Q_NEWCOUNTRY:1=1 NID_C:10=998 NID_BG:14=1 Q_LINKORIENTATION:1=0 Q_LINKREACTION:2=0 Q_LOCACC:6=5 {END}""",
     ACCEPTED | {"values": [["D_LINK", 1, 150.0, "m", ""], ["D_LINK", 2, 900.0, "m", ""], ["NID_C", 2, 998, "", ""], ["Q_LOCACC", 1, 5, "m", ""]]}),
    ("p13-sr-list", "LOOP", "", "Staff Responsible distance information with a list of groups",
     f"""{LOOP} {down(13)} Q_SCALE:2=1 Q_NEWCOUNTRY:1=1 NID_C:10=998 NID_BG:14=10 Q_NEWCOUNTRY:1=1 NID_C:10=998 NID_BG:14=11 D_SR:15=400
     N_ITER:5=2 Q_NEWCOUNTRY:1=0 NID_BG:14=12 D_SR:15=350 Q_NEWCOUNTRY:1=1 NID_C:10=997 NID_BG:14=13 D_SR:15=300 {END}""",
     ACCEPTED | {"values": [["D_SR", 1, 400.0, "m", ""], ["D_SR", 3, 300.0, "m", ""], ["NID_C", 4, 997, "", ""]]}),
    ("p27-categories", "BALISE", "", "Static speed profile with train categories in two sections",
     f"""{BALISE} {down(27)} Q_SCALE:2=1 D_STATIC:15=0 V_STATIC:7=32 Q_FRONT:1=0 N_ITER:5=0
     N_ITER:5=2 D_STATIC:15=1200 V_STATIC:7=20 Q_FRONT:1=1 N_ITER:5=2 Q_DIFF:2=0 NC_CDDIFF:4=3 V_DIFF:7=24 Q_DIFF:2=1 NC_DIFF:4=2 V_DIFF:7=16
     D_STATIC:15=3000 V_STATIC:7=127 Q_FRONT:1=0 N_ITER:5=0 {END}""",
     ACCEPTED | {"values": [["V_STATIC", 1, 160, "km/h", ""], ["V_DIFF", 1, 120, "km/h", ""], ["V_DIFF", 2, 80, "km/h", ""],
                            ["D_STATIC", 2, 1200.0, "m", ""], ["NC_CDDIFF", 1, None, "", "150 mm"]]}),
    ("p44-to-train", "BALISE", "", "Data for an application outside ETCS: identified, content left undecoded",
     f"{BALISE} {down(44)} NID_XUSER:9=300 *:20=699050 {END}", {"verdict": "ACCEPTED", "issues": ["UNDEFINED_CONTENT"], "values": [["NID_XUSER", 1, 300, "", ""]]}),
    ("p46-ntc", "BALISE", "", "Conditional level transition with a national system",
     f"{BALISE} {down(46)} M_LEVELTR:3=1 NID_NTC:8=22 N_ITER:5=2 M_LEVELTR:3=2 M_LEVELTR:3=1 NID_NTC:8=9 {END}", ACCEPTED),
    ("p49-other-country", "BALISE", "", "Shunting list with a group in another country",
     f"{BALISE} {down(49)} N_ITER:5=2 Q_NEWCOUNTRY:1=0 NID_BG:14=20 Q_NEWCOUNTRY:1=1 NID_C:10=998 NID_BG:14=21 {END}", ACCEPTED),
    ("p51-two-sections", "BALISE", "", "Axle load speed profile with two sections",
     f"""{BALISE} {down(51)} Q_SCALE:2=1 Q_TRACKINIT:1=0 D_AXLELOAD:15=100 L_AXLELOAD:15=400 Q_FRONT:1=0 N_ITER:5=1 M_AXLELOADCAT:7=0 V_AXLELOAD:7=20
     N_ITER:5=1 D_AXLELOAD:15=600 L_AXLELOAD:15=200 Q_FRONT:1=1 N_ITER:5=2 M_AXLELOADCAT:7=0 V_AXLELOAD:7=16 M_AXLELOADCAT:7=1 V_AXLELOAD:7=18 {END}""",
     ACCEPTED | {"values": [["V_AXLELOAD", 3, 90, "km/h", ""], ["M_AXLELOADCAT", 3, None, "", "HS17"], ["L_AXLELOAD", 2, 200.0, "m", ""]]}),
    ("p52-two-sections", "BALISE", "", "Permitted braking distance with a second section",
     f"""{BALISE} {down(52)} Q_SCALE:2=1 Q_TRACKINIT:1=0 D_PBD:15=800 Q_GDIR:1=0 G_PBDSR:8=5 Q_PBDSR:1=0 D_PBDSR:15=100 L_PBDSR:15=300
     N_ITER:5=1 D_PBD:15=900 Q_GDIR:1=1 G_PBDSR:8=3 Q_PBDSR:1=1 D_PBDSR:15=50 L_PBDSR:15=250 {END}""",
     ACCEPTED | {"values": [["D_PBD", 2, 900.0, "m", ""], ["G_PBDSR", 1, 5, "‰", ""]]}),
    ("p63-other-country", "RADIO", "2.1", "Staff Responsible authorisation with a list of groups in two countries",
     f"{track_message(2)} Q_SCALE:2=1 D_SR:15=2000 {down(63)} N_ITER:5=2 Q_NEWCOUNTRY:1=0 NID_BG:14=20 Q_NEWCOUNTRY:1=1 NID_C:10=998 NID_BG:14=21",
     ACCEPTED | {"values": [["D_SR", 1, 2000.0, "m", ""], ["NID_BG", 2, 21, "", ""]]}),
    ("p67-two-areas", "BALISE", "", "Track condition: big metal masses, two areas",
     f"{BALISE} {down(67)} Q_SCALE:2=0 D_TRACKCOND:15=500 L_TRACKCOND:15=100 N_ITER:5=1 D_TRACKCOND:15=900 L_TRACKCOND:15=70 {END}",
     ACCEPTED | {"values": [["L_TRACKCOND", 2, 7.0, "m", ""]]}),
    ("p70-all-kinds", "BALISE", "", "Route suitability with all three kinds of limits",
     f"""{BALISE} {down(70)} Q_SCALE:2=1 Q_TRACKINIT:1=0 D_SUITABILITY:15=500 Q_SUITABILITY:2=0 M_LINEGAUGE:8=3
     N_ITER:5=3 D_SUITABILITY:15=600 Q_SUITABILITY:2=1 M_AXLELOADCAT:7=1 D_SUITABILITY:15=700 Q_SUITABILITY:2=2 M_VOLTAGE:4=1 NID_CTRACTION:10=55
     D_SUITABILITY:15=800 Q_SUITABILITY:2=0 M_LINEGAUGE:8=1 {END}""",
     ACCEPTED | {"values": [["D_SUITABILITY", 4, 800.0, "m", ""], ["NID_CTRACTION", 1, 55, "", ""]]}),
    ("p72-ntc-text", "BALISE", "", "Plain text limited by national system, with confirmation and report",
     f"""{BALISE} {down(72)} Q_SCALE:2=1 Q_TEXTCLASS:2=1 Q_TEXTDISPLAY:1=1 D_TEXTDISPLAY:15=100 M_MODETEXTDISPLAY:4=0 M_LEVELTEXTDISPLAY:3=1 NID_NTC:8=22
     L_TEXTDISPLAY:15=200 T_TEXTDISPLAY:10=30 M_MODETEXTDISPLAY:4=0 M_LEVELTEXTDISPLAY:3=1 NID_NTC:8=22
     Q_TEXTCONFIRM:2=1 Q_CONFTEXTDISPLAY:1=0 Q_TEXTREPORT:1=1 NID_TEXTMESSAGE:8=7 NID_C:10=999 NID_RBC:14=1 {text("Lab text ä")} {END}""",
     ACCEPTED | {"values": [["X_TEXT", 10, "ä", "", ""], ["T_TEXTDISPLAY", 1, 30, "s", ""]]}),
    ("p76-ntc-text", "BALISE", "", "Fixed text limited by national system",
     f"""{BALISE} {down(76)} Q_SCALE:2=1 Q_TEXTCLASS:2=0 Q_TEXTDISPLAY:1=0 D_TEXTDISPLAY:15=100 M_MODETEXTDISPLAY:4=0 M_LEVELTEXTDISPLAY:3=1 NID_NTC:8=22
     L_TEXTDISPLAY:15=200 T_TEXTDISPLAY:10=1023 M_MODETEXTDISPLAY:4=0 M_LEVELTEXTDISPLAY:3=1 NID_NTC:8=22 Q_TEXTCONFIRM:2=0 Q_TEXT:8=0 {END}""", ACCEPTED),
    ("p79-other-country", "BALISE", "", "Geographical position with groups in two countries",
     f"""{BALISE} {down(79)} Q_SCALE:2=1 Q_NEWCOUNTRY:1=1 NID_C:10=998 NID_BG:14=30 D_POSOFF:15=10 Q_MPOSITION:1=1 M_POSITION:24=123456
     N_ITER:5=1 Q_NEWCOUNTRY:1=1 NID_C:10=997 NID_BG:14=31 D_POSOFF:15=20 Q_MPOSITION:1=0 M_POSITION:24=654321 {END}""",
     ACCEPTED | {"values": [["M_POSITION", 1, 123456, "m", ""], ["D_POSOFF", 2, 20.0, "m", ""]]}),
    ("p90-other-country", "BALISE", "", "Track ahead free up to a group in another country",
     f"{BALISE} {down(90)} Q_NEWCOUNTRY:1=1 NID_C:10=998 NID_BG:14=40 {END}", ACCEPTED),
    ("p136-other-country", "LOOP", "", "Infill location reference in another country",
     f"{LOOP} {down(136)} Q_NEWCOUNTRY:1=1 NID_C:10=998 NID_BG:14=41 {END}", ACCEPTED),
    ("p1-train-integrity", "RADIO", "2.1", "Position report from two groups with a confirmed train length",
     f"""{train_message(136)} {up(1)} Q_SCALE:2=1 NID_LRBG:24=16367693 NID_PRVLRBG:24=16367692 D_LRBG:15=150 Q_DIRLRBG:2=1 Q_DLRBG:2=1
     L_DOUBTOVER:15=5 L_DOUBTUNDER:15=6 Q_LENGTH:2=1 L_TRAININT:15=400 V_TRAIN:7=24 Q_DIRTRAIN:2=1 M_MODE:4=0 M_LEVEL:3=3""",
     ACCEPTED | {"values": [["V_TRAIN", 1, 120, "km/h", ""], ["L_TRAININT", 1, 400, "m", ""], ["NID_LRBG", 1, "999-77", "", "NID_C 999, NID_BG 77"],
                            ["M_MODE", 1, None, "", "Full Supervision"], ["M_LEVEL", 1, None, "", "Level 2"]]}),
    ("p44-to-track", "RADIO", "2.1", "Application data from the train",
     f"""{train_message(136)} {up(0)} Q_SCALE:2=1 NID_LRBG:24=16367693 D_LRBG:15=150 Q_DIRLRBG:2=1 Q_DLRBG:2=1 L_DOUBTOVER:15=5 L_DOUBTUNDER:15=6
     Q_LENGTH:2=0 V_TRAIN:7=0 Q_DIRTRAIN:2=1 M_MODE:4=6 M_LEVEL:3=3 {up(44)} NID_XUSER:9=300 *:13=4095""", {"verdict": "ACCEPTED", "issues": ["UNDEFINED_CONTENT"]}),
    ("m24-text-boundary", "RADIO", "2.1", "The longest text, 255 characters",
     f"""{track_message(24)} {down(72)} Q_SCALE:2=1 Q_TEXTCLASS:2=1 Q_TEXTDISPLAY:1=0 D_TEXTDISPLAY:15=0 M_MODETEXTDISPLAY:4=15 M_LEVELTEXTDISPLAY:3=5
     L_TEXTDISPLAY:15=32767 T_TEXTDISPLAY:10=1023 M_MODETEXTDISPLAY:4=15 M_LEVELTEXTDISPLAY:3=5 Q_TEXTCONFIRM:2=0 {text("x" * 255)}""", ACCEPTED),
    # faults
    ("bad-length-short", "BALISE", "", "L_PACKET one bit too short, so the following packet starts at the wrong bit",
     f"{BALISE} NID_PACKET:8=137 Q_DIR:2=1 L_PACKET:13=23 Q_STOPLX:1=0 {END}", {"verdict": "REJECTED", "issues": ["PACKET_LENGTH", "TRUNCATED"]}),
    ("bad-length-long", "BALISE", "", "L_PACKET eight bits too long",
     f"{BALISE} NID_PACKET:8=137 Q_DIR:2=1 L_PACKET:13=32 Q_STOPLX:1=1 *:8=0 {END}", {"verdict": "REJECTED", "issues": ["PACKET_LENGTH"]}),
    ("unknown-packet", "BALISE", "", "Packet number without a definition, skipped by its length",
     f"{BALISE} {down(200)} *:11=1365 {down(137)} Q_STOPLX:1=0 {END}", {"verdict": "REJECTED", "issues": ["UNKNOWN_PACKET"]}),
    ("unknown-packet-newer", "BALISE", "", "The same with system version 3.1: to be ignored, not an error",
     f"{version(49)} {down(200)} *:11=1365 {down(137)} Q_STOPLX:1=0 {END}", {"verdict": "ACCEPTED", "issues": ["UNKNOWN_PACKET", "VERSION_NEWER"]}),
    ("version-1-5", "BALISE", "", "System version 1.5 does not exist: recognised and not decoded",
     f"{version(21)} {END}", {"verdict": "UNSUPPORTED", "issues": ["INVALID_VALUE", "VERSION_UNSUPPORTED"]}),
    ("version-4", "BALISE", "", "System version 4.0 is recognised and not decoded",
     f"{version(64)} {END}", {"verdict": "UNSUPPORTED", "issues": ["VERSION_UNSUPPORTED"]}),
    # other system versions
    ("v11-p203-factors", "BALISE", "", "System version 1.1, packet 203 with correction factors for passenger trains",
     f"""{version(17)} {down(203)} Q_NVGUIPERM:1=0 Q_NVSBFBPERM:1=1 Q_NVINHSMICPERM:1=0 A_NVMAXREDADH1:6=20 A_NVMAXREDADH2:6=14 A_NVMAXREDADH3:6=14
     M_NVAVADH:5=0 M_NVEBCL:4=9 Q_NVKINT:1=1 Q_NVKVINTSET:2=1 A_NVP12:6=18 A_NVP23:6=22 V_NVKVINT:7=0 M_NVKVINT:7=45 M_NVKVINT:7=48
     N_ITER:5=1 V_NVKVINT:7=20 M_NVKVINT:7=40 M_NVKVINT:7=44
     N_ITER:5=1 Q_NVKVINTSET:2=0 V_NVKVINT:7=0 M_NVKVINT:7=43 N_ITER:5=1 V_NVKVINT:7=24 M_NVKVINT:7=39
     L_NVKRINT:5=0 M_NVKRINT:5=18 N_ITER:5=1 L_NVKRINT:5=6 M_NVKRINT:5=17 M_NVKTINT:5=20 {END}""",
     ACCEPTED | {"values": [["A_NVP12", 1, 0.9, "m/s²", ""], ["M_NVKVINT", 5, 0.86, "", ""], ["V_NVKVINT", 2, 100, "km/h", ""]]}),
    ("v11-p206", "BALISE", "", "System version 1.1, packet 206 with two areas",
     f"""{version(17)} {down(206)} Q_SCALE:2=1 Q_TRACKINIT:1=0 D_TRACKCOND:15=500 L_TRACKCOND:15=100 M_TRACKCONDBC:4=0
     N_ITER:5=1 D_TRACKCOND:15=900 L_TRACKCOND:15=70 M_TRACKCONDBC:4=1 {END}""", ACCEPTED | {"values": [["D_TRACKCOND", 2, 900.0, "m", ""]]}),
    ("v11-p207", "BALISE", "", "System version 1.1, packet 207 with all three kinds of limits",
     f"""{version(17)} {down(207)} Q_SCALE:2=1 Q_TRACKINIT:1=0 D_SUITABILITY:15=500 Q_SUITABILITY:2=0 M_LINEGAUGE:8=3
     N_ITER:5=2 D_SUITABILITY:15=600 Q_SUITABILITY:2=1 M_AXLELOADCAT:7=1 D_SUITABILITY:15=700 Q_SUITABILITY:2=2 M_VOLTAGE:4=1 NID_CTRACTION:10=55 {END}""",
     ACCEPTED | {"values": [["D_SUITABILITY", 3, 700.0, "m", ""], ["NID_CTRACTION", 1, 55, "", ""]]}),
    ("v11-packet-in-1-0", "BALISE", "", "Packet 206 in a telegram of version 1.0: defined for 1.1 only",
     f"{version(16)} {down(206)} Q_SCALE:2=1 Q_TRACKINIT:1=1 D_TRACKINIT:15=500 {END}", {"verdict": "ACCEPTED", "issues": ["PACKET_VERSION"]}),
    ("v23-p245", "BALISE", "", "System version 2.3, packet 245", f"{version(35)} {down(245)} Q_NETWORKTYPE:2=1 {END}", ACCEPTED),
    ("v23-p31-p32", "BALISE", "", "System version 2.3, transition and session with a centre on FRMCS",
     f"""{version(35)} {down(31)} Q_SCALE:2=1 D_RBCTR:15=800 NID_C:10=999 NID_RBC:14=5 Q_SLEEPSESSION:1=0
     {down(32)} Q_RBC:1=1 NID_C:10=999 NID_RBC:14=5 Q_SLEEPSESSION:1=1 {END}""", ACCEPTED | {"values": [["D_RBCTR", 1, 800.0, "m", ""], ["NID_RBC", 2, 5, "", ""]]}),
    ("v30-p31", "BALISE", "", "System version 3.0, transition to a centre on FRMCS",
     f"{version(48)} {down(31)} Q_SCALE:2=0 D_RBCTR:15=800 NID_C:10=999 NID_RBC:14=5 Q_SLEEPSESSION:1=0 {END}", ACCEPTED | {"values": [["D_RBCTR", 1, 80.0, "m", ""]]}),
    ("v30-p0-ntc", "RADIO", "3.0", "Position report of version 3.0 at level NTC with a confirmed train length",
     f"""{train_message(136)} {up(0)} Q_SCALE:2=1 NID_LRBG:24=16367693 D_LRBG:15=150 Q_DIRLRBG:2=1 Q_DLRBG:2=1 L_DOUBTOVER:15=5 L_DOUBTUNDER:15=6
     Q_INTEGRITY:2=1 L_TRAININT:15=400 V_TRAIN:7=24 Q_DIRTRAIN:2=1 M_MODE:5=0 M_LEVEL:3=1 NID_NTC:8=22""",
     ACCEPTED | {"values": [["L_TRAININT", 1, 400, "m", ""], ["NID_NTC", 1, 22, "", ""]]}),
    ("unknown-message", "RADIO", "2.1", "Message number without a definition",
     "NID_MESSAGE:8=99 L_MESSAGE:10=? T_TRAIN:32=1 *:22=5", {"verdict": "UNSUPPORTED", "issues": ["UNKNOWN_MESSAGE"]}),
    ("missing-packet", "RADIO", "2.1", "Movement authority without packet 15", track_message(3), {"verdict": "REJECTED", "issues": ["PACKET_MISSING"]}),
    ("m159-version-2-0", "RADIO", "2.0", "Session established by a system version 2.0 centre",
     f"{train_message(159)} {up(3)} N_ITER:5=1 NID_RADIO:64=11065344362832461823", None),
    ("spare-scale", "BALISE", "", "Spare value of Q_SCALE: distances have no value",
     f"{BALISE} {down(141)} Q_GDIR:1=0 G_TSR:8=10 {down(67)} Q_SCALE:2=3 D_TRACKCOND:15=500 L_TRACKCOND:15=100 N_ITER:5=0 {END}",
     {"verdict": "REJECTED", "issues": ["INVALID_VALUE"], "values": [["D_TRACKCOND", 1, None, "", "unknown, Q_SCALE is spare"]]}),
]  # fmt: skip


def build(rows_text: str) -> tuple[list[list], int]:
    """Parse the rows and fill in the lengths."""
    rows = []
    for item in rows_text.split():
        name, bits, value = re.fullmatch(r"([A-Z0-9_]+|\*):(\d+)=(\d+|\?)", item).groups()
        rows.append(["(undefined content)" if name == "*" else name, int(bits), None if value == "?" else int(value)])
    total = sum(r[1] for r in rows)
    for k, r in enumerate(rows):
        if r[2] is None and r[0] == "L_MESSAGE":
            r[2] = (total + 7) // 8
        elif r[2] is None:  # up to the row before the next packet
            start = k - 1 if rows[k - 1][0] == "NID_PACKET" else k - 2
            following = next((n for n in range(k, len(rows)) if rows[n][0] == "NID_PACKET"), len(rows))
            r[2] = sum(x[1] for x in rows[start:following])
    return rows, total


def document() -> dict:
    vectors = []
    for ident, kind, version, note, text_rows, expect in FIXTURES:
        rows, bits = build(text_rows)
        for name, n, raw in rows:
            if raw >> n:
                raise ValueError(f"{ident}: {name}")
        stream = "".join(f"{raw:0{n}b}" for _, n, raw in rows)
        if kind == "RADIO":
            stream += "0" * (-len(stream) % 8)
            bits = len(stream)
        data = int(stream + "0" * (-len(stream) % 8), 2).to_bytes((len(stream) + 7) // 8, "big")
        vectors.append({"id": f"lab-{ident}", "kind": kind, "note": note, "bit_length": bits, "hex": data.hex(), "rows": rows, "expect": expect or ACCEPTED}
                       | ({"system_version": version} if version else {}))  # fmt: skip
    return {"schema": "railproto-fixture/1",
            "defaults": {"origin": "LAB_GENERATED", "plaintext": True, "authorisation": "invented data, assembled by this project",
                         "source": {"document": "tools/decoder/build_lab_fixtures.py", "structure": "SUBSET-026-V360"}}, "vectors": vectors}  # fmt: skip


def main() -> int:
    d = document()
    text_out = json.dumps(d | {"vectors": []}, indent=1, ensure_ascii=False).removesuffix("[]\n}") + "[\n" + ",\n".join(
        json.dumps(v, separators=(",", ":"), ensure_ascii=False) for v in d["vectors"]) + "\n]}\n"  # fmt: skip
    if "--check" in sys.argv:
        return OUT.read_text(encoding="utf-8") != text_out
    OUT.write_text(text_out, encoding="utf-8")
    print(f"{len(d['vectors'])} fixtures")
    return 0


if __name__ == "__main__":
    sys.exit(main())
