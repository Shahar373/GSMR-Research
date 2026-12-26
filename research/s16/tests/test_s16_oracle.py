"""Hand-made cases for the reference itself. Octets and expected values were written from the text of SUBSET-026, not from a program."""

import pytest
from s16audit import oracle
from s16audit.oracle import ACCEPTED, REJECTED, UNSUPPORTED
from s16audit.reference import load


def bits(*fields) -> tuple[bytes, int]:
    text = "".join(f"{raw:0{n}b}" for raw, n in fields)
    return int(text.ljust((len(text) + 7) // 8 * 8, "0"), 2).to_bytes((len(text) + 7) // 8, "big"), len(text)


# Q_UPDOWN 1, M_VERSION, Q_MEDIA 0, N_PIG 0, N_TOTAL 0, M_DUP 0, M_MCOUNT 5, NID_C 6, NID_BG 7, Q_LINK 1 [8.4.2.1]
def header(version):
    return [(1, 1), (version, 7), (0, 1), (0, 3), (0, 3), (0, 2), (5, 8), (6, 10), (7, 14), (1, 1)]


END = [(255, 8)]


def telegram(version, *packets):
    data, n = bits(*header(version), *(f for p in packets for f in p), *END)
    return oracle.expect(data, "BALISE", n)


def leaf(x, name, nth=0):
    return [q for q in x.leaves if q.name == name][nth]


def test_header_has_50_bits():
    x = telegram(33)
    assert x.verdict == ACCEPTED and x.applied == "2.1"
    assert [(q.name, q.offset, q.bits, q.raw) for q in x.leaves] == [
        ("Q_UPDOWN", 0, 1, 1), ("M_VERSION", 1, 7, 33), ("Q_MEDIA", 8, 1, 0), ("N_PIG", 9, 3, 0), ("N_TOTAL", 12, 3, 0), ("M_DUP", 15, 2, 0),
        ("M_MCOUNT", 17, 8, 5), ("NID_C", 25, 10, 6), ("NID_BG", 35, 14, 7), ("Q_LINK", 49, 1, 1), ("NID_PACKET", 50, 8, 255)]  # fmt: skip


@pytest.mark.parametrize(("scale", "metres"), [(0, 12.3), (1, 123), (2, 1230)])
def test_distance_uses_q_scale(scale, metres):
    """Packet 65: 8+2+13+2+8+15+15+1+7 = 71 bits [7.4.2.18], V_TSR in steps of 5 km/h [7.5.1.173]."""
    x = telegram(33, [(65, 8), (1, 2), (71, 13), (scale, 2), (9, 8), (123, 15), (200, 15), (0, 1), (8, 7)])
    assert x.verdict == ACCEPTED
    assert leaf(x, "D_TSR").meaning.value == pytest.approx(metres) and leaf(x, "D_TSR").meaning.unit == "m"
    assert (leaf(x, "V_TSR").offset, leaf(x, "V_TSR").meaning.value, leaf(x, "V_TSR").meaning.unit) == (50 + 64, 40, "km/h")


def test_spare_scale_and_wrong_length():
    good = [(65, 8), (1, 2), (71, 13), (3, 2), (9, 8), (123, 15), (200, 15), (0, 1), (8, 7)]
    x = telegram(33, good)
    assert (x.verdict, x.rules()) == (REJECTED, ["SPARE_VALUE"])
    short = [*good[:2], (70, 13), (1, 2), *good[4:]]
    x = telegram(33, short)
    assert x.verdict == REJECTED and "LENGTH_PACKET" in x.rules() and x.certain_to <= 50 + 71


@pytest.mark.parametrize(("version", "verdict"), [(16, ACCEPTED), (17, ACCEPTED), (32, ACCEPTED), (35, ACCEPTED), (48, ACCEPTED), (0, UNSUPPORTED), (18, UNSUPPORTED),
                                                  (36, UNSUPPORTED), (64, UNSUPPORTED)])  # fmt: skip
def test_versions(version, verdict):
    assert verdict in telegram(version).verdicts


def test_unknown_packet_is_opaque():
    x = telegram(33, [(1, 8), (1, 2), (30, 13), (77, 7)])
    assert x.verdict == REJECTED and x.rules() == ["PACKET_UNKNOWN"]
    assert ("opaque", 50 + 23, 7) in [(q.kind, q.offset, q.bits) for q in x.leaves]


def test_emergency_stop_message():
    """Message 16, unconditional emergency stop: 8+10+32+1+24+4 = 79 bits, 10 octets [8.7.7]."""
    data, n = bits((16, 8), (10, 10), (6000, 32), (1, 1), (6, 10), (7, 14), (3, 4), (0, 1))
    x = oracle.expect(data, "RADIO", n, "2.1")
    assert x.verdict == ACCEPTED
    assert (leaf(x, "T_TRAIN").offset, leaf(x, "T_TRAIN").meaning.value, leaf(x, "T_TRAIN").meaning.unit) == (18, 60, "s")
    data, n = bits((16, 8), (11, 10), (6000, 32), (1, 1), (6, 10), (7, 14), (3, 4), (0, 1))
    assert oracle.expect(data, "RADIO", n, "2.1").verdict == REJECTED


@pytest.mark.parametrize(("version", "width"), [("1.0", 4), ("2.0", 4), ("2.1", 4), ("2.2", 5), ("2.3", 5), ("3.0", 5)])
def test_mode_has_five_bits_from_2_2(version, width):
    assert load().variable("M_MODE", version).bits == width


@pytest.mark.parametrize(("session", "onboard", "applied"), [("2.2", "2.1", "2.1"), ("2.3", "2.2", "2.2"), ("2.2", "2.0", "2.1"), ("2.0", "2.3", "2.0"),
                                                             ("2.3", "2.3", "2.3"), ("1.1", "2.1", "1.1"), ("3.0", "3.0", "3.0")])  # fmt: skip
def test_effective_version(session, onboard, applied):
    assert oracle.effective_version(session, onboard) == applied


def test_every_rule_has_a_clause():
    for name, (verdicts, clause, text) in oracle.RULES.items():
        assert verdicts and any(c.isdigit() for c in clause) and text, name
