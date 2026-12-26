"""Audit of all 1,077 packaged examples, and the facts that the register and the documents state about them."""

import json
from collections import Counter
from pathlib import Path

import pytest
from s16audit import compare, expectations, inventory, register, report

HOME = Path(__file__).resolve().parent.parent
ENTRIES = inventory.load()
REPORT = report.build(ENTRIES)
RESULTS = {r["entry"]: r for r in REPORT["results"]}
BASELINE = json.loads((HOME / "data" / "report.json").read_text(encoding="utf-8"))
KNOWN = {"subset-076-6-3-v400-excerpt.json::Subset-076-6-3_5170200_03_v400_SV21#66.6": "S16-009"}  # fmt: skip


def test_all_entries_are_audited():
    assert len(ENTRIES) == len(RESULTS) == 1077
    assert all(r["class"] in report.CLASSES and r["expected"]["verdicts"] for r in RESULTS.values())


@pytest.mark.parametrize("container", ["BALISE", "LOOP", "RADIO"])
def test_only_known_differences(container):
    found = {k for k, r in RESULTS.items() if r["container"] == container and r["outcome"] != compare.IDENTICAL}
    assert found == {e.key for e in ENTRIES if e.key in KNOWN and e.kind == container}


def test_no_verdict_outside_the_admissible_set():
    assert [k for k, r in RESULTS.items() if r["observed"]["verdict"] not in r["expected"]["verdicts"]] == []


def test_summary():
    s = REPORT["summary"]
    assert s["class"] == {"AGREES": 911, "AGREES_FAULT": 66, "DECODER_DIFFERENCE": 1, "OPEN_RULE": 32, "SOURCE_CONTRADICTION": 67}
    assert s["container"] == {"BALISE": 507, "LOOP": 42, "RADIO": 528}
    assert s["evidence"] == {"LABORATORY": 38, "PUBLISHED_ROWS": 1039}
    assert sum(n for k, n in s["expected_verdict"].items() if "|" in k) == 33


def test_octets_and_rows():
    """The octets follow from the published rows, and the bit offsets of the rows agree with the layout unless a class says otherwise."""
    assert all(expectations.octets_follow_rows(e) for e in ENTRIES)
    for k, r in RESULTS.items():
        if r["class"] in (report.AGREES, report.OPEN_RULE):
            assert r["published"]["status"] != expectations.CONTRADICT, k


def test_values_that_nobody_published():
    n = Counter()
    for e in ENTRIES:
        if e.origin != "LAB_GENERATED":
            n.update(expectations.provenance(e))
    assert (n[expectations.PLACEHOLDER], n[expectations.REINTERPRETED], n[expectations.ASSUMED]) == (107, 168, 2)


def test_facts_of_the_register():
    def version(e):
        return f"{e.data[0] >> 4 & 7}.{e.data[0] & 15}"

    assert sum(e.kind != "RADIO" and bool(e.session_version) and e.session_version != version(e) for e in ENTRIES) == 24  # S16-018
    classified = {e.id for e in ENTRIES if e.classification}
    silent = [e for e in ENTRIES if e.origin != "LAB_GENERATED" and e.id not in classified
              and (RESULTS[e.key]["observed"]["verdict"] != "ACCEPTED" or RESULTS[e.key]["published"]["status"] == expectations.CONTRADICT)]  # fmt: skip
    assert len(silent) == 62  # S16-016
    assert sum("EDITION_CONFLICT" in r["unreported_rules"] for r in RESULTS.values()) == 12  # S16-007


def test_register_names_existing_entries():
    import re

    ids = {e.id for e in ENTRIES}
    for d in register.load()["discrepancies"]:
        for name, step in re.findall(r"(Subset-076-6-3[-_][\w]+) step (\d+)", d["evidence"]):
            assert any(i.startswith(f"{name}#{step}.") for i in ids), (d["id"], name, step)


def test_only_the_reviewed_frmcs_change_since_the_stored_run():
    """The stored digests are what the decoder did at the base commit. They are a baseline for changes, not an expectation.
    After an intended change of the decoder: read the changes, then ``python3 -m s16audit data``."""
    changes = report.compare_reports(BASELINE, REPORT)
    assert changes["changes"] == [{
        "occurrence_id": "SUBSET-076-6-3-V400/Subset-076-6-3_6060302_12_v400_SV30@a9e94d298698#46.4",
        "change": "SAME_VERDICT_DIFFERENT_FIELDS", "levels": ["semantics"]}]
    assert BASELINE["reference"] == REPORT["reference"] and BASELINE["inputs"] == REPORT["inputs"]
    assert BASELINE["summary"]["observed_verdict"] == REPORT["summary"]["observed_verdict"]


def test_run_comparison_finds_a_field_change_behind_an_equal_verdict():
    old, new = json.loads(json.dumps(REPORT)), json.loads(json.dumps(REPORT))
    a, b, c, d = (new["results"][i] for i in (40, 41, 42, 43))
    a["observed"]["digests"]["semantics"] = "0" * 16
    b["observed"]["verdict"] = "REJECTED" if b["observed"]["verdict"] == "ACCEPTED" else "ACCEPTED"
    c["observed"]["issues"] = ["NEW"]
    d["content_id"] = "fx1-" + "0" * 32
    got = {x["occurrence_id"]: (x["change"], x["levels"]) for x in report.compare_reports(old, new)["changes"]}
    assert got == {a["occurrence_id"]: (compare.SAME_VERDICT_DIFFERENT_FIELDS, ["semantics"]), b["occurrence_id"]: (compare.DIFFERENT_VERDICT, ["verdict"]),
                   c["occurrence_id"]: (compare.SAME_VERDICT_DIFFERENT_ISSUES, ["issues"]), d["occurrence_id"]: (report.INPUT_CHANGED, [])}  # fmt: skip
    new["results"].reverse()
    assert {x["occurrence_id"] for x in report.compare_reports(old, new)["changes"]} == set(got)  # the order of entries has no effect
    with pytest.raises(ValueError, match="identity scheme"):
        report.compare_reports(old, {**new, "schema": "other/2"})


def test_reports_follow_their_schemas():
    jsonschema = pytest.importorskip("jsonschema")
    for name, value in (("conformance-report-1", BASELINE), ("run-comparison-1", report.compare_reports(BASELINE, REPORT))):
        schema = json.loads((HOME / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(schema)
        jsonschema.Draft202012Validator(schema).validate(value)


def test_generated_text_is_current():
    from s16audit import identity

    index = json.dumps(identity.index(ENTRIES), indent=1, ensure_ascii=False) + "\n"
    assert (HOME / "data" / "identity-index.json").read_text(encoding="utf-8") == index
    assert (HOME / "docs" / "discrepancy-register.md").read_text(encoding="utf-8") == register.markdown(register.load())
    assert report.dump(BASELINE) == (HOME / "data" / "report.json").read_text(encoding="utf-8")
