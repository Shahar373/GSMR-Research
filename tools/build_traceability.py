#!/usr/bin/env python3
"""Build standards/traceability.csv from standards/requirements.json.

Usage: python3 tools/build_traceability.py [--check]
"""
import argparse
import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "standards" / "requirements.json"
OUT = ROOT / "standards" / "traceability.csv"
FIELDS = ["id", "description", "specification", "section", "section_verified", "release_applicability", "classification",
          "origin", "phase", "research_status", "validation_method", "evidence", "open_questions", "confidence"]


def render():
    buf = io.StringIO()
    w = csv.DictWriter(buf, FIELDS, lineterminator="\n")
    w.writeheader()
    for r in json.loads(SRC.read_text(encoding="utf-8"))["requirements"]:
        w.writerow({**r, "section": r["section"] or "", "open_questions": "; ".join(r["open_questions"])})
    return buf.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    text = render()
    if ap.parse_args().check:
        ok = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("traceability.csv is up to date" if ok else "traceability.csv is STALE")
        return 0 if ok else 1
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
