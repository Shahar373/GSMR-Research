#!/usr/bin/env python3
"""Cost of the schedule reader and of the laboratory feed, without any window.

Usage: python research/s17/tools/bench_reader.py [--rows 10000] [--rounds 5]
"""

import argparse
import gc
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import s17lib as lib  # noqa: E402

from gsmr_analyzer.core.engine import Simulation  # noqa: E402
from gsmr_analyzer.core.scenarios import SCENARIOS  # noqa: E402
from gsmr_analyzer.sources.lab import LabFeedSource, LabFeedWriter  # noqa: E402
from gsmr_analyzer.sources.runner import SourceRunner  # noqa: E402
from gsmr_analyzer.ui.schedule import Schedule  # noqa: E402

HERE = Path(__file__).resolve().parents[1]


def read_all(path: Path, recs: list, wanted: list[int], decode: bool) -> dict:
    """One complete pass. ``polls`` includes the header and END."""
    source, got, poll_us, work_us = Schedule(path, recs), [], [], []
    gc.collect()
    memory, cpu, begin = lib.rss_mb(), time.process_time(), time.perf_counter()
    while True:
        t = time.perf_counter_ns()
        try:
            r = source.poll()
        except StopIteration:
            break
        finally:
            poll_us.append((time.perf_counter_ns() - t) / 1000)
        if r is None:
            continue
        if decode:
            t = time.perf_counter_ns()
            r.decoded()
            work_us.append((time.perf_counter_ns() - t) / 1000)
        got.append(r.no)
    wall, cpu = time.perf_counter() - begin, time.process_time() - cpu
    return {"events": len(got), "same_order_and_content": got == wanted, "lost": max(0, len(wanted) - len(got)), "wall_s": wall,
            "events_per_s": len(got) / wall, "cpu_share_of_one_processor": cpu / wall, "memory_growth_mb": lib.rss_mb() - memory,
            "poll_us": lib.percentiles(poll_us), **({"decode_us": lib.percentiles(work_us)} if decode else {})}  # fmt: skip


def idle_poll(path: Path, recs: list, count: int = 5000) -> dict:
    """A poll while the producer has not yet finished the next line."""
    path.write_text(f"{lib.HEADER}\n0,0", encoding="utf-8")
    source, times = Schedule(path, recs), []
    source.poll()
    for _ in range(count):
        t = time.perf_counter_ns()
        assert source.poll() is None
        times.append((time.perf_counter_ns() - t) / 1000)
    return lib.percentiles(times)


def lab_feed(folder: Path, count: int, rate: int | None) -> dict:
    """Events through the file, the source thread and the bounded queue. ``rate`` None: the whole file as one burst."""
    frames = [e.raw for e in Simulation(SCENARIOS["HIGH_ACTIVITY"]).generate(count * 2) if e.status != "LOST"][:count]
    path = folder / f"feed-{rate}.jsonl"
    runner = SourceRunner(LabFeedSource(path))
    runner.start()
    time.sleep(0.1)
    writer = LabFeedWriter(path, "S17 benchmark", "synthetic DEMO-TLV frames", "bench")
    while runner.status().link != "CONNECTED":  # the first attempt can wait 0.5 s; that is not part of the delivery
        time.sleep(0.01)
    sent = 0
    events, age_ms = [], []
    cpu, begin = time.process_time(), time.perf_counter()
    while len(events) < count and time.perf_counter() - begin < 60:
        due = count if rate is None else min(count, int((time.perf_counter() - begin) * rate))
        while sent < due:
            writer.send(frames[sent])
            sent += 1
        new = runner.collect().events
        now = time.time_ns() // 1000
        events += new
        age_ms += [(now - e.utc_us) / 1000 for e in new]
        time.sleep(0.005)
    wall, cpu = time.perf_counter() - begin, time.process_time() - cpu
    c = runner.status().counters
    runner.stop()
    writer.close()
    return {"events": len(events), "rate_requested": rate or "burst", "events_per_s": len(events) / wall, "same_frames_in_order": [e.raw for e in events] == frames,
            "dropped": c.dropped, "missing": c.missing, "rejected": c.rejected, "cpu_share_of_one_processor": cpu / wall,
            "age_on_delivery_ms": lib.percentiles(age_ms)}  # fmt: skip


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--rows", type=int, default=10_000)
    p.add_argument("--rounds", type=int, default=5)
    a = p.parse_args()
    recs = lib.records()
    wanted = [i % len(recs) for i in range(a.rows)]
    with tempfile.TemporaryDirectory() as t:
        path = Path(t) / "schedule.csv"
        path.write_text(f"{lib.HEADER}\n{lib.rows(recs, wanted)}END\n", encoding="utf-8")
        read_all(path, recs, wanted, False)  # warm the file cache
        result = {"environment": lib.environment(), "schedule_rows": a.rows, "file_bytes": path.stat().st_size,
                  "reader_only": [read_all(path, recs, wanted, False) for _ in range(a.rounds)],
                  "reader_and_decoder": [read_all(path, recs, wanted, True) for _ in range(a.rounds)],
                  "idle_poll_us": idle_poll(Path(t) / "idle.csv", recs),
                  "lab_feed_burst": lab_feed(Path(t), a.rows, None), "lab_feed_1000_per_s": lab_feed(Path(t), a.rows, 1000)}  # fmt: skip
    lib.write_result(HERE / "results/reader.json", result)
    ok = all(r["same_order_and_content"] for k in ("reader_only", "reader_and_decoder") for r in result[k])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
