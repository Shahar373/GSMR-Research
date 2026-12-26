"""LAB LIVE: fixtures that a laboratory program writes while the application reads.

The feed is one text file in the data folder, so it needs no network. Each line is a JSON object.

Header:     {"format": "gsmr-analyzer-lab-feed", "version": 1, "origin": "LAB_GENERATED", "session": "...", "producer": "...",
             "authorisation": "...", "container": "DEMO-TLV", "start_utc_us": 0}
Event:      {"no": 1, "utc_us": 0, "frame": "hex"}
Heartbeat:  {"heartbeat": 0}     at least once per second
End:        {"end": true}

Only containers with a registered parser are accepted, at present the fictional DEMO-TLV. The statements in the header come
from the person who runs the laboratory; the application cannot verify them.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from ..core.catalogue import CODES, MESSAGES
from ..core.events import Event
from ..core.parsers import PARSERS
from .base import Batch, Mode, Origin, SourceEnded, SourceInfo, SourceLost, SourceUnavailable

FORMAT, VERSION = "gsmr-analyzer-lab-feed", 1
FEED_NAME = "current.jsonl"
LAB_SCENARIO = "LAB_FEED"
SILENCE_S = 3.0
MAX_LINE = 16_384
MAX_AHEAD_US = 86_400 * 10**6  # a time stamp further in the future is an error of the producer
MAX_GAP = 1_000_000
MAX_READ = 1 << 18  # bytes per read; more stays in the file until the next one
TEXT_FIELDS = ("session", "producer", "authorisation")


class LabFeedSource:
    def __init__(self, path: Path | str, silence_s: float = SILENCE_S):
        self.path = Path(path)
        self.info = SourceInfo("lab-feed", Mode.LAB_LIVE, Origin.LAB_GENERATED, str(self.path))
        self.header: dict = {}
        self.sessions: list[dict] = []  # headers of all sessions so far, stored with a recording
        self.delay_ms: float | None = None
        self._silence = silence_s
        self._file = None
        self._position = 0  # end of the last complete line that was handled
        self._joined = False  # false until the first look at the file
        self._expected = None  # next number of the producer
        self._gaps: set[int] = set()  # numbers that were counted as missing
        self._accepted: dict[int, None] = {}  # the latest accepted numbers, in order
        self._start_us = 0
        self._no = 0
        self._last_t = 0
        self._heard = 0.0
        self._ending = False
        self._first = b""  # the header line, to notice that the file was written anew

    # ---- connection
    def open(self) -> None:
        try:
            self._file = self.path.open("rb")
        except FileNotFoundError:
            self._joined = True  # a feed that appears from now on is read from its first line
            raise SourceLost("LAB_MISSING", str(self.path)) from None
        first = self._file.readline(MAX_LINE)
        self._joined |= not first.endswith(b"\n")  # the producer is only starting
        header = self._parse_header(first)
        new, joining = first != self._first, not self._first
        self._first, self._ending = first, False
        size = os.fstat(self._file.fileno()).st_size
        if new:  # the whole line counts, because a producer may use the name of its session again
            if joining:
                self._start_us = header["start_utc_us"]
            self.header, self._expected = header, None
            self._gaps.clear()
            self._accepted.clear()
            self.sessions.append({k: header[k][:500] for k in TEXT_FIELDS})
            # Old lines of a feed that ran before are not live, so join at the present end.
            self._position = len(first) if self._joined else self._last_line_end(size)
            old = time.time() - self.path.stat().st_mtime > self._silence
            self._joined = True
            if old and self._position >= size:
                raise SourceLost("LAB_SILENT")
        elif size <= self._position:
            raise SourceLost("LAB_SILENT" if size == self._position else "LAB_CHANGED")
        self._heard = time.monotonic()

    def _last_line_end(self, size: int) -> int:
        start = max(0, size - MAX_LINE)
        self._file.seek(start)
        return start + self._file.read(size - start).rfind(b"\n") + 1

    @staticmethod
    def _parse_header(line: bytes) -> dict:
        try:
            header = json.loads(line) if line.endswith(b"\n") else None
        except ValueError:
            header = None
        if not isinstance(header, dict) or header.get("format") != FORMAT:
            raise SourceLost("LAB_HEADER")  # perhaps the producer is just writing it
        if header.get("version") != VERSION or header.get("origin") != Origin.LAB_GENERATED:
            raise SourceUnavailable("LAB_DECLARATION")
        if not all(isinstance(header.get(k), str) and header[k].strip() for k in TEXT_FIELDS) or type(header.get("start_utc_us")) is not int \
                or not 0 <= header["start_utc_us"] < 1 << 62:
            raise SourceUnavailable("LAB_DECLARATION")
        if header.get("container") not in PARSERS:
            raise SourceUnavailable("LAB_CONTAINER", str(header.get("container"))[:60])
        return header

    def close(self) -> None:
        if self._file is not None:
            self._file.close()
            self._file = None

    # ---- data
    def read(self, elapsed_ms: float) -> Batch:
        batch = Batch()
        if self._file.seek(0) or self._file.read(len(self._first)) != self._first:
            raise SourceLost("LAB_CHANGED")
        self._file.seek(self._position)
        data = self._file.read(MAX_READ)
        end = data.rfind(b"\n") + 1
        if not end and len(data) >= MAX_LINE:  # a line without an end
            batch.rejected += 1
            end = len(data)
        self._position += end  # an unfinished line is read again
        now_us = time.time_ns() // 1000
        ended = False
        for line in data[:end].splitlines():
            ended = self._line(line, now_us, batch) or ended
        if end:
            self._heard = time.monotonic()
        batch.t_ms = max(self._last_t, (now_us - self._start_us) / 1000)
        if not end or ended:
            self._look_for_trouble(ended, batch)
        return batch

    def _look_for_trouble(self, ended: bool, batch: Batch) -> None:
        if ended:
            self._ending = True
            return
        if self._ending:
            raise SourceEnded("LAB_END")
        try:
            size, same = self.path.stat().st_size, os.path.samestat(self.path.stat(), os.fstat(self._file.fileno()))
        except OSError:
            raise SourceLost("LAB_MISSING", str(self.path)) from None
        if not same or size < self._position:
            raise SourceLost("LAB_CHANGED")
        if time.monotonic() - self._heard > self._silence:
            raise SourceLost("LAB_SILENT")

    def _line(self, line: bytes, now_us: int, batch: Batch) -> bool:
        """Handle one line. True if the producer says that it ends."""
        try:
            item = json.loads(line) if len(line) <= MAX_LINE else None
            if isinstance(item, dict) and type(item.get("heartbeat")) is int:
                self.delay_ms = (now_us - item["heartbeat"]) / 1000
            elif isinstance(item, dict) and item.get("end") is True:
                return True
            else:
                batch.events.append(self._event(item, batch, now_us))
                self.delay_ms = (now_us - item["utc_us"]) / 1000
        except (ValueError, TypeError, KeyError, RecursionError, OverflowError):
            batch.rejected += 1
        return False

    def _event(self, item: dict, batch: Batch, now_us: int) -> Event:
        number, stamp, raw = item["no"], item["utc_us"], bytes.fromhex(item["frame"])
        if type(number) is not int or type(stamp) is not int or number < 0 or not 0 <= stamp <= now_us + MAX_AHEAD_US:
            raise ValueError("number or time")
        # A frame that is refused below did arrive, so it is not missing.
        if self._expected is None or number >= self._expected:
            gap = 0 if self._expected is None else number - self._expected
            if gap > MAX_GAP:
                raise ValueError("number")
            batch.missing += gap
            if gap:
                self._gaps = {n for n in self._gaps if n >= number - 10_000}
                self._gaps.update(range(number - min(gap, 10_000), number))
            self._expected = number + 1
        elif number in self._gaps:  # late, not lost
            self._gaps.remove(number)
            batch.missing -= 1
        elif number in self._accepted:
            raise ValueError("repeated number")
        container = self.header["container"]
        decoded = PARSERS[container].parse(raw)
        values = {f.key: f.value for f in decoded.walk()}
        if values.get("magic") != "DEMO" or "code" not in values:
            raise ValueError("not a demo frame")
        code = int(values["code"].split()[0], 16)
        m = MESSAGES[CODES[code].removeprefix("DEMO_")]
        body = {f.key: f for f in decoded.fields[1].children if f.valid}
        numbers = {"level": float, "channel": int, "attempt": int, "block": int, "priority": int, "position": int, "speed": int}
        args = {k: numbers.get(k, str)(f.value) for k, f in body.items() if k not in ("unknown", "unparsed")}
        status = decoded.severity
        if status == "OK" and (m.key in ("LINK_RETRY", "LINK_LOST") or args.get("result") in ("REJECTED", "BUSY")):
            status = "WARNING"
        self._accepted[number] = None
        if len(self._accepted) > 10_000:
            del self._accepted[next(iter(self._accepted))]
        self._no += 1
        self._last_t = max(self._last_t, (stamp - self._start_us) // 1000, 0)  # the order of arrival counts
        endpoint = args.get("endpoint") or args.get("group") or args.get("cell", "")
        return Event(self._no, self._last_t, m.direction, m.layer, m.category, m.key, endpoint, status, args.get("channel", 0),
                     args.get("level", 0.0), 0, raw, args, self.info.origin, self.info.key, stamp, container)  # fmt: skip


class LabFeedWriter:
    """The other end, for laboratory programs and tests. Uses only the standard library."""

    def __init__(self, path: Path | str, producer: str, authorisation: str, session: str, container: str = "DEMO-TLV"):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._file = path.open("w", encoding="utf-8", newline="\n")
        self._no = 0
        self._line({"format": FORMAT, "version": VERSION, "origin": "LAB_GENERATED", "session": session, "producer": producer,
                    "authorisation": authorisation, "container": container, "start_utc_us": time.time_ns() // 1000})  # fmt: skip

    def _line(self, item: dict) -> None:
        self._file.write(json.dumps(item) + "\n")
        self._file.flush()

    def send(self, frame: bytes) -> None:
        self._no += 1
        self._line({"no": self._no, "utc_us": time.time_ns() // 1000, "frame": frame.hex()})

    def skip(self, count: int = 1) -> None:
        """Pretend that events were lost before the feed."""
        self._no += count

    def heartbeat(self) -> None:
        self._line({"heartbeat": time.time_ns() // 1000})

    def end(self) -> None:
        self._line({"end": True})
        self.close()

    def close(self) -> None:
        self._file.close()
