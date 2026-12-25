"""JSON and CSV export. Every file says that its content is synthetic. There is no import."""

from __future__ import annotations

import csv
import json
import os
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from pathlib import Path

from .. import APP_NAME, __version__
from .events import Event, format_time

NOTICE = "SYNTHETIC DATA from a simulation or from laboratory fixtures. Not GSM-R traffic, not a recording, not a measurement."
FORMAT = "gsmr-analyzer-synthetic-export"
CSV_COLUMNS = ("synthetic", "provenance", "origin", "source", "utc", "timestamp", "time_ms", "event_id", "direction", "layer", "category",
               "message", "endpoint", "status", "channel", "level_db_sim", "transaction", "description", "bookmark", "note", "demo_frame_hex")  # fmt: skip


def _atomic(path: Path, write: Callable, **options) -> None:
    """Write beside the target and rename, so that a failure leaves no half file."""
    part = path.with_name(path.name + ".part")
    try:
        with part.open("w", encoding=options.pop("encoding", "utf-8"), **options) as f:
            write(f)
        os.replace(part, path)
    finally:
        part.unlink(missing_ok=True)


def _cell(text: str) -> str:
    """Free text that a spreadsheet would run as a formula gets a leading apostrophe."""
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def utc_text(utc_us: int) -> str:
    return datetime.fromtimestamp(utc_us / 1e6, UTC).isoformat(timespec="microseconds") if utc_us else ""


def export_csv(path: Path, events: Iterable[Event], describe: Callable[[Event], str], marks: dict | None = None,
               provenance: str = "") -> int:  # fmt: skip
    """``provenance`` says how the events were displayed, such as REPLAYED. Without it, their origin is written."""
    marks, count = marks or {}, 0

    def write(f):
        nonlocal count
        out = csv.writer(f)
        out.writerow(CSV_COLUMNS)
        for e in events:
            bookmark, note = marks.get(e.no, (False, ""))
            out.writerow(("TRUE", provenance or e.origin, e.origin, e.source, utc_text(e.utc_us), format_time(e.t_ms), e.t_ms,
                          e.uid, e.direction, e.layer, e.category, e.name, e.endpoint, e.status, e.channel_name, e.level_db, e.txn, _cell(describe(e)), int(bookmark), _cell(note), e.raw.hex()))  # fmt: skip
            count += 1

    _atomic(Path(path), write, encoding="utf-8-sig", newline="")  # the mark lets spreadsheets recognise Hebrew
    return count


def export_json(path: Path, events: Iterable[Event], describe: Callable[[Event], str], marks: dict | None = None,
                meta: dict | None = None, provenance: str = "") -> int:  # fmt: skip
    marks = marks or {}
    rows = []
    for e in events:
        bookmark, note = marks.get(e.no, (False, ""))
        rows.append({
            "event_id": e.uid, "provenance": provenance or e.origin, "origin": e.origin, "source": e.source,
            "utc": utc_text(e.utc_us), "container": e.container, "time_ms": e.t_ms, "timestamp": format_time(e.t_ms),
            "direction": e.direction, "layer": e.layer, "category": e.category, "message": e.name, "endpoint": e.endpoint, "status": e.status, "channel": e.channel_name,
            "level_db_sim": e.level_db, "transaction": e.txn, "description": describe(e), "values": e.args,
            "bookmark": bookmark, "note": note, "demo_frame_hex": e.raw.hex(),
        })  # fmt: skip
    data = {"format": FORMAT, "format_version": 2, "synthetic": True, "notice": NOTICE, "application": f"{APP_NAME} {__version__}",
            "experiment": meta or {}, "event_count": len(rows), "events": rows}  # fmt: skip
    _atomic(Path(path), lambda f: json.dump(data, f, ensure_ascii=False, indent=1))
    return len(rows)
