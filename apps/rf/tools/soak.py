#!/usr/bin/env python3
"""Long run of the engine: losses, memory, processor load and latency.

Usage: python apps/rf/tools/soak.py --library PATH [--minutes 10] [--rate 10e6] [--output soak.json]

The library is the stand-in of the tests (see tests/conftest.py for how it is compiled) or, with the hardware, the real one;
``--library auto`` finds the real one. Without ``--library`` the built-in generator is used. The report says which it was.
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gsmr_rf.api import AnalysisConfig, ReceiverConfig, Source, State  # noqa: E402
from gsmr_rf.client import RfClient  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--library")
    p.add_argument("--minutes", type=float, default=10)
    p.add_argument("--rate", type=float, default=10e6)
    p.add_argument("--fft", type=int, default=4096)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    client = RfClient(library=None if a.library in (None, "auto") else a.library)
    source = Source.LIVE_RF if a.library else Source.SIMULATION
    client.set_source(source)
    client.set_receiver(ReceiverConfig(sample_rate=a.rate))
    client.set_analysis(AnalysisConfig(fft_size=a.fft))
    client.start()
    begun, reports, notes, frames, rows, device = time.perf_counter(), [], [], 0, 0, None
    while time.perf_counter() - begun < a.minutes * 60:
        u = client.poll()
        frames += u.spectrum is not None
        rows += len(u.waterfall)
        notes += [n.code for n in u.notifications]
        if u.performance:
            reports.append(u.performance)
        if u.status and u.status.device:
            device = f"{u.status.device.model} {u.status.device.serial}"
        if client.status.state is State.ERROR:
            break
        time.sleep(0.02)
    clean = client.close()
    settled = [r for r in reports if r.running_s > 30] or reports[1:]
    last = reports[-1]
    tenth = max(1, len(settled) // 10)
    memory = [round(statistics.median(r.engine_memory_mb for r in settled[k : k + tenth]), 1) for k in range(0, tenth * 10, tenth) if settled[k : k + tenth]]

    def top(name):
        return round(max(getattr(r, name) for r in settled), 3)

    def mean(name):
        return round(sum(getattr(r, name) for r in settled) / len(settled), 3)

    result = {
        "source": source, "device": device, "library": "stand-in or real, see device" if a.library else None, "system": platform.platform(),
        "processor": platform.processor() or platform.machine(), "python": platform.python_version(), "minutes": round(last.running_s / 60, 2),
        "sample_rate": a.rate, "fft_size": a.fft, "samples_received": last.samples_received, "mean_rate": round(last.samples_received / last.running_s),
        "lost_before_host": last.lost_before_host, "lost_buffer_full": last.lost_buffer_full, "skipped_analysis": last.skipped_analysis,
        "frames": last.frames, "frames_taken": frames, "waterfall_lines_taken": rows, "buffer_peak_percent": round(100 * top("buffer_peak"), 2),
        "callback_mean_us": mean("callback_mean_us"), "callback_max_us": top("callback_max_us"), "processing_mean_ms": mean("processing_mean_ms"),
        "processing_p95_ms": top("processing_p95_ms"), "latency_mean_ms": mean("latency_mean_ms"), "latency_max_ms": top("latency_max_ms"),
        "engine_cpu_percent": mean("engine_cpu_percent"), "memory_median_per_tenth_mb": memory, "memory_highest_mb": top("engine_memory_mb"),
        "notifications": sorted(set(notes)), "clean_shutdown": clean}  # fmt: skip
    print(json.dumps(result, indent=1))
    if a.output:
        a.output.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    grown = memory[-1] - memory[0]
    return 0 if clean and not notes and last.lost == 0 and grown < 10 else 1


if __name__ == "__main__":
    sys.exit(main())
