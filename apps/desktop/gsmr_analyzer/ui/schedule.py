"""Local, append-only schedule for selecting packaged test cases."""
import csv
import os
import hashlib
from pathlib import Path


def content_id(r):
    version = r.system_version if r.container == "RADIO" else "-"
    text = "\n".join(("fx1", "ETCS", r.container, version, str(r.bit_length), r.raw.hex().upper(), ""))
    return "fx1-" + hashlib.sha256(text.encode("ascii")).hexdigest()[:32]


class Schedule:
    def __init__(self, path, records):
        self.path = Path(path)
        if not self.path.is_file():
            raise ValueError("Choose a regular CSV file")
        self.records = records
        self.lookup = None
        self.prefix = bytearray()
        self.modified = None
        self.offset = self.sequence = 0
        self.header = None
        self.last = False
        self.expected = None
        self.identity = None
        self.before = b""  # the line before ``offset``, to notice a file that was written anew in place
        self.partial = False  # bytes without a line end are waiting
        self.absent = 0  # polls in a row in which the file could not be read

    def poll(self):
        if self.last:
            raise StopIteration
        try:
            line = self._next_line()
            self.absent = 0
        except OSError:  # another program holds or replaces the file at this moment
            self.absent += 1
            if self.absent > 50:
                raise
            return None
        if len(line) > 4096:
            raise ValueError("Schedule row too long")
        self.partial = bool(line) and not line.endswith(b"\n")
        if self.partial or not line:
            return None
        try:
            record = self.parse(line)
            if self.last and self.offset < self.path.stat().st_size:
                raise ValueError("Unexpected rows after last=1")
            return record
        except (ValueError, csv.Error) as exc:
            raise ValueError(f"Row {self.sequence}: {exc}") from exc

    def _next_line(self):
        with self.path.open("rb") as stream:
            stat = os.fstat(stream.fileno())
            identity = (stat.st_dev, stat.st_ino)
            if self.identity not in (None, identity) or stat.st_size < self.offset:
                raise ValueError("Schedule replaced or truncated")
            self.identity = identity
            if self.modified != stat.st_mtime_ns and stream.read(self.offset) != self.prefix:
                raise ValueError("Schedule replaced or truncated")
            self.modified = stat.st_mtime_ns
            stream.seek(self.offset - len(self.before))
            if stream.read(len(self.before)) != self.before:
                raise ValueError("Schedule replaced or truncated")
            return stream.readline(4097)

    def parse(self, line):
        if len(line) > 4096:
            raise ValueError("Schedule row too long")
        self.offset += len(line)
        self.prefix.extend(line)
        self.before = line
        if line.strip() == b"END":
            raise StopIteration
        fields = next(csv.reader([line.decode("utf-8-sig")], strict=True), [])
        if self.header is None:
            if len(set(fields)) != len(fields) or not {"index", "sample", "fixture"} <= set(fields):
                raise ValueError("Expected index,sample,fixture")
            self.header = fields
            return None
        if len(fields) != len(self.header):
            raise ValueError(f"{len(fields)} columns instead of {len(self.header)}")
        row = dict(zip(self.header, fields))
        if row["index"] != str(self.sequence) or self.sequence >= 10000:
            raise ValueError("Unexpected index or 10000 row limit")
        if not (row["sample"].isascii() and row["sample"].isdigit()):
            raise ValueError("The sample is not a number")
        n = int(row["sample"])
        if row.get("content_id"):
            if self.lookup is None:
                self.lookup = {(r.fixture_id, content_id(r)): r.no for r in self.records}
            key = (row["fixture"], row["content_id"])
            if key not in self.lookup:
                raise ValueError("Fixture content changed")
            if not 0 <= n < len(self.records) or (self.records[n].fixture_id, content_id(self.records[n])) != key:
                n = self.lookup[key]
        if not 0 <= n < len(self.records) or self.records[n].fixture_id != row["fixture"]:
            raise ValueError("Fixture mismatch")
        self.timestamp = row.get("host_utc")
        self.fingerprint = row.get("field_digest")
        self.expected = row.get("verdict") or None
        self.sequence += 1
        self.last = row.get("last") == "1"
        return self.records[n]


class RecordedRun:
    """Validate an entire desktop export before replacing the active run."""

    def __init__(self, path, records):
        from datetime import datetime

        reader = Schedule(path, records)
        self.path = reader.path
        self.events = []
        self.position = 0
        self.last = False
        self.expected = None
        previous = None
        if self.path.stat().st_size > 16 * 1024 * 1024:
            raise ValueError("Export exceeds 16 MiB")
        with self.path.open("rb") as f:
            while not reader.last:
                line = f.readline(4097)
                if not line.endswith(b"\n") or line.strip() == b"END":
                    raise ValueError("Expected complete desktop export with last=1")
                record = reader.parse(line)
                if record is None:
                    continue
                stamp = datetime.fromisoformat(reader.timestamp or "")
                if stamp.tzinfo is None:
                    raise ValueError("Missing UTC offset")
                delta = (stamp - previous).total_seconds() if previous else 0
                if not 0 <= delta <= 86400:
                    raise ValueError("Invalid timestamp order or interval over 24 h")
                self.events.append((record, reader.expected, round(delta * 1000), reader.fingerprint))
                previous = stamp
            if f.read(1):
                raise ValueError("Extra data after last=1")

    def delay(self):
        return max(1, self.events[self.position][2])

    def poll(self):
        record, self.expected, _, self.fingerprint = self.events[self.position]
        self.position += 1
        self.last = self.position == len(self.events)
        return record
