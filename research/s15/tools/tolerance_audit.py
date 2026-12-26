#!/usr/bin/env python3
"""How far may a saved number move before the two regression checks of the repository notice?

Usage: python3 research/s15/tools/tolerance_audit.py [--above 0.01]
Both checks accept a difference within a relative or an absolute tolerance, whichever is larger:
  tests/rf-dsp/test_rfdsp_laboratory.py   relative 1e-6, absolute 1e-9
  simulations/run_all.py --check          relative 2e-2, absolute 5e-3
The absolute part decides for small numbers. The table lists those that may move by more than --above.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]


def leaves(x, path):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, f"{path}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, f"{path}[{i}]")
    elif isinstance(x, float) and math.isfinite(x) and x:
        yield path, x


def audit():
    """(path, value, allowed relative change, relative tolerance that was intended)"""
    out = []
    for f in sorted((REPO / "simulations/rf-dsp/results").glob("e*.json")):
        out += [(p, v, 1e-9 / abs(v), 1e-6) for p, v in leaves(json.loads(f.read_text(encoding="utf-8"))["results"], f.stem)]
    saved = json.loads((REPO / "simulations/results/results.json").read_text(encoding="utf-8"))
    out += [(p, v, 5e-3 / abs(v), 2e-2) for p, v in leaves(saved, "gsmr_lab")]
    return [r for r in out if r[2] > r[3]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--above", type=float, default=0.01)
    a = ap.parse_args()
    rows = audit()
    for p, v, allowed, _ in sorted(rows, key=lambda r: -r[2]):
        if allowed > a.above:
            print(f"{p}: {v:.4g} may move by {'more than 100 %' if allowed > 1 else f'{100 * allowed:.2g} %'}")
    print(f"{len(rows)} numbers are guarded by the absolute part, {sum(r[2] > a.above for r in rows)} of them by less than {100 * a.above:g} %")


if __name__ == "__main__":
    main()
