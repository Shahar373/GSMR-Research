"""The evidence validator: each rule is shown to reject a bad entry."""

import copy

import pda_evidence as pda
import pytest

CATALOG = {
    "sources": [
        {
            "id": "SRC-P", "version": "1", "tier": "primary", "access": "TEXT_HELD",
            "corpus_key": "p", "pdf_sha256": "0", "url": "https://example.invalid/p",
        },
        {"id": "SRC-Q", "version": "1", "tier": "primary", "access": "CATALOGUE_ONLY", "url": "https://example.invalid/q"},
    ]
}  # fmt: skip


def cite(source="SRC-P", stance="supports", **changes):
    base = {"source_id": source, "specification_version": "1", "section": "4.2", "section_verified": source == "SRC-P"}
    return {**base, "anchor": "the greenhouse door shall stay shut", "stance": stance, **changes}


def entry(eid="PDA-TST-001", **changes):
    base = {
        "id": eid,
        "description": "A statement that is long enough.",
        "protocol_family": "methodology",
        "statement_type": "specification_fact",
        "subject_level": "not_applicable",
        "sources": [cite()],
        "derived_from": [],
        "confidence": "high",
        "classification": "VERIFIED_PRIMARY",
        "applicable_release": ["Rel-4"],
        "assumptions": [],
        "validation": {"status": "SUPPORTED", "method": "primary_text_check"},
        "remaining_questions": [],
    }
    return {**base, **changes}


def verdict(status, method="none"):
    return {"status": status, "method": method}


def errors(*entries):
    return list(pda.semantic_errors({"statements": list(entries)}, CATALOG))


def test_a_sound_register_has_no_findings():
    child = entry("PDA-TST-002", sources=[], classification="DERIVED", derived_from=["PDA-TST-001"])
    assert errors(entry(), child) == []


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"sources": [cite(source_id="X")]}, "unknown source"),
        ({"sources": [cite(specification_version="2")]}, "catalogue has 1"),
        ({"sources": [cite(source="SRC-Q", section_verified=True)]}, "consulted text"),
        ({"sources": [cite(anchor="cell")]}, "too short"),
        ({"sources": [cite(source="SRC-Q")]}, "VERIFIED_PRIMARY without"),
        ({"classification": "VERIFIED_SECONDARY"}, "none of it verified"),
        ({"classification": "DERIVED"}, "must name the statements"),
        ({"classification": "CONFLICTING_SOURCES"}, "needs both"),
        (
            {"classification": "CONFLICTING_SOURCES", "sources": [cite(), cite(stance="contradicts")]},
            "cannot be SUPPORTED",
        ),
        ({"classification": "UNKNOWN", "validation": verdict("NOT_TESTED")}, "must state what remains open"),
        ({"classification": "HYPOTHESIS", "remaining_questions": ["why?"]}, "settled verdict"),
        ({"validation": verdict("NOT_SUPPORTED")}, "missing evidence is NOT_ESTABLISHED"),
        ({"subject_level": "operational_behaviour"}, "was not observed"),
        (
            {"protocol_family": "asci", "validation": verdict("SUPPORTED", "synthetic_test")},
            "only support statements about",
        ),
        ({"derived_from": ["PDA-TST-009"]}, "unknown statement"),
        ({"derived_from": ["PDA-TST-001"]}, "circular"),
    ],
)
def test_each_rule_rejects_a_bad_entry(changes, message):
    found = errors(entry(**changes))
    assert any(message in e for e in found), found


def test_confidence_cannot_exceed_a_premise_and_ids_are_unique():
    weak = entry(confidence="low")
    child = entry("PDA-TST-002", sources=[], classification="DERIVED", derived_from=["PDA-TST-001"])
    assert any("more confident" in e for e in errors(weak, child))
    assert any("duplicate" in e for e in errors(entry(), entry()))


def test_schema_rejects_wrong_shapes_and_unknown_keywords():
    _, _, schema = pda.load()
    good = {"schema": "evidence-register/1", "statements": [entry()]}
    assert list(pda.schema_errors(good, schema, schema)) == []
    for path, value in [
        ("id", "X-1"),
        ("confidence", "certain"),
        ("sources", {}),
        ("extra", 1),
        ("description", "short"),
    ]:
        bad = copy.deepcopy(good)
        bad["statements"][0][path] = value
        assert list(pda.schema_errors(bad, schema, schema)), path
    with pytest.raises(NotImplementedError):
        list(pda.schema_errors(1, {"minimum": 3}, {}))


def test_catalogue_rules():
    bad = {
        "sources": [{"id": "A", "access": "TEXT_HELD", "url": None}, {"id": "A", "access": "NOT_OBTAINED", "url": None}]
    }
    found = list(pda.catalog_errors(bad))
    assert len(found) == 3


TEXT = """
4.1   Doors ............................ 7
4.2   Windows .......................... 8
4.1   Doors
The greenhouse door shall
stay shut at night.
4.2   Windows
Windows may be open.
5     Watering plan
The greenhouse roof is glass.
"""


@pytest.mark.parametrize(
    ("section", "anchor", "outcome"),
    [
        ("4.1", "greenhouse door shall stay shut", "OK"),
        ("4", "Windows may be open.", "OK"),
        ("4.2", "greenhouse door shall stay shut", "SECTION_MISMATCH"),
        ("4.1", "Windows may be open.", "SECTION_MISMATCH"),
        ("4.2", "The greenhouse roof is glass.", "SECTION_MISMATCH"),
        ("9.9", "Windows may be open.", "SECTION_MISMATCH"),
        ("4.1", "a phrase that is not there", "ANCHOR_MISSING"),
    ],
)
def test_locate_finds_the_phrase_in_the_right_clause(section, anchor, outcome):
    text = TEXT.replace("4.1   Doors\n", "4     House rules\n4.1   Doors\n", 1)
    assert pda.locate(text, section, anchor) == outcome


def test_missing_texts_are_reported_and_not_counted_as_verified(tmp_path):
    register = {"statements": [entry()]}
    assert [r.outcome for r in pda.check_citations(register, CATALOG, tmp_path)] == ["NO_TEXT"]
    (tmp_path / "p.txt").write_text("4.2 Doors\nthe greenhouse door shall stay shut\n")
    assert [r.outcome for r in pda.check_citations(register, CATALOG, tmp_path)] == ["OK"]


def test_document_checks(tmp_path):
    doc = tmp_path / "a.md"
    doc.write_text("See PDA-TST-001, PDA-TST-404 and [this](gone.md).\n```\n")
    found = list(pda.doc_errors([doc], {"PDA-TST-001", "PDA-TST-002"}, set()))
    assert [e.split(": ", 1)[1].split(" PDA")[0] for e in found[:2]] == [
        "unbalanced code fence",
        "cites unknown evidence",
    ]
    assert any("broken link gone.md" in e for e in found)
    assert "PDA-TST-002: in the register but cited by no document" in found
