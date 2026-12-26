#!/usr/bin/env python3
"""List the numbers in which another run of the ten experiments differs from the committed results.

Usage: python3 research/s15/tools/compare_runs.py DIRECTORY [--rel 1e-6]
Produce DIRECTORY with the interpreter to be examined, one process per experiment:
    python tools/rf-dsp/run_experiments.py --output DIRECTORY
Differences smaller than --rel are only counted.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

SAVED = Path(__file__).resolve().parents[3] / "simulations/rf-dsp/results"


def walk(a, b, path):
    if isinstance(a, dict) and isinstance(b, dict) and a.keys() == b.keys():
        for k in a:
            yield from walk(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            yield from walk(x, y, f"{path}[{i}]")
    elif a != b:
        numbers = all(isinstance(v, (int, float)) for v in (a, b))
        yield path, a, b, abs(a - b) / max(abs(a), abs(b)) if numbers else float("inf")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("directory", type=Path)
    ap.add_argument("--rel", type=float, default=1e-6)
    a = ap.parse_args()
    for f in sorted(SAVED.glob("e*.json")):
        other = json.loads((a.directory / "results" / f.name).read_text(encoding="utf-8"))["results"]
        found = list(walk(json.loads(f.read_text(encoding="utf-8"))["results"], other, f.stem))
        large = [d for d in found if d[3] > a.rel]
        print(f"{f.stem}: {len(found)} differ, {len(large)} by more than {a.rel:g}")
        for path, x, y, rel in large:
            print(f"    {path}: committed {x}, other {y}, relative {rel:.2g}")


if __name__ == "__main__":
    main()
