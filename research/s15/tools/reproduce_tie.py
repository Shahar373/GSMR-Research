#!/usr/bin/env python3
"""Show that the decision delay of the laboratory's linear equaliser depends on the last bit of the linear algebra library.

Usage: python3 research/s15/tools/reproduce_tie.py [--one]
Needs NumPy. It repeats the steps of rfdsplab.equalization.linear_equalizer without importing it, once for each processor
type that OpenBLAS can be told to assume (OPENBLAS_CORETYPE), and prints the exact answer next to them. With --one only the
present process is used and the delays are printed as JSON. A core type that the processor cannot run is reported as failed.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from s15ref.multipath import exact_fit, stable_argmax  # noqa: E402

CHANNEL, TAPS, SNR_DB = ("0.6", "1", "0.6"), 21, (0, 2, 4, 6, 8, 10, 12, 14)
CORES = ("Prescott", "Nehalem", "Sandybridge", "Haswell", "Zen", "SkylakeX")


def exact_best(db):
    """Every delay that is best in exact rational arithmetic."""
    fit = exact_fit(CHANNEL, TAPS, 10 ** (-db / 10))
    return [i for i, v in enumerate(fit) if v == max(fit)]


def numpy_scores(db):
    import numpy as np

    h = np.array([float(v) for v in CHANNEL])
    h = (h / np.linalg.norm(h)).astype(complex)
    conv = np.zeros((TAPS + len(h) - 1, TAPS), complex)
    for k in range(TAPS):
        conv[k:k + len(h), k] = h
    gram_inv = np.linalg.pinv(conv.conj().T @ conv + 10 ** (-db / 10) * np.eye(TAPS))
    return np.einsum("ij,jk,ik->i", conv, gram_inv, conv.conj()).real


def main():
    import numpy as np

    if "--one" in sys.argv:
        print(json.dumps([int(np.argmax(numpy_scores(db))) for db in SNR_DB]))
        return
    print(f"NumPy {np.__version__}\nEb/N0 (dB)            {SNR_DB}")
    print("exact, all best      ", [exact_best(db) for db in SNR_DB])
    print("stable_argmax        ", [stable_argmax(numpy_scores(db).tolist()) for db in SNR_DB])
    for core in (None, *CORES):
        env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", **({"OPENBLAS_CORETYPE": core} if core else {})}
        r = subprocess.run([sys.executable, __file__, "--one"], env=env, capture_output=True, text=True)
        print(f"argmax, {core or 'this machine':13}", r.stdout.strip() or "failed")


if __name__ == "__main__":
    main()
