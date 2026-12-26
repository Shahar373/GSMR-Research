"""User-user element of GSM-R calls. Octets come from the figures of TS 102 610 or were written by hand from its clauses."""

import json
import random

import pytest
from railproto.inspector import Inspection
from railproto.model import Verdict
from railproto.voice import uuie


def run(octets: str, sender: str = uuie.MOBILE):
    """An element around the given tags."""
    data = bytes.fromhex(octets)
    return uuie.decode(bytes([0x7E, len(data) + 1, 0]) + data, sender)


def values(r):
    return {f.name: f.display for f in r.leaves()}


def codes(r):
    return [i.code for i in r.issues]


def tiled(r):
    return sum(f.bit_length for f in r.leaves()) == r.bit_length


# ---- published octets
EPFN_TEXT, EPFN_NETWORK = "09048D05090C", "090448E4C7C0"  # Figures 20 and 21


def test_published_text():
    r = run("0500" + EPFN_TEXT)
    assert r.verdict == Verdict.ACCEPTED and codes(r) == ["NO_NUMBER"]
    assert "".join(f.value for f in r.leaves() if f.name == "Character") == "ABC"
    f = [f for f in r.leaves() if f.name == "Character"][0]
    assert (f.bit_offset % 8, f.bit_length) == (6, 8)  # the characters are not aligned
    assert values(r)["Network present"] == values(r)["Call type present"] == "absent"


def test_published_network():
    r = run("0500" + EPFN_NETWORK)
    assert r.verdict == Verdict.ACCEPTED
    assert [f.value for f in r.leaves() if f.name.startswith(("MCC", "MNC"))] == [2, 3, 9, 3, 1, 15]
    assert r.fields[-1].children[-1].name == "Spare bits" and r.fields[-1].children[-1].bit_length == 5


def test_published_initiator_of_an_emergency_call():
    """Figures 18 and 19. Figure 19 prints 0011 0011 beside the character '2'; the text and the other octets need 0011 0010."""
    digits = uuie.expand_initiator(bytes.fromhex("0001440345"))
    assert digits == "000021234501"
    figure = bytes.fromhex("04 30303030 33 31323334353031")
    corrected = bytes([0x04]) + digits.encode()
    assert [k for k in range(13) if figure[k] != corrected[k]] == [5]
    r = uuie.decode(bytes([0x7E, 13]) + corrected)
    assert r.verdict == Verdict.ACCEPTED and values(r)["Initiator number"] == digits
    with pytest.raises(ValueError):
        uuie.expand_initiator(b"\xff" * 5)


def test_published_sector_octets():
    """Figure 13a with its first note: sectors 2 and 9, updated by USSD, validated, joined."""
    v = values(run("0500" + "030D" + "00" * 7 + "05" + "00" + "00" * 4 + "04020255"))
    assert (v["Sector ID 1 to 8"], v["Sector ID 9"]) == ("active: 2", "active")
    assert (v["Update method"], v["Validation status"], v["eREC Join"], v["Spare"]) == ("by USSD", "all successful", "joined", "0")


# ---- written by hand
def test_functional_number():
    r = run("0506302321 4305f1")  # figure 3: 03321234501 has an odd number of digits
    f = r.fields[1].children[2]
    assert r.verdict == Verdict.ACCEPTED and not r.issues
    assert (f.value, f.meaning, f.bit_offset, f.bit_length) == ("03321234501", "international, train function number", 40, 48)
    assert uuie.encode_functional_number("03321234501", 0x7E) == r.data
    empty = run("0500")  # figure 4
    assert empty.verdict == Verdict.ACCEPTED and codes(empty) == ["NO_NUMBER"]


def test_confirmation_of_a_high_priority_call():
    r = run("020D" + "2C0100" + "0A000000" + "05" + "12" + "21436587" + "0506302321 4305f1")  # format A
    v = values(r)
    assert r.verdict == Verdict.ACCEPTED and not r.issues
    assert v["T_DUR"] == "30.0 s (low octet first)" and v["T_REL"] == "1.0 s (low octet first)"
    assert v["PL_CALL"] == "eMLPP 0, railway emergency" and v["CAUSE"] == "radio link error, left by the user" and v["GC_REF"] == "12345678"


def test_answer_of_the_network_has_no_length():
    for octet, text in (("00", "ACK"), ("01", "NACK-1"), ("80", "NACK-2")):
        r = run("02" + octet, uuie.NETWORK)
        assert r.verdict == Verdict.ACCEPTED and values(r)["ACK/CAUSE"].startswith(text)
    assert codes(run("027f", uuie.NETWORK)) == ["INVALID_VALUE"]
    assert run("0201").verdict == Verdict.REJECTED  # the same octets from a mobile are a broken confirmation
    with pytest.raises(ValueError):
        uuie.decode(b"", "someone")


def test_digits_of_other_tags():
    assert values(run("0500" + "0B0429181716"))["Engine number"] == "92817161"
    assert values(run("0500" + "0C0421436587"))["Group call reference"] == "12345678"


@pytest.mark.parametrize(
    ("octets", "code", "verdict"),
    [("0502ff21", "INVALID_VALUE", "REJECTED"), ("0502f121", "INVALID_VALUE", "REJECTED"), ("05022143ff", "TRUNCATED", "REJECTED"),
     ("050a21", "TAG_LENGTH", "REJECTED"), ("0500020c" + "00" * 12, "TAG_LENGTH", "REJECTED"), ("0500090188", "TRUNCATED", "REJECTED"),
     ("0b0429181716" + "0500", "TAG_ORDER", "ACCEPTED"), ("0500" + "0602abcd", "UNDEFINED_CONTENT", "ACCEPTED"), ("0500" + "0a0300abcd", "UNDEFINED_CONTENT", "ACCEPTED"),
     ("0500" + "0d02abcd", "UNKNOWN_TAG", "ACCEPTED"), ("0500" + "c802abcd", "UNKNOWN_TAG", "ACCEPTED"), ("0a21" + "00" * 33, "ELEMENT_SIZE", "REJECTED"),
     ("0503302321", "NUMBER_STRUCTURE", "ACCEPTED")],
)  # fmt: skip
def test_faults_and_gaps(octets, code, verdict):
    r = run(octets)
    assert code in codes(r) and r.verdict == verdict and tiled(r)


@pytest.mark.parametrize(("octets", "code"), [("7e", "TRUNCATED"), ("7e0900050630232143", "ELEMENT_LENGTH"), ("7e04010501 21", "INVALID_VALUE")])
def test_header_faults(octets, code):
    r = uuie.decode(bytes.fromhex(octets))
    assert r.verdict == Verdict.REJECTED and code in codes(r) and tiled(r)


def test_never_raises_and_every_bit_has_a_field():
    rng = random.Random(3)
    for _ in range(4000):
        body = rng.randbytes(rng.randrange(14))
        if rng.random() < 0.8:
            body = b"".join(bytes([rng.randrange(1, 14), n := rng.choice((0, 2, 4, 13))]) + rng.randbytes(n) for _ in range(rng.randrange(1, 4)))
        data = bytes([0x7E, len(body) + 1, rng.choice((0, 0, 0, 4))]) + body if rng.random() < 0.9 else body
        r = uuie.decode(data, rng.choice((uuie.MOBILE, uuie.NETWORK)))
        json.dumps(r.to_dict())
        assert tiled(r)
        position = 0
        for f in r.leaves():
            assert f.bit_offset == position and f.label and f.label_he
            position += f.bit_length
        Inspection(r)
