#!/usr/bin/env python3
"""Measure the decoder alone, without any user interface, on the committed fixtures.

    python3 tools/decoder/benchmark.py [--sizes 1000 10000 100000] [--json RESULT.json]

Each batch runs in a new process and repeats the committed messages in order until the size is reached. Two paths are
measured: ``decode`` (octets to the field tree) and ``document`` (everything an inspector shows, including texts).
Results are dropped after each message, as a list view would do. Loading the fixtures and definitions is not in the
times. The time of drawing is measured by s6_trial.py.
"""

import argparse
import gc
import json
import math
import os
import platform
import resource
import subprocess
import sys
from array import array
from collections import Counter
from pathlib import Path
from time import perf_counter, perf_counter_ns

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "decoder"))


def resident() -> int:
    """Memory in use now, in octets (Linux)."""
    return int(Path("/proc/self/statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE")


def rank(ordered: list, share: float):
    """Nearest rank: the smallest value that at least this share of the messages does not exceed."""
    return ordered[max(0, math.ceil(len(ordered) * share) - 1)]


def batch(path: str, size: int) -> dict:
    from railproto.fixtures import decode_fixture, load_file
    from railproto.inspector import document

    fixtures = [f for name in sorted((ROOT / "decoder/fixtures").glob("*.json")) for f in load_file(name)]
    run = decode_fixture if path == "decode" else document
    first = [document(f)["verdict"] for f in fixtures]  # also loads all definitions
    verdicts, exceptions, changed, bits = Counter(), 0, 0, 0
    times = array("q", bytes(8 * size))  # fixed size, so that the measurement does not count as growth
    gc.collect()
    before = resident()
    started = perf_counter()
    for k in range(size):
        f = fixtures[k % len(fixtures)]
        t = perf_counter_ns()
        try:
            r = run(f)
        except Exception:
            exceptions += 1
            continue
        finally:
            times[k] = perf_counter_ns() - t
        verdict = str(r.verdict) if path == "decode" else r["verdict"]
        verdicts[verdict] += 1
        changed += verdict != first[k % len(fixtures)]
        bits += f.bit_length
    wall = perf_counter() - started
    r = None
    gc.collect()
    after = resident()
    times = sorted(times)
    ms = 1e-6
    return {
        "path": path, "messages": size, "distinct": min(size, len(fixtures)), "mean_bits": round(bits / size, 1),
        "messages_per_second": round(size / wall), "median_ms": round(rank(times, 0.5) * ms, 3), "p95_ms": round(rank(times, 0.95) * ms, 3),
        "p99_ms": round(rank(times, 0.99) * ms, 3), "max_ms": round(times[-1] * ms, 3),
        "peak_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1), "growth_mib": round((after - before) / 2**20, 2),
        "exceptions": exceptions, "changed_verdicts": changed, "verdicts": dict(sorted(verdicts.items())),
    }  # fmt: skip


def machine() -> dict:
    info = Path("/proc/cpuinfo").read_text() if Path("/proc/cpuinfo").exists() else ""
    model = next((x.split(":", 1)[1].strip() for x in info.splitlines() if x.startswith("model name")), platform.processor())
    memory = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30
    return {"processor": model, "logical_processors": os.cpu_count(), "memory_gib": round(memory, 1), "system": f"{platform.system()} {platform.release()}",
            "python": f"{platform.python_implementation()} {platform.python_version()}"}  # fmt: skip


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sizes", nargs="+", type=int, default=[1000, 10000, 100000])
    ap.add_argument("--json", type=Path)
    ap.add_argument("--one", nargs=2, help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.one:
        print(json.dumps(batch(a.one[0], int(a.one[1]))))
        return 0
    out = {"machine": machine(), "batches": []}
    print(json.dumps(out["machine"]))
    for path in ("decode", "document"):
        for size in a.sizes:
            done = subprocess.run([sys.executable, __file__, "--one", path, str(size)], capture_output=True, text=True, check=True)
            out["batches"].append(json.loads(done.stdout))
            print(done.stdout.strip(), flush=True)
    if a.json:
        a.json.write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
