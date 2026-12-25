#!/usr/bin/env python3
"""Consistency checks for the Session S4 research files.

Usage: python3 research/israel-railways/validate.py
Checks JSON/CSV structure, evidence and source references, duplicate IDs and
URLs, relative links and Mermaid fences. It does not fetch web pages.
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RI = ROOT / "research/israel-railways"
RF = ROOT / "research/funkwerk"
RQ = ROOT / "requirements/israel-railways"
OWNED = [RI, RF, RQ, ROOT / "docs/israel-railways", ROOT / "docs/funkwerk"]
EV_ID = re.compile(r"\b(?:ISR|FW|STD|OT)-[EV]\d{3}\b")
SRC_ID = re.compile(r"\bS-(?:IL|NW|FW|OT|ST)-[A-Z0-9]+(?:-[A-Z0-9]+)?\b")
errors = []


def err(message):
    errors.append(message)


def rows(path):
    with path.open(encoding="utf-8", newline="") as handle:
        table = list(csv.reader(handle))
    width = len(table[0])
    for number, row in enumerate(table[1:], 2):
        if len(row) != width:
            err(f"{path.name}:{number}: {len(row)} columns, expected {width}")
    ids = [row[0] for row in table[1:]]
    # suppliers.csv may repeat an organisation, once per role
    if path.name != "suppliers.csv" and len(ids) != len(set(ids)):
        err(f"{path.name}: duplicate IDs")
    return [dict(zip(table[0], row)) for row in table[1:]]


data = json.loads((RI / "evidence.json").read_text(encoding="utf-8"))
evidence = {entry["id"]: entry for entry in data["evidence"]}
if len(evidence) != len(data["evidence"]):
    err("evidence.json: duplicate IDs")
sources = {row["source_id"]: row for row in rows(RI / "sources.csv")}
urls = [row["url"] for row in sources.values()]
if len(urls) != len(set(urls)):
    err("sources.csv: duplicate URLs")
for row in sources.values():
    if not row["url"].startswith("http"):
        err(f"{row['source_id']}: bad URL")
    if not row["publication_date"]:
        err(f"{row['source_id']}: missing publication date (use n.d.)")

need = ("claim", "source_id", "classification", "original_language",
        "original_document_title", "publisher", "publication_date", "url",
        "hebrew_explanation", "confidence", "event_date")
for key, entry in evidence.items():
    for field in need:
        if not entry.get(field):
            err(f"{key}: empty {field}")
    if entry["classification"] not in data["classification_values"]:
        err(f"{key}: unknown classification {entry['classification']}")
    if entry["confidence"] not in data["confidence_values"]:
        err(f"{key}: unknown confidence {entry['confidence']}")
    source = sources.get(entry["source_id"])
    if source is None:
        err(f"{key}: unknown source {entry['source_id']}")
    elif source["access_status"] != "REVIEWED" and entry["confidence"] == "HIGH":
        err(f"{key}: HIGH confidence on a source that was not read")

STATUS = {"CONFIRMED", "PROBABLE", "POSSIBLE_MATCH", "INSUFFICIENT_EVIDENCE",
          "CONTRADICTED", "UNKNOWN"}
for row in rows(RI / "claim-register.csv"):
    if row["status"] not in STATUS:
        err(f"{row['claim_id']}: unknown status {row['status']}")

files = [f for d in OWNED for f in sorted(d.rglob("*")) if f.is_file()]
cited = set()
for path in files:
    if path.suffix == ".csv":
        rows(path)
    if path.suffix not in (".csv", ".md"):
        continue
    text = path.read_text(encoding="utf-8")
    found = set(EV_ID.findall(text))
    if path.suffix == ".md" or path.name != "sources.csv":
        cited |= found
    for key in sorted(found - evidence.keys()):
        err(f"{path.relative_to(ROOT)}: unknown evidence {key}")
    for key in sorted(set(SRC_ID.findall(text)) - sources.keys()):
        err(f"{path.relative_to(ROOT)}: unknown source {key}")
    if path.suffix == ".md":
        if text.count("```") % 2:
            err(f"{path.relative_to(ROOT)}: unbalanced code fence")
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if target.startswith(("http", "#", "mailto:")):
                continue
            if not (path.parent / target.split("#")[0]).exists():
                err(f"{path.relative_to(ROOT)}: broken link {target}")

uncited = sorted(evidence.keys() - cited)
print(f"evidence={len(evidence)} sources={len(sources)} "
      f"reviewed={sum(r['access_status'] == 'REVIEWED' for r in sources.values())} files={len(files)}")
print("evidence not cited outside evidence.json/sources.csv:", ", ".join(uncited) or "none")
for message in errors:
    print("ERROR", message)
print("RESULT:", "FAIL" if errors else "PASS")
sys.exit(bool(errors))
