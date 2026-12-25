#!/usr/bin/env python3
"""Download catalogued documents from their official URLs into external/ (git-ignored).

Usage: python3 tools/fetch_standards.py ID [ID ...]
       python3 tools/fetch_standards.py --family "Physical layer"

Files are compared with the SHA-256 recorded when the document was reviewed. A
mismatch means that the publisher replaced the file: the review must be repeated.
Requests are sequential with a pause so that public servers are not burdened.
"""
import argparse
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "external"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--family")
    a = ap.parse_args()
    entries = json.loads((ROOT / "standards/catalog.json").read_text(encoding="utf-8"))["entries"]
    chosen = [e for e in entries if e["id"] in a.ids or (a.family and e["family"] == a.family)]
    unknown = set(a.ids) - {e["id"] for e in entries}
    if unknown or not chosen:
        ap.error(f"nothing to fetch; unknown ids: {sorted(unknown)}")
    DEST.mkdir(exist_ok=True)
    status = 0
    for e in chosen:
        if not e["retrieved"]:
            print(f"{e['id']}: skipped, {e['access_limitations'] or 'not retrievable'}")
            continue
        try:
            req = urllib.request.Request(e["source_url"], headers={"User-Agent": "Mozilla/5.0 (research catalogue check)"})
            data = urllib.request.urlopen(req, timeout=60).read()
        except OSError as err:
            print(f"{e['id']}: failed, {err}")
            status = 1
            continue
        ok = not e["sha256"] or hashlib.sha256(data).hexdigest() == e["sha256"]
        (DEST / f"{e['id']}{Path(e['source_url']).suffix or '.bin'}").write_bytes(data)
        print(f"{e['id']}: {'unchanged since review' if ok else 'CHANGED since review'}")
        status |= not ok
        time.sleep(2)
    return status


if __name__ == "__main__":
    sys.exit(main())
