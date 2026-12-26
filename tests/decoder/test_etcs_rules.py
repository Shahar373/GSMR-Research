"""Length, version, order and presence rules, each with the clause it comes from."""

import pytest
from build_lab_fixtures import BALISE, END, build, down, track_message, train_message, up
from railproto.etcs import decode, schema
from railproto.etcs.values import interpret
from railproto.fixtures import Row, assemble
from railproto.model import Severity, Verdict


def run(text, kind="BALISE", version="2.1"):
    data, bits = assemble([Row(*r) for r in build(text)[0]])
    return decode(data, kind, bit_length=None if kind == "RADIO" else bits, system_version=version)


def codes(r, severity=None):
    return [i.code for i in r.issues if severity in (None, i.severity)]


POSITION = (f"{up(0)} Q_SCALE:2=1 NID_LRBG:24=99 D_LRBG:15=150 Q_DIRLRBG:2=1 Q_DLRBG:2=1 L_DOUBTOVER:15=5 L_DOUBTUNDER:15=6 "
            "Q_LENGTH:2=0 V_TRAIN:7=0 Q_DIRTRAIN:2=1 M_MODE:4=0 M_LEVEL:3=3")  # fmt: skip
STOP = f"{down(137)} Q_STOPLX:1=0"
MA = f"{down(15)} Q_SCALE:2=1 V_EMA:7=0 T_EMA:10=1023 N_ITER:5=0 L_ENDSECTION:15=500 Q_SECTIONTIMER:1=0 Q_ENDTIMER:1=0 Q_DANGERPOINT:1=0 Q_OVERLAP:1=0"


def test_minimal_telegram():
    r = run(f"{BALISE} {STOP} {END}")
    assert r.verdict == Verdict.ACCEPTED and not r.issues and r.title == "Balise telegram, group 999-77, balise 1 of 1"


def test_packet_order_does_not_matter():  # 8.4.1.3
    a, b = run(f"{track_message(3)} {MA} {down(141)} Q_GDIR:1=0 G_TSR:8=10", "RADIO"), run(f"{track_message(3)} {down(141)} Q_GDIR:1=0 G_TSR:8=10 {MA}", "RADIO")
    assert codes(a) == codes(b)


def test_repeated_packet():  # 8.4.1.4
    assert codes(run(f"{BALISE} {STOP} {STOP} {END}")) == ["PACKET_REPEATED"]
    other = STOP.replace("Q_DIR:2=1", "Q_DIR:2=0")
    assert codes(run(f"{BALISE} {STOP} {other} {END}")) == []
    both = STOP.replace("Q_DIR:2=1", "Q_DIR:2=2")
    assert codes(run(f"{BALISE} {STOP} {both} {END}")) == ["PACKET_REPEATED"]
    revoke = f"{down(66)} NID_TSR:8=1"
    assert codes(run(f"{BALISE} {revoke} {revoke} {END}")) == []  # listed exception


def test_end_of_information():
    assert codes(run(f"{BALISE} {STOP}")) == ["END_MISSING"]
    r = run(f"{BALISE} {STOP} {END} *:40=1099511627775")
    assert r.verdict == Verdict.ACCEPTED and r.fields[-1].kind == "filler" and r.fields[-1].bit_length == 40


def test_direction_and_medium():
    assert codes(run(BALISE.replace("Q_UPDOWN:1=1", "Q_UPDOWN:1=0") + f" {END}")) == ["DIRECTION"]
    assert codes(run(BALISE.replace("Q_MEDIA:1=0", "Q_MEDIA:1=1") + f" {END}")) == ["MEDIUM"]
    assert codes(run(BALISE.replace("N_PIG:3=0", "N_PIG:3=1") + f" {END}")) == ["GROUP_POSITION"]
    assert codes(run(f"{BALISE} {MA} {END}")) == ["PACKET_MEDIUM"]  # packet 15 comes from an RBC only


def test_message_length():  # 8.4.4.2.1
    text = f"{track_message(3)} {MA}"
    good = run(text, "RADIO")
    assert good.verdict == Verdict.ACCEPTED
    for change in (-1, 1):
        r = run(text.replace("L_MESSAGE:10=?", f"L_MESSAGE:10={len(good.data) + change}"), "RADIO")
        assert "MESSAGE_LENGTH" in codes(r) and r.verdict == Verdict.REJECTED
    assert "MESSAGE_LENGTH" in codes(decode(good.data + b"\0", "RADIO"))


def test_packet_length_reaching_over_the_end():
    r = run(f"{BALISE} NID_PACKET:8=137 Q_DIR:2=1 L_PACKET:13=8191 Q_STOPLX:1=0 {END}")
    assert "TRUNCATED" in codes(r, Severity.ERROR)
    r = run(f"{BALISE} NID_PACKET:8=137 Q_DIR:2=1 L_PACKET:13=0 Q_STOPLX:1=0 {END}")
    assert codes(r) == ["PACKET_LENGTH"] and r.fields[-1].kind == "unparsed"


def test_packets_of_a_message():
    assert codes(run(track_message(3), "RADIO")) == ["PACKET_MISSING"]
    assert codes(run(f"{track_message(3)} {MA} {down(46)} M_LEVELTR:3=2 N_ITER:5=0", "RADIO")) == ["PACKET_MEDIUM", "PACKET_NOT_LISTED"]
    assert codes(run(train_message(136), "RADIO")) == ["PACKET_MISSING"]
    assert codes(run(f"{train_message(136)} {POSITION}", "RADIO")) == []


def test_session_established_depends_on_the_version():  # 6.5.2.3 and 8.6.17
    own, phones = f"{up(2)} M_VERSION:7=33 N_ITER:5=0", f"{up(3)} N_ITER:5=0"
    assert codes(run(f"{train_message(159)} {own}", "RADIO")) == []
    assert codes(run(f"{train_message(159)} {phones}", "RADIO", "2.0")) == []
    assert "PACKET_MISSING" in codes(run(f"{train_message(159)} {own}", "RADIO", "2.0"))


@pytest.mark.parametrize("version", ["0.1", "1.2", "1.15", "2.4", "2.15", "4.0", "7.15"])
def test_other_versions_are_not_guessed(version):
    r = run(track_message(3), "RADIO", version)
    assert r.verdict == Verdict.UNSUPPORTED and codes(r) == ["VERSION_UNSUPPORTED"]
    assert [x.kind for x in r.leaves()] == ["opaque"]
    x, y = map(int, version.split("."))
    r = run(BALISE.replace("M_VERSION:7=33", f"M_VERSION:7={x << 4 | y}") + f" {END}")
    assert r.verdict == Verdict.UNSUPPORTED and [f.name for f in r.leaves()] == ["Q_UPDOWN", "M_VERSION", "(undefined content)"]


def test_virtual_balise_cover_marker():  # 7.4.2.0 and 8.4.2.3
    marker = "NID_PACKET:8=0 NID_VBCMK:6=5"
    assert codes(run(f"{BALISE} {marker} {STOP} {END}")) == []
    assert codes(run(f"{BALISE} {STOP} {marker} {END}")) == ["PACKET_ORDER"]


def test_every_value_of_every_short_variable_has_a_meaning():
    """No value may be left without a definition: it is a number, a label or marked as spare."""
    for v in schema.variables().values():
        if v.bits <= 16:
            for raw in range(1 << v.bits):
                m = interpret(v, raw, 1)
                assert m.value is not None or m.text, (v.name, raw)


# Worked out by hand from the tables in 7.5. (variable, raw, Q_SCALE, value, unit, text, valid)
VALUES = [
    ("V_STATIC", 32, None, 160, "km/h", "", True),
    ("V_STATIC", 121, None, None, "", "spare value", False),
    ("D_LINK", 1234, 0, 123.4, "m", "", True),
    ("D_LINK", 1234, 1, 1234.0, "m", "", True),
    ("D_LINK", 1234, 2, 12340.0, "m", "", True),
    ("D_REF", 0xFFFF, 1, -1.0, "m", "", True),
    ("D_REF", 0x8000, 0, -3276.8, "m", "", True),
    ("M_VERSION", 0b0100001, None, "2.1", "", "", True),
    ("M_VERSION", 0b0010000, None, "1.0", "", "", True),
    ("M_VERSION", 0b0010010, None, "1.2", "", "not a valid version", False),
    ("NID_RADIO", 0x4412345678FFFFFF, None, "4412345678", "", "", True),
    ("NID_RADIO", 0x44A2345678FFFFFF, None, "44A2345678", "", "", False),
    ("NID_OPERATIONAL", 0xFFFFFFFF, None, None, "", "spare value", False),
    ("X_TEXT", 0xE4, None, "ä", "", "", True),
    ("L_NVKRINT", 7, None, 300, "m", "", True),
    ("L_NVKRINT", 31, None, 2700, "m", "", True),
]


@pytest.mark.parametrize("case", VALUES, ids=lambda c: f"{c[0]}={c[1]:#x}")
def test_interpretation(case):
    name, raw, scale, *want = case
    assert list(interpret(schema.variables()[name], raw, scale)) == want
