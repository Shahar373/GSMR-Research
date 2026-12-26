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
        self.expected = row.get("verdict") or None
        self.sequence += 1
        self.last = row.get("last") == "1"
        return self.records[n]
