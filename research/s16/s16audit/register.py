"""Discrepancy register: ``register/discrepancies.json`` is written by hand, the Markdown version is generated."""

from __future__ import annotations

import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "register" / "discrepancies.json"
CATEGORIES = {
    "DECODER_DEFECT": "The decoder deviates from a text that decides the case",
    "MISSING_CHECK": "A rule is broken and the decoder does not report it; the documents leave the reaction open",
    "INTERPRETATION": "The editions or clauses disagree, or the decoder decides what they leave open",
    "FIXTURE_DATA": "Property of the packaged files",
    "INTEGRATION": "Behaviour of the desktop application or of the interface it uses",
}
SEVERITIES = {"HIGH": "wrong or hidden result in normal use", "MEDIUM": "wrong result for rare data, or a misleading record", "LOW": "missing hint or label",
              "INFO": "no action needed for the decoder"}  # fmt: skip


def load() -> dict:
    d = json.loads(SOURCE.read_text(encoding="utf-8"))
    ids = [x["id"] for x in d["discrepancies"]]
    if len(ids) != len(set(ids)):
        raise ValueError("an identifier is used twice")
    for x in d["discrepancies"]:
        if x["category"] not in CATEGORIES or x["severity"] not in SEVERITIES:
            raise ValueError(f"{x['id']}: category or severity")
    return d


def markdown(d: dict) -> str:
    items = d["discrepancies"]
    out = ["# Discrepancy register, session S16", "", "Generated from `register/discrepancies.json` by `python3 -m s16audit data`. Do not edit.", "",
           "Identifiers are permanent. They belong to S16 and are not `DISC` numbers: the project register is outside the area of this session. "
           "[Proposed entries](audit-report.md#proposed-entries-for-the-project-register) are listed in the audit report.", "",
           "| ID | Category | Severity | Title |", "|---|---|---|---|"]  # fmt: skip
    out += [f"| [{x['id']}](#{x['id'].lower()}) | {x['category']} | {x['severity']} | {x['title']} |" for x in items]
    out += ["", "| Category | Meaning |", "|---|---|"] + [f"| {k} | {v} |" for k, v in CATEGORIES.items()]
    out += ["", "| Severity | Meaning |", "|---|---|"] + [f"| {k} | {v} |" for k, v in SEVERITIES.items()]
    for x in items:
        out += ["", f"## {x['id']}", "", f"**{x['title']}** ({x['category']}, {x['severity']})", "", f"- Basis: {x['basis']}", f"- Expected: {x['expected']}",
                f"- Observed: {x['observed']}", f"- Evidence: {x['evidence']}", f"- Recommendation: {x['recommendation']}"]  # fmt: skip
        if x.get("related"):
            out.append(f"- Related: {x['related']}")
        for c in x.get("cases", ()):
            out.append(f"- Case `{c['probe']}`: {c['container']}, version {c['version']}, {c['bit_length']} bits, `{c['hex']}`")
    return "\n".join(out) + "\n"
