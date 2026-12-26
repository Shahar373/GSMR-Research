"""Synthetic data built from the reference. ``python3 -m s16audit probes`` runs all of it; the tests take a part."""

import pytest
from s16audit import adapter, compare, oracle, register
from s16audit.coverage import run_job

ITEMS = {d["id"]: d for d in register.load()["discrepancies"]}


@pytest.mark.parametrize("job", [("value", "1.1"), ("value", "2.1"), ("structure", "2.3"), ("structure", "3.0"), ("rule", "2.3")], ids="-".join)
def test_no_new_difference(job):
    t = run_job(job)
    known = {"value/1.1/T45/NID_MN=9443737", "value/2.1/R5/NID_OPERATIONAL=4294967295"}
    assert {f["name"] for f in t.findings} <= known
    assert sum(t.outcomes.values()) > (10 if job[0] == "rule" else 2000)


def run(case):
    data = bytes.fromhex(case["hex"])
    x = oracle.expect(data, case["container"], case["bit_length"], case["version"])
    o = adapter.observe(data, case["container"], case["bit_length"], case["version"])
    return x, o, compare.compare(compare.from_expectation(x), compare.from_observation(o))


CASES = [(i, c) for i, d in ITEMS.items() for c in d.get("cases", ())]


@pytest.mark.parametrize(("item", "case"), CASES, ids=[f"{i}:{c['probe']}" for i, c in CASES])
def test_register_evidence_is_reproducible(item, case):
    """Every case of the register still shows the behaviour that the register describes."""
    x, o, c = run(case)
    assert c.outcome != compare.IDENTICAL or adapter.unreported(x, o)


# ---- What the documents require and the decoder does not do yet. A correction turns these tests into XPASS, which fails:
# then remove the mark and close the item in the register.
@pytest.mark.xfail(strict=True, reason="S16-001: NID_OPERATIONAL FFFF FFFF is spare for X >= 2 [SUBSET-026-V360, 7.5.1.92]")
@pytest.mark.parametrize("case", ITEMS["S16-001"]["cases"], ids=lambda c: c["version"])
def test_spare_train_running_number_is_rejected(case):
    assert run(case)[1].verdict == "REJECTED"


@pytest.mark.xfail(strict=True, reason="S16-010: NID_MN 901999 means FRMCS for X = 1 [SUBSET-026-V400, 6.5.1.5.34.2]")
def test_frmcs_network_identity_is_named():
    (case,) = ITEMS["S16-010"]["cases"]
    (leaf,) = [q for q in run(case)[1].leaves if q.name == "NID_MN"]
    assert "FRMCS" in leaf.meaning
