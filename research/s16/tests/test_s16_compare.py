"""Regression cases for the comparison: an equal verdict must not hide a different field."""

from dataclasses import replace

import pytest
from s16audit import adapter, compare, expectations, inventory, oracle
from s16audit.compare import IDENTICAL, SAME_VERDICT_DIFFERENT_FIELDS, SAME_VERDICT_DIFFERENT_ISSUES

ENTRIES = {e.key: e for e in inventory.load()}
BRAKING = ENTRIES["lab-etcs.json::lab-p3-braking-factors"]


def readings(e):
    x = oracle.expect(e.data, e.kind, e.bit_length, e.session_version)
    return compare.from_expectation(x), compare.from_observation(adapter.observe_entry(e))


def seed(reading, path, **change):
    hit = [i for i, r in enumerate(reading.records) if r.path == path]
    assert len(hit) == 1, path
    records = list(reading.records)
    records[hit[0]] = replace(records[hit[0]], **change)
    return replace(reading, records=tuple(records))


# The kind of fault, and how it shows in one field of the decoder result. The verdict stays ACCEPTED in every case.
FAULTS = {
    "wrong scale": ("p1/D_VALIDNV", {"value": 30.0}, ("semantics", "value")),
    "wrong resolution": ("p1/V_NVSTFF", {"value": 8}, ("semantics", "value")),
    "wrong unit": ("p1/V_NVSTFF", {"unit": "m/s"}, ("semantics", "unit")),
    "wrong validity": ("p1/V_NVSTFF", {"valid": False}, ("semantics", "valid")),
    "wrong label": ("p1/D_NVSTFF", {"label": "zero"}, ("semantics", "label")),
    "missing label": ("p1/D_NVSTFF", {"label": ""}, ("semantics", "label")),
    "wrong raw value": ("p1/V_NVSTFF", {"raw": 9}, ("raw", "raw")),
    "wrong offset": ("p1/V_NVSTFF", {"offset": 0}, ("structure", "offset")),
    "wrong length": ("p1/V_NVSTFF", {"bits": 6}, ("structure", "bits")),
}


@pytest.mark.parametrize("fault", FAULTS)
def test_seeded_fault_behind_an_equal_verdict(fault):
    path, change, (level, aspect) = FAULTS[fault]
    expected, actual = readings(BRAKING)
    assert compare.compare(expected, actual).outcome == IDENTICAL
    bad = seed(actual, path, **change)
    assert bad.verdict == actual.verdict == "ACCEPTED"  # what the application compares today: MATCH
    c = compare.compare(expected, bad)
    assert c.outcome == SAME_VERDICT_DIFFERENT_FIELDS
    assert [(d.level, d.path, d.aspect) for d in c.differences] == [(level, path, aspect)]
    changed = {v for v in ("structure", "raw", "semantics") if compare.digest(bad, v) != compare.digest(actual, v)}
    assert level in changed  # the digests of a stored run show it as well


def test_missing_and_extra_field():
    expected, actual = readings(BRAKING)
    c = compare.compare(expected, replace(actual, records=actual.records[:-3] + actual.records[-2:]))
    assert (c.outcome, [d.aspect for d in c.differences]) == (SAME_VERDICT_DIFFERENT_FIELDS, ["missing"])
    c = compare.compare(expected, replace(actual, records=(*actual.records, replace(actual.records[-1], path="end/NEW"))))
    assert (c.outcome, [d.aspect for d in c.differences]) == (SAME_VERDICT_DIFFERENT_FIELDS, ["unexpected"])


def test_swapped_neighbours():
    """Two fields of the same length and value change places: length, raw values and verdict are unchanged."""
    expected, actual = readings(BRAKING)
    r = list(actual.records)
    i = next(i for i, q in enumerate(r) if q.path == "p1/V_NVLIMSUPERV")
    assert r[i].raw == r[i + 1].raw and r[i].bits == r[i + 1].bits
    r[i], r[i + 1] = replace(r[i], offset=r[i + 1].offset), replace(r[i + 1], offset=r[i].offset)
    c = compare.compare(expected, replace(actual, records=tuple(r)))
    assert c.outcome == SAME_VERDICT_DIFFERENT_FIELDS and {d.aspect for d in c.differences} == {"offset"}


def test_issues_between_two_runs():
    _, actual = readings(BRAKING)
    c = compare.compare(actual, replace(actual, issues=("PACKET_ORDER",)), issues=True)
    assert c.outcome == SAME_VERDICT_DIFFERENT_ISSUES


def test_real_case_with_equal_verdict_and_different_fields():
    """S16-009. Expected fields by SUBSET-026-V400, 6.5.2.3.2.1: packet 2 has no definition for a centre of version 2.0."""
    expected, actual = readings(ENTRIES["subset-076-6-3-v400-excerpt.json::Subset-076-6-3_5170200_03_v400_SV21#66.6"])
    assert expected.verdict == {"REJECTED"} and actual.verdict == "REJECTED"
    c = compare.compare(expected, actual)
    assert c.outcome == SAME_VERDICT_DIFFERENT_FIELDS and c.levels == ["structure"]
    assert {(d.path, d.aspect) for d in c.differences} == {("p1/(opaque)", "missing"), ("p1/N_ITER", "unexpected"), ("p1/M_VERSION", "unexpected"),
                                                            *((f"p1/M_VERSION[{i}]", "unexpected") for i in (1, 2, 3))}  # fmt: skip


def test_every_fault_in_every_field_is_seen():
    """Change each field of a sample of fixtures in turn. No change may pass as IDENTICAL."""
    sample = [e for i, e in enumerate(ENTRIES.values()) if i % 40 == 0]
    seen = 0
    for e in sample:
        expected, actual = readings(e)
        for r in actual.records:
            if r.kind != "variable" or r.offset + r.bits > expected.certain_to:
                continue
            for change in ({"raw": r.raw ^ 1}, {"offset": r.offset + 1}, {"bits": r.bits + 1}):
                assert compare.compare(expected, seed(actual, r.path, **change)).outcome != IDENTICAL, (e.key, r.path, change)
                seen += 1
    assert seen > 1500


def test_the_row_comparison_of_the_decoder_package_misses_semantics():
    """S16-020: ``railproto.fixtures.differences`` gets rows of raw values, so a wrong value or unit cannot appear in it."""
    from railproto import fixtures

    assert all(len(r) == 3 for r in BRAKING.rows)
    assert "value" not in fixtures.differences.__code__.co_names and "unit" not in fixtures.differences.__code__.co_names


def test_labels():
    assert compare.label_agrees("Q_DIR", ("nominal",), "Nominal")
    assert not compare.label_agrees("Q_DIR", ("nominal",), "reverse")
    assert not compare.label_agrees("Q_DIR", ("nominal",), "")


def test_recorded_laboratory_values_agree_with_the_reference():
    n = 0
    for e in ENTRIES.values():
        x = oracle.expect(e.data, e.kind, e.bit_length, e.session_version)
        got = expectations.check_recorded(e, x)
        if got:
            assert got["admissible"] and not got["wrong_values"], (e.key, got)
            n += got["values"]
    assert n > 0
