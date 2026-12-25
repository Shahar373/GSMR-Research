"""The decoder against independent rows: published vectors and hand-written lab rows.

Every test starts from octets. The expected rows are compared after decoding and never reach the decoder.
"""

import json
from pathlib import Path

import build_lab_fixtures
import pytest
from railproto.etcs import decode, decode_balise, decode_radio
from railproto.etcs.coverage import defined_parts, observed_parts
from railproto.fixtures import Origin, assemble, decode_fixture, differences, load_file
from railproto.model import Verdict

ROOT = Path(__file__).resolve().parents[2]
OFFICIAL = load_file(ROOT / "decoder/fixtures/subset-076-6-3-excerpt.json")
LAB = load_file(ROOT / "decoder/fixtures/lab-etcs.json")
FULL = ROOT / "external/etcs-vectors"


def named(fixtures):
    return pytest.mark.parametrize("f", fixtures, ids=lambda f: f.id)


@named(OFFICIAL + LAB)
def test_octets_are_the_rows(f):
    """The octets follow from the rows alone, so rows and octets cannot have been adjusted to the decoder separately."""
    data, bits = assemble(f.rows)
    if f.kind == "RADIO":
        bits = len(data) * 8
    assert (data, bits) == (f.data, f.bit_length)


def evaluated(rows):
    """Rows up to the first packet 255. A few published telegrams continue after it, which a receiver must not read."""
    ends = [k for k, r in enumerate(rows) if (r.name, r.raw) == ("NID_PACKET", 255)]
    return rows[: ends[0] + 1] if ends else rows


CLEAN = [f for f in OFFICIAL if decode_fixture(f).verdict == Verdict.ACCEPTED]


def test_excerpt_is_mostly_clean():
    assert len(OFFICIAL) == 189
    assert len(CLEAN) >= 150
    assert all(f.origin == Origin.OFFICIAL_VECTOR and len(f.source["sha256"]) == 64 for f in OFFICIAL)


@named(CLEAN)
def test_official_vector_accepted(f):
    """Every published variable has the decoded name, length, raw value and position, and none is left over."""
    r = decode_fixture(f)
    if any(i.code == "UNKNOWN_PACKET" for i in r.issues):  # allowed for a newer version only; the content stays closed
        assert r.system_version == "2.15"
        return
    assert differences(r, evaluated(f.rows)) == []


@named([f for f in OFFICIAL if f not in CLEAN])
def test_official_vector_with_fault(f):
    """Vectors that inject faults, use another version or contradict themselves are flagged, never silently accepted."""
    r = decode_fixture(f)
    assert r.verdict in (Verdict.REJECTED, Verdict.UNSUPPORTED)
    assert r.issues
    assert sum(x.bit_length for x in r.leaves()) == r.bit_length


@named(LAB)
def test_lab_fixture(f):
    r = decode_fixture(f)
    assert (str(r.verdict), sorted({i.code for i in r.issues})) == (f.expect["verdict"], sorted(f.expect["issues"]))
    if r.verdict == Verdict.ACCEPTED and "UNKNOWN_PACKET" not in f.expect["issues"]:
        got = [(x.name, x.bit_length, x.raw) for x in r.leaves() if x.kind in ("variable", "opaque")]
        assert got == [(x.name, x.bits, None if x.name.startswith("(") else x.raw) for x in f.rows]
    for name, occurrence, value, unit, meaning in f.expect.get("values", []):
        x = [y for y in r.leaves() if y.name == name][occurrence - 1]
        assert (x.value, x.unit, x.meaning) == (value, unit, meaning)


def test_lab_fixtures_match_their_source():
    text = Path(build_lab_fixtures.__file__).read_text(encoding="utf-8")
    assert "railproto.etcs" not in text and "import railproto" not in text
    assert build_lab_fixtures.document()["vectors"] == json.loads((ROOT / "decoder/fixtures/lab-etcs.json").read_text(encoding="utf-8"))["vectors"]


def test_every_definition_is_exercised():
    """All variables of all packets, messages and headers occur in fixtures whose rows were reproduced."""
    official, lab = set(), set()
    for f in OFFICIAL:
        r = decode_fixture(f)
        if not r.unsupported and not differences(r, f.rows):
            official |= observed_parts(r)
    for f in LAB:
        r = decode_fixture(f)
        if r.verdict == Verdict.ACCEPTED:
            lab |= observed_parts(r)
    parts = defined_parts()
    assert len(parts) == 103
    assert sum(p <= official for p in parts.values()) == 84
    assert [k for k, p in parts.items() if not p <= official | lab] == []


def test_meaning_of_a_published_movement_authority():
    """Values worked out by hand from the tables in 7.5 of the specification."""
    r = decode_radio(bytes.fromhex("030800000000020000 41e821103ff841 c2464032007d20a006407280c7fc0a07"))
    assert r.title == "Message 3: Movement Authority" and r.verdict == Verdict.ACCEPTED
    first = {x.name: (x.value, x.unit, x.meaning) for x in reversed(list(r.leaves()))}
    assert first["V_EMA"] == (5, "km/h", "")  # 1 x 5 km/h
    assert first["L_SECTION"] == (900.0, "m", "")  # 900 with Q_SCALE = 1 m
    assert first["T_EMA"] == (None, "", "infinite")  # 1023
    assert first["T_SECTIONTIMER"] == (100, "s", "")
    assert first["NID_LRBG"][0] == "64-2"
    assert first["T_CYCRQST"] == (7, "s", "")


def test_regression_bitset_value_is_not_a_spare_value():
    """NC_TRAIN = 4 is a passenger train. An early version took the numbers of spare bits for spare values."""
    f = next(f for f in OFFICIAL if any((r.name, r.raw) == ("NC_TRAIN", 4) for r in f.rows) and decode_fixture(f).verdict == Verdict.ACCEPTED)
    x = next(x for x in decode_fixture(f).leaves() if x.name == "NC_TRAIN")
    assert x.valid and x.meaning == "passenger train"


@pytest.mark.skipif(not FULL.is_dir(), reason="the complete collection is not in the repository; see docs/protocol-decoder/validation-report.md")
def test_complete_collection():
    import official_vectors

    rows = [r for p in official_vectors.sequences(FULL) for r in official_vectors.check_file(p)]
    assert len(rows) == 10755
    assert all(r["tiled"] for r in rows)
    equal = [r for r in rows if r["verdict"] != "UNSUPPORTED" and not r["differences"]]
    assert len(equal) == 10579
    open_cases = {r["id"] for r in rows if r["differences"] and not (r["contradictions"] or any("UNKNOWN_PACKET" in i for i in r["issues"]))}
    assert len(open_cases) == 4
    for f in (f for p in official_vectors.sequences(FULL) for f in load_file(p) if f.id in open_cases):  # they continue after packet 255
        assert len(evaluated(f.rows)) < len(f.rows)
        assert differences(decode_fixture(f), evaluated(f.rows)) == []


def test_the_decoder_has_no_input_for_expected_values():
    import inspect

    assert list(inspect.signature(decode).parameters) == ["data", "container", "bit_length", "system_version"]
    assert list(inspect.signature(decode_balise).parameters) == ["data", "bit_length"]
