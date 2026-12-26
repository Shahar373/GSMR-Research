"""Versioned conformance report ``s16-conformance-report/1`` and the comparison of two reports."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from . import adapter, compare, expectations, identity, inventory, oracle
from .reference import FOLDER, load

SCHEMA = "s16-conformance-report/1"
BASE_COMMIT = "88c38680db7c0e9d963a059e91a76ec6501f8c50"

# Class of an entry. The order is the order of precedence.
DECODER_DIFFERENCE = "DECODER_DIFFERENCE"  # the decoder deviates from what the documents determine
SOURCE_CONTRADICTION = "SOURCE_CONTRADICTION"  # rows and layout contradict each other; decoder and reference agree
OPEN_RULE = "OPEN_RULE"  # fields agree; the documents leave the reaction to a broken rule open
AGREES_FAULT = "AGREES_FAULT"  # decoder and reference agree that the data is not valid
AGREES = "AGREES"
CLASSES = (DECODER_DIFFERENCE, SOURCE_CONTRADICTION, OPEN_RULE, AGREES_FAULT, AGREES)


def tree_digest(folder: Path) -> str:
    """Digest of the source and data files of the decoder under test, independent of git."""
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        if p.is_file() and p.suffix in (".py", ".json"):
            h.update(f"{p.relative_to(folder).as_posix()}\0{hashlib.sha256(p.read_bytes()).hexdigest()}\n".encode())
    return h.hexdigest()


def examine(e: inventory.Entry) -> dict:
    x = oracle.expect(e.data, e.kind, e.bit_length, e.session_version)
    o = adapter.observe_entry(e)
    actual = compare.from_observation(o)
    c = compare.compare(compare.from_expectation(x), actual)
    rows = expectations.check_rows(e, x)
    marks = Counter(expectations.provenance(e))
    silent = adapter.unreported(x, o)
    if c.outcome != compare.IDENTICAL:
        kind = DECODER_DIFFERENCE
    elif rows.status == expectations.CONTRADICT:
        kind = SOURCE_CONTRADICTION
    elif len(x.verdicts) > 1:
        kind = OPEN_RULE
    else:
        kind = AGREES if x.verdict == oracle.ACCEPTED else AGREES_FAULT
    first = None if rows.first is None else {"row": rows.first, "published": rows.published, "reference": rows.reference}
    return {
        "entry": e.key, "content_id": identity.entry_content_id(e), "occurrence_id": identity.occurrence_id(e),
        "evidence": "LABORATORY" if e.origin == "LAB_GENERATED" else "PUBLISHED_ROWS",
        "container": e.kind, "declared_version": e.session_version, "applied_version": x.applied or None,
        "expected": {"verdicts": sorted(x.verdicts), "rules": x.rules(), "certain_to": x.certain_to, "bit_length": e.bit_length},
        "published": {"rows": len(e.rows), "status": rows.status, "first_difference": first,
                      "values_not_published": {k: marks[k] for k in (expectations.PLACEHOLDER, expectations.REINTERPRETED, expectations.ASSUMED) if marks[k]}},
        "recorded": expectations.check_recorded(e, x),
        "observed": {"verdict": o.verdict, "issues": list(actual.issues), "digests": compare.digests(actual)},
        "outcome": c.outcome, "class": kind, "differences": [d.to_dict() for d in c.differences], "unreported_rules": silent,
    }  # fmt: skip


def build(entries: list | None = None) -> dict:
    entries = inventory.load() if entries is None else entries
    results = [examine(e) for e in entries]
    load()
    return {
        "schema": SCHEMA, "identity_scheme": identity.SCHEME,
        "subject": {"decoder": "railproto.etcs", "base_commit": BASE_COMMIT, "tree_sha256": tree_digest(inventory.ROOT / "decoder" / "railproto")},
        "reference": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(FOLDER.iterdir()) if p.is_file()},
        "inputs": inventory.digests(),
        "summary": summary(results), "results": results,
    }  # fmt: skip


def summary(results: list) -> dict:
    def count(key):
        return dict(sorted(Counter(key(r) for r in results).items()))

    return {
        "entries": len(results), "distinct_contents": len({r["content_id"] for r in results}), "distinct_occurrences": len({r["occurrence_id"] for r in results}),
        "class": count(lambda r: r["class"]), "outcome": count(lambda r: r["outcome"]), "container": count(lambda r: r["container"]),
        "evidence": count(lambda r: r["evidence"]), "published_status": count(lambda r: r["published"]["status"]),
        "expected_verdict": count(lambda r: "|".join(r["expected"]["verdicts"])), "observed_verdict": count(lambda r: r["observed"]["verdict"]),
        "entries_with_unreported_rules": sum(bool(r["unreported_rules"]) for r in results),
    }  # fmt: skip


def dump(report: dict) -> str:
    """One line for each result, so that a change of one fixture is a change of one line."""
    head = {k: v for k, v in report.items() if k != "results"}
    text = json.dumps(head, ensure_ascii=False, indent=1)
    lines = ",\n".join("  " + json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in report["results"])
    return f'{text[:-2]},\n "results": [\n{lines}\n ]\n}}\n'


# ---- two runs
ADDED, REMOVED, INPUT_CHANGED, EXPECTATION_CHANGED = "ADDED", "REMOVED", "INPUT_CHANGED", "EXPECTATION_CHANGED"


def compare_reports(old: dict, new: dict) -> dict:
    """What changed between two runs, joined by occurrence and content and not by file, id or position.

    Digests are enough to find a changed field behind an unchanged verdict. The names of the fields need the reports'
    inputs: ``explain`` in the command line tool decodes the fixture again.
    """
    for r in (old, new):
        if r.get("schema") != SCHEMA or r.get("identity_scheme") != identity.SCHEME:
            raise ValueError(f"not a {SCHEMA} report with identity scheme {identity.SCHEME}")

    def table(report):
        out: dict[str, dict] = {}
        for r in report["results"]:
            out.setdefault(r["occurrence_id"], r)
        return out

    a, b, changes = table(old), table(new), []
    for key in sorted(a.keys() | b.keys()):
        x, y = a.get(key), b.get(key)
        if x is None or y is None:
            changes.append({"occurrence_id": key, "change": ADDED if x is None else REMOVED, "levels": []})
            continue
        if x["content_id"] != y["content_id"]:
            changes.append({"occurrence_id": key, "change": INPUT_CHANGED, "levels": []})
            continue
        p, q = x["observed"], y["observed"]
        levels = (["verdict"] if p["verdict"] != q["verdict"] else []) + (["issues"] if p["issues"] != q["issues"] else [])
        levels += [v for v in ("structure", "raw", "semantics") if p["digests"][v] != q["digests"][v]]
        if levels:
            change = (compare.DIFFERENT_VERDICT if "verdict" in levels else compare.SAME_VERDICT_DIFFERENT_FIELDS if set(levels) - {"issues"}
                      else compare.SAME_VERDICT_DIFFERENT_ISSUES)  # fmt: skip
            changes.append({"occurrence_id": key, "change": change, "levels": levels})
        elif x["expected"] != y["expected"]:
            changes.append({"occurrence_id": key, "change": EXPECTATION_CHANGED, "levels": []})
    return {"schema": "s16-run-comparison/1", "compared": len(a.keys() & b.keys()), "summary": dict(sorted(Counter(c["change"] for c in changes).items())),
            "changes": changes}  # fmt: skip
