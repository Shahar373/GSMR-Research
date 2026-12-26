"""Local, append-only schedule for selecting packaged test cases."""
import csv
from pathlib import Path


class Schedule:
    def __init__(self, path, records):
        self.path = Path(path)
        if not self.path.is_file():
            raise ValueError("Choose a regular CSV file")
        self.records = records
        self.offset = self.sequence = 0
        self.header = None
        self.last = False
        self.expected = None
        self.identity = None

    def poll(self):
        if self.last:
            raise StopIteration
        with self.path.open("rb") as stream:
            stat = self.path.stat()
            identity = (stat.st_dev, stat.st_ino)
            if self.identity not in (None, identity) or stat.st_size < self.offset:
                raise ValueError("Schedule replaced or truncated")
            self.identity = identity
            stream.seek(self.offset)
            line = stream.readline(4097)
        return self.parse(line)

    def parse(self, line):
        if len(line) > 4096:
            raise ValueError("Schedule row too long")
        if not line.endswith(b"\n"):
            return None
        self.offset += len(line)
        if line.strip() == b"END":
            raise StopIteration
        fields = next(csv.reader([line.decode("utf-8-sig")], strict=True), [])
        if self.header is None:
            if len(set(fields)) != len(fields) or not {"index", "sample", "fixture"} <= set(fields):
                raise ValueError("Expected index,sample,fixture")
            self.header = fields
            return None
        row = dict(zip(self.header, fields, strict=True))
        if row["index"] != str(self.sequence) or self.sequence >= 10000:
            raise ValueError("Unexpected index or 10000 row limit")
        n = int(row["sample"])
        if not 0 <= n < len(self.records) or self.records[n].fixture_id != row["fixture"]:
            raise ValueError("Fixture mismatch")
        self.timestamp = row.get("host_utc")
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
                self.events.append((record, reader.expected, round(delta * 1000)))
                previous = stamp
            if f.read(1):
                raise ValueError("Extra data after last=1")

    def delay(self):
        return max(1, self.events[self.position][2])

    def poll(self):
        record, self.expected, _ = self.events[self.position]
        self.position += 1
        self.last = self.position == len(self.events)
        return record
