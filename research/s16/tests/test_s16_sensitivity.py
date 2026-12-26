"""Faults inside the decoder, in memory only: the audit must find them, and the verdict alone must not be enough to find them."""

from dataclasses import replace

import pytest
from s16audit import adapter, compare, inventory, oracle

ENTRIES = inventory.load()
EXPECTED = {e.key: compare.from_expectation(oracle.expect(e.data, e.kind, e.bit_length, e.session_version)) for e in ENTRIES}
KNOWN = {"Subset-076-6-3_5170200_03_v400_SV21#66.6", "Subset-076-6-3_6060302_12_v400_SV30#46.4"}

# variable, change of its definition before the decoder interprets a value
SEMANTIC_FAULTS = {
    "speed in steps of 1 km/h": ("V_STATIC", lambda v: replace(v, step=1)),
    "speed in m/s": ("V_STATIC", lambda v: replace(v, unit="m/s")),
    "unsigned position": ("D_SR", lambda v: replace(v, kind="number")),
    "label of a mode lost": ("M_MODE", lambda v: replace(v, values={**v.values, 0: "standby"})),
    "special distance not known": ("D_LRBG", lambda v: replace(v, values={})),
}


def outcomes():
    out = {}
    for e in ENTRIES:
        if e.id not in KNOWN:
            c = compare.compare(EXPECTED[e.key], compare.from_observation(adapter.observe_entry(e)))
            if c.outcome != compare.IDENTICAL:
                out[e.key] = c
    return out


@pytest.mark.parametrize("fault", SEMANTIC_FAULTS)
def test_fault_in_the_interpretation(monkeypatch, fault):
    from railproto.etcs import decoder

    name, change = SEMANTIC_FAULTS[fault]
    original = decoder.interpret
    monkeypatch.setattr(decoder, "interpret", lambda v, *a: original(change(v) if v.name == name else v, *a))
    found = outcomes()
    assert found, "no fixture shows the fault"
    assert {c.outcome for c in found.values()} == {compare.SAME_VERDICT_DIFFERENT_FIELDS}  # MATCH in the application
    assert {d.path.split("/")[1].split("[")[0].split("#")[0] for c in found.values() for d in c.differences} == {name}


def test_no_fault_no_finding():
    assert outcomes() == {}
