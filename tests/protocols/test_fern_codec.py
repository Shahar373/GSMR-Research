"""Codec: round trips, versions, unknown elements, length checks and corruption."""

import json
import random
import struct
import zlib

import pytest
from fernlab import MESSAGES, FernError, Message, Severity, Unknown, Version, decode, encode
from fernlab.codec import ELEMENT, HEADER, MAGIC
from fernlab.model import MUST_UNDERSTAND, Choice, Group, Text, Uint
from fernlab.report import message_from_dict, message_to_dict, to_json
from fernlab.samples import SAMPLES


def frame(code, *elements, version=(1, 1)):
    """Build a frame by hand, independently of the encoder."""
    body = b"".join(ELEMENT.pack(tag, len(raw)) + raw for tag, raw in elements)
    head = HEADER.pack(MAGIC, *version, code, len(body)) + body
    return head + struct.pack(">I", zlib.crc32(head))


ORDER = [(0x30, b"\0\0\0\1"), (0x31, b"\0\2"), (0x32, b"\0\3")]


def codes(result):
    return [i.code for i in result.issues]


def random_value(kind, rng):
    if isinstance(kind, Uint):
        return rng.randint(kind.low, kind.high if kind.high is not None else (1 << 8 * kind.size) - 1)
    if isinstance(kind, Choice):
        return rng.choice(sorted(kind.names.values()))
    if isinstance(kind, Text):
        return "".join(rng.choice("abc é草🌱") for _ in range(rng.randint(1, kind.max_octets // 4)))
    return random_fields(kind.elements, rng)


def random_fields(elements, rng):
    fields = {}
    for e in elements:
        if e.required or rng.random() < 0.5:
            n = rng.randint(1, 4)
            fields[e.name] = [random_value(e.kind, rng) for _ in range(n)] if e.repeated else random_value(e.kind, rng)
    return fields


def random_message(rng):
    spec = rng.choice(list(MESSAGES.values()))
    fields = random_fields(spec.elements, rng)
    if fields.get("outcome") == "refused":
        fields.setdefault("reason", "x")
    unknown = tuple(
        Unknown(rng.randint(0x7000, 0x7FFF), rng.randbytes(rng.randint(0, 9))) for _ in range(rng.randint(0, 2))
    )
    return Message(spec.name, fields, unknown=unknown)


@pytest.mark.parametrize("name", SAMPLES)
def test_samples_round_trip_without_findings(name):
    result = decode(encode(SAMPLES[name]), strict=True)
    assert result.message == SAMPLES[name]
    assert result.issues == []


def test_random_messages_round_trip_through_bytes_and_json():
    rng = random.Random(20261225)
    for _ in range(500):
        message = random_message(rng)
        wire = encode(message)
        result = decode(wire)
        assert result.message == message
        assert encode(result.message) == wire
        assert message_from_dict(json.loads(json.dumps(message_to_dict(message)))) == message


def test_known_bytes():
    """Pins the wire format, so encoder and decoder cannot drift together unnoticed."""
    body = "0030000400000001" + "003100020002" + "003200020003"
    expected = bytes.fromhex("4645524e" + "0101" + "0201" + "00000014" + body)
    wire = encode(Message("WATER_ORDER", {"order": 1, "bed": 2, "litres": 3}))
    assert wire[:-4] == expected
    assert wire == frame(0x0201, *ORDER)


def test_every_single_bit_error_is_rejected():
    wire = encode(SAMPLES["report"])
    for bit in range(len(wire) * 8):
        damaged = bytearray(wire)
        damaged[bit // 8] ^= 1 << bit % 8
        assert not decode(bytes(damaged)).ok


def test_every_truncation_is_rejected():
    wire = encode(SAMPLES["report"])
    assert not any(decode(wire[:n]).ok for n in range(len(wire)))
    assert not decode(wire + b"\0").ok


def test_mutated_bodies_never_crash_and_accepted_ones_are_stable():
    """Repair the checksum after each mutation, so that the parser itself is exercised."""
    rng = random.Random(7)
    accepted = rejected = 0
    for _ in range(4000):
        raw = bytearray(encode(random_message(rng))[:-4])
        for _ in range(rng.randint(1, 3)):
            raw[rng.randrange(HEADER.size, len(raw))] = rng.randrange(256)
        result = decode(bytes(raw) + struct.pack(">I", zlib.crc32(raw)))
        if result.ok:
            accepted += 1
            assert decode(encode(result.message)).message == result.message
        else:
            rejected += 1
            assert result.issues[-1].severity is Severity.ERROR
    assert accepted > 100 and rejected > 100  # both paths were really exercised


def test_unknown_element_is_kept_and_passed_on():
    result = decode(frame(0x0201, (0x7777, b"hi"), *ORDER))
    assert codes(result) == ["ELEMENT_UNKNOWN"]
    assert result.message.unknown == (Unknown(0x7777, b"hi"),)
    assert decode(encode(result.message)).message == result.message


def test_unknown_element_that_must_be_understood_rejects_the_message():
    result = decode(frame(0x0201, *ORDER, (0x7777 | MUST_UNDERSTAND, b"hi")))
    assert not result.ok
    assert codes(result) == ["CRITICAL_ELEMENT_UNKNOWN"]


@pytest.mark.parametrize("tag", [0x0030, 0x7777 | MUST_UNDERSTAND])
def test_pass_through_cannot_forge_known_or_critical_elements(tag):
    with pytest.raises(FernError, match="PASS_THROUGH_INVALID"):
        encode(Message("WATER_ORDER", {"order": 1, "bed": 2, "litres": 3}, unknown=(Unknown(tag, b"\0"),)))


def test_newer_minor_version_is_readable_and_newer_major_is_not():
    newer = decode(frame(0x0201, *ORDER, version=(1, 9)))
    assert newer.ok and codes(newer) == ["VERSION_NEWER"]
    assert codes(decode(frame(0x0201, *ORDER, version=(2, 0)))) == ["VERSION_UNSUPPORTED"]


def test_element_introduced_later_is_refused_when_writing_an_old_version():
    fields = {**SAMPLES["report"].fields}
    with pytest.raises(FernError, match="ELEMENT_NOT_IN_VERSION"):
        encode(Message("REPORT", fields, Version(1, 0)))
    del fields["note"]
    assert decode(encode(Message("REPORT", fields, Version(1, 0)))).ok


def test_malformed_optional_element_is_dropped_but_strict_mode_rejects():
    wire = frame(0x0201, *ORDER, (0x33, b"\x09"))
    tolerant = decode(wire)
    assert tolerant.ok and "urgency" not in tolerant.message.fields
    assert codes(tolerant) == ["OPTIONAL_ELEMENT_DROPPED"]
    assert not decode(wire, strict=True).ok


@pytest.mark.parametrize(
    ("elements", "code"),
    [
        (ORDER[:2], "ELEMENT_MISSING"),
        ([*ORDER[:2], (0x32, b"\0")], "LENGTH_INVALID"),
        ([*ORDER[:2], (0x32, b"\xff\xff")], "VALUE_OUT_OF_RANGE"),
    ],
)
def test_bad_required_elements_reject_the_message(elements, code):
    result = decode(frame(0x0201, *elements))
    assert not result.ok and codes(result) == [code]


def test_repeated_single_element_keeps_the_first_value():
    result = decode(frame(0x0201, *ORDER, (0x31, b"\0\x09")))
    assert result.message.fields["bed"] == 2 and codes(result) == ["ELEMENT_REPEATED"]


def test_conditional_element_is_checked_in_both_directions():
    refused = {"order": 1, "outcome": "refused"}
    with pytest.raises(FernError, match="CONDITIONAL_ELEMENT_MISSING"):
        encode(Message("ORDER_RESULT", refused))
    assert codes(decode(frame(0x0202, ORDER[0], (0x34, b"\2")))) == ["CONDITIONAL_ELEMENT_MISSING"]
    assert decode(frame(0x0202, ORDER[0], (0x34, b"\1"))).ok


def test_nested_group_errors_name_the_full_path():
    fields = {"station": "s", "reading": [{"sensor": 1, "kind": "light", "level": 1001}]}
    with pytest.raises(FernError) as caught:
        encode(Message("REPORT", fields))
    assert caught.value.issue.path == "REPORT.reading[0].level"


@pytest.mark.parametrize(
    ("fields", "code"),
    [
        ({"order": True, "bed": 1, "litres": 1}, "TYPE_INVALID"),
        ({"order": -1, "bed": 1, "litres": 1}, "VALUE_OUT_OF_RANGE"),
        ({"order": 1, "bed": 1, "litres": 1, "colour": "red"}, "FIELD_UNKNOWN"),
        ({"order": 1, "bed": 1, "litres": 1, "urgency": "later"}, "VALUE_UNASSIGNED"),
    ],
)
def test_encoder_refuses_invalid_fields(fields, code):
    with pytest.raises(FernError, match=code):
        encode(Message("WATER_ORDER", fields))


def test_json_report_is_marked_fictional_and_keeps_locations():
    report = json.loads(to_json(decode(frame(0x0201, (0x7777, b""), *ORDER))))
    assert report["fictional"] is True and "Not GSM" in report["notice"]
    assert report["issues"][0] == {
        "code": "ELEMENT_UNKNOWN", "severity": "info", "path": "WATER_ORDER", "detail": "tag 0x7777 skipped", "offset": 12,
    }  # fmt: skip


def test_definitions_are_consistent():
    def walk(elements):
        assert len({e.tag for e in elements}) == len({e.name for e in elements}) == len(elements)
        assert not any(e.tag & MUST_UNDERSTAND for e in elements)
        for e in elements:
            if isinstance(e.kind, Group):
                walk(e.kind.elements)

    assert len({s.code for s in MESSAGES.values()}) == len(MESSAGES)
    for spec in MESSAGES.values():
        walk(spec.elements)
        assert {c.element for c in spec.conditions} | {c.field for c in spec.conditions} <= {
            e.name for e in spec.elements
        }
