#!/usr/bin/env python3
"""Build standards/change-request-table.md from standards/change-requests.json.

Usage: python3 tools/build_cr_table.py [--check]
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "standards" / "change-requests.json"
OUT = ROOT / "standards" / "change-request-table.md"


def load():
    return json.loads(SRC.read_text(encoding="utf-8"))


def states(r):
    """The states of one change request, kept apart as the evidence supports them."""
    out = [{"LISTED": "listed", "LISTED_OPTIONAL": "listed, optional", "NOT_LISTED": "not listed"}[r["listing"]], "approved"]
    out.append("in the baseline" if r["baseline_status"] == "IN_BASELINE" else "not in the baseline")
    if r["superseded_by"]:
        out.append("superseded in part")
    if r["verification"] != "COVER_READ":
        out.append("text not independently verified")
    return "; ".join(out)


def to_apply(r):
    """True when a reader of the baseline edition must still apply this change."""
    return r["listing"] == "LISTED" and r["baseline_status"] == "NOT_IN_BASELINE"


def clause_key(c):
    return [(int(n or 0), a) for n, a in re.findall(r"(\d*)([A-Za-z]*)(?:\.|$)", c)]


def clause_index(records, spec):
    index = {}
    for r in records:
        if r["baseline_spec"] == spec and r["listing"] != "NOT_LISTED" and r["baseline_status"] == "NOT_IN_BASELINE":
            for c in r["clauses"]:
                index.setdefault(c, []).append(r)
    return {c: index[c] for c in sorted(index, key=clause_key)}


def cell(s):
    return str(s or "").replace("|", "\\|")


def number(r):
    return r["id"] + (f" rev {r['revision']}" if r["revision"] else "")


def mark(r):
    return r["id"] + ("†" if r["superseded_by"] else "")


def render():
    data = load()
    rec = data["change_requests"]
    out = ["# Change request table", "",
           "Generated from [change-requests.json](change-requests.json) by `python3 tools/build_cr_table.py`. Do not edit.",
           "Method, reading guide and limits: [change request applicability](../docs/00-foundation/change-request-applicability.md).", ""]
    for spec in ("03.68", "04.18", "03.22"):
        rows = [r for r in rec if r["baseline_spec"] == spec]
        out += [f"## GSM {spec}", "", f"Baseline edition: {rows[0]['baseline_edition']}.", ""]
        for title, keep in (("Listed in TS 102 281", lambda r: r["listing"] != "NOT_LISTED"),
                            ("Not listed", lambda r: r["listing"] == "NOT_LISTED")):
            out += [f"### {title}, {spec}", "",
                    "| Change request | Release | Title | State | Edition with the change | Clauses | Applicability | Source | Ambiguity |",
                    "|---|---|---|---|---|---|---|---|---|"]
            for r in filter(keep, rows):
                gone = set(r["clauses_absent_from_baseline"])
                clauses = ", ".join(c + ("*" if c in gone else "") for c in r["clauses"]) or "not recorded"
                sup = f" Rewritten in part by {', '.join(r['superseded_by'])}." if r["superseded_by"] else ""
                out.append("| " + " | ".join(cell(x) for x in (number(r), r["release"], r["title"], states(r), r["incorporated_in"], clauses,
                                                              r["normative"] + "." + sup, r["source"], r["ambiguity"])) + " |")
            out.append("")
        out += [f"### Which clauses of {spec} are changed", "",
                "Listed changes that are not yet in the baseline edition. Apply them in order; † marks a change that a later listed one rewrites in part.", "",
                "| Clause | To apply | Optional |", "|---|---|---|"]
        for c, rs in clause_index(rec, spec).items():
            must = ", ".join(mark(r) for r in rs if to_apply(r))
            opt = ", ".join(mark(r) for r in rs if r["listing"] == "LISTED_OPTIONAL")
            star = "*" if any(c in r["clauses_absent_from_baseline"] for r in rs) else ""
            out.append(f"| {c}{star} | {must} | {opt} |")
        out.append("")
    out += ["\\* The clause does not exist in the baseline edition.", ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    text = render()
    if ap.parse_args().check:
        ok = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("change-request-table.md is up to date" if ok else "change-request-table.md is STALE")
        return 0 if ok else 1
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
