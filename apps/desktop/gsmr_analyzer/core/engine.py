"""Deterministic discrete-event generator of fictional events.

The same scenario, seed and parameter changes give the same events, however the time is divided into steps.
"""

from __future__ import annotations

import heapq
import itertools
import math
import random
from dataclasses import dataclass

from . import wire
from .catalogue import CODES, MESSAGES
from .events import Event
from .radio import ADAPTERS, RadioAdapter
from .scenarios import CELLS, GROUPS, MAX_TERMINALS, ROLES, LabParams, Scenario

NOTES = ("Practice text", "Synthetic note", "Demo reminder", "Training message")
LOST_SNR_DB = 0.0
RESTORE_SNR_DB = 3.0


@dataclass(slots=True)
class Terminal:
    index: int
    name: str
    role: str
    channel: int
    cell: int = 0
    linked: bool = False
    attempts: int = 0


class Simulation:
    def __init__(self, scenario: Scenario, seed: int | None = None, params: LabParams | None = None,
                 adapter: str = "illustrative"):  # fmt: skip
        self.scenario = scenario
        self.seed = scenario.seed if seed is None else int(seed)
        self.radio: RadioAdapter = ADAPTERS[adapter](scenario, self.seed, params)
        self.now = 0.0
        self.count = 0
        self._rng = random.Random(self.seed)
        self._order = itertools.count()
        self._txn = itertools.count(1)
        self._queue: list = []
        self._out: list[Event] = []
        self._call_open = False
        n = min(scenario.terminals, MAX_TERMINALS)
        self.terminals = [Terminal(i, f"SIM-TRAIN-{i + 1:02d}", f"{ROLES[i % len(ROLES)]}-{i + 1:02d}", 7 + i) for i in range(n)]
        for c in range(len(CELLS)):
            self._at(self._rng.uniform(0, 1500), self._beacon, c)
        for term in self.terminals:
            self._at(self._rng.uniform(100, 1800), self._access, term, 0)
            self._at(self._rng.uniform(1200, 2400), self._report, term)
        self._at(self._rng.uniform(3000, 6000), self._call)
        self._at(self._rng.uniform(0.4, 0.8) * scenario.alert_period_ms, self._alert)
        self._at(self._rng.uniform(2500, 5000), self._session)
        self._at(self._rng.uniform(5000, 9000), self._text)

    # ---- time
    def set_params(self, params: LabParams) -> None:
        self.radio.set_params(self.now, params)

    def advance_to(self, t_ms: float) -> list[Event]:
        """Run until ``t_ms`` and return the events of that interval."""
        self._out = out = []
        queue = self._queue
        while queue and queue[0][0] <= t_ms:
            t, _, action, args = heapq.heappop(queue)
            self.now = t
            action(*args)
        self.now = max(self.now, t_ms)
        return out

    def generate(self, count: int) -> list[Event]:
        """The next ``count`` events, for tests and benchmarks. Later events are discarded, so use a simulation only once."""
        out: list[Event] = []
        while len(out) < count:
            out += self.advance_to(self.now + 1000)
        return out[:count]

    def _at(self, delay_ms: float, action, *args) -> None:
        heapq.heappush(self._queue, (self.now + delay_ms, next(self._order), action, args))

    def _every(self, period_ms: float) -> float:
        return period_ms * self._rng.uniform(0.7, 1.3)

    # ---- output
    def _emit(self, key: str, values: dict, *, channel: int, level: float, txn: int = 0, endpoint: str = "",
              lost: bool = False) -> None:  # fmt: skip
        m = MESSAGES[key]
        self.count += 1
        t = int(self.now)
        raw = wire.encode(m.direction, m.code, self.count, t, {k: values[k] for k in m.elements if k in values})
        status = "LOST" if lost else "OK"
        if self.scenario.fault_rate and self._rng.random() < self.scenario.fault_rate:
            raw = self._damage(raw)
            severity = wire.decode(raw, CODES).severity
            status = severity if severity != "OK" else status
        elif key in ("LINK_RETRY", "LINK_LOST") or values.get("result") in ("REJECTED", "BUSY"):
            status = "WARNING"
        args = {k: v.hex(" ").upper() if isinstance(v, bytes) else v for k, v in values.items()}
        endpoint = endpoint or values.get("endpoint") or values.get("cell") or values.get("group", "")
        self._out.append(Event(self.count, t, m.direction, m.layer, m.category, key, endpoint, status, channel,
                               round(level, 1), txn, raw, args))  # fmt: skip

    def _damage(self, raw: bytes) -> bytes:
        """Alter a frame so that the inspector has something to find."""
        r, data = self._rng, bytearray(raw)
        kind = r.randrange(5)
        if kind == 0:  # a changed bit in the body, found by the checksum
            i = r.randrange(wire.HEADER.size, len(data) - wire.TRAILER)
            data[i] ^= 1 << r.randrange(8)
            return bytes(data)
        if kind == 1:  # cut short
            return bytes(data[: r.randrange(8, len(data) - 1)])
        if kind == 2:  # wrong body length, valid checksum
            data[17] = (data[17] + r.randrange(1, 9)) & 0xFF
            return wire.seal(data[:-4])
        if kind == 3:  # an element this version does not know, valid checksum
            body = data[:-4] + bytes((0x7E, 2, r.randrange(256), r.randrange(256)))
            size = len(body) - wire.HEADER.size
            body[16:18] = size.to_bytes(2, "big")
            return wire.seal(body)
        data[4] = 9  # unexpected version, valid checksum
        return wire.seal(data[:-4])

    def _link(self, term: Terminal):
        return self.radio.link(term.index, self.now)

    def _fails(self, snr: float) -> bool:
        return self._rng.random() < 1 / (1 + math.exp(min(50.0, max(-50.0, (snr - 6) / 2))))

    # ---- radio and link
    def _beacon(self, c: int) -> None:
        level = self.radio.pilot_db(self.now) + 12
        self._emit("CELL_BEACON", {"cell": CELLS[c], "channel": c + 1, "level": level}, channel=c + 1, level=level,
                   lost=level < self.radio.params_at(self.now).noise_db)  # fmt: skip
        self._at(self._every(4000 / min(self.scenario.rate, 6)), self._beacon, c)

    def _report(self, term: Terminal) -> None:
        self._at(self._every(1600 / self.scenario.rate), self._report, term)
        link = self._link(term)
        if not term.linked:
            if term.attempts < 0 and link.snr(link.cell) > RESTORE_SNR_DB:
                term.attempts = 0
                self._emit("LINK_RESTORED", {"endpoint": term.name, "cell": CELLS[link.cell], "level": link.levels[link.cell]},
                           channel=term.channel, level=link.levels[link.cell])  # fmt: skip
                self._at(self._rng.uniform(100, 900), self._access, term, 0)
            return
        level, snr = link.levels[term.cell], link.snr(term.cell)
        if snr < LOST_SNR_DB:
            term.linked, term.attempts = False, -1
            reason = "SIM_OUTAGE" if self.radio.extra_loss(self.now) else "SIM_FADE"
            self._emit("LINK_LOST", {"endpoint": term.name, "reason": reason, "level": level}, channel=term.channel, level=level)
            return
        lost = self._fails(snr)
        self._emit("LEVEL_REPORT", {"endpoint": term.name, "cell": CELLS[term.cell], "level": level,
                                    "position": int(link.position_m), "speed": int(link.speed_kmh)},
                   channel=term.channel, level=level, lost=lost)  # fmt: skip
        if lost:
            self._at(self._rng.uniform(60, 180), self._retry, term, 1, "SIM_FADE")
        elif link.cell != term.cell and link.levels[link.cell] > level + 3:
            txn = next(self._txn)
            self._emit("CELL_CHANGE_ORDER", {"endpoint": term.name, "cell": CELLS[term.cell], "target_cell": CELLS[link.cell],
                                             "channel": term.channel}, channel=term.cell + 1, level=level, txn=txn)  # fmt: skip
            term.cell = link.cell
            self._at(self._rng.uniform(120, 320), self._cell_changed, term, txn)

    def _retry(self, term: Terminal, attempt: int, reason: str) -> None:
        if not term.linked:
            return
        level = self._link(term).levels[term.cell]
        self._emit("LINK_RETRY", {"endpoint": term.name, "attempt": attempt, "reason": reason}, channel=term.channel, level=level)
        if attempt < 3 and self._fails(level - self._link(term).noise_db):
            self._at(self._rng.uniform(80, 240), self._retry, term, attempt + 1, reason)

    def _cell_changed(self, term: Terminal, txn: int) -> None:
        if term.linked:
            level = self._link(term).levels[term.cell]
            self._emit("CELL_CHANGE_DONE", {"endpoint": term.name, "target_cell": CELLS[term.cell], "level": level},
                       channel=term.channel, level=level, txn=txn)  # fmt: skip

    def _access(self, term: Terminal, txn: int, attempt: int = 1) -> None:
        if term.linked:
            return
        txn = txn or next(self._txn)
        link = self._link(term)
        term.cell = link.cell
        level, lost = link.levels[link.cell], self._fails(link.snr(link.cell))
        self._emit("ACCESS_REQUEST", {"endpoint": term.name, "channel": term.channel, "attempt": min(attempt, 9)},
                   channel=term.channel, level=level, txn=txn, lost=lost)  # fmt: skip
        if not lost:
            self._at(self._rng.uniform(40, 120), self._grant, term, txn, attempt)
        elif attempt < 4:
            self._at(self._rng.uniform(300, 900) * attempt, self._access, term, txn, attempt + 1)
        else:
            term.attempts = -1  # wait until the level report finds a usable cell

    def _grant(self, term: Terminal, txn: int, attempt: int) -> None:
        busy = self._rng.random() < 0.06 and attempt < 4
        level = self._link(term).levels[term.cell]
        self._emit("ACCESS_GRANT", {"endpoint": term.name, "channel": term.channel, "result": "BUSY" if busy else "ACCEPTED"},
                   channel=term.cell + 1, level=level, txn=txn)  # fmt: skip
        if busy:
            self._at(self._rng.uniform(400, 900), self._access, term, txn, attempt + 1)
            return
        term.linked, term.attempts = True, 0
        self._at(self._rng.uniform(80, 200), self._step, "ROLE_REGISTER", term, txn, {"role": term.role})
        self._at(self._rng.uniform(220, 420), self._step, "ROLE_CONFIRM", term, txn, {"role": term.role, "result": "ACCEPTED"})

    def _step(self, key: str, term: Terminal, txn: int, values: dict) -> None:
        """One message of a running exchange. Dropped if the terminal lost its link."""
        if not term.linked:
            return
        link = self._link(term)
        level, snr = link.levels[term.cell], link.snr(term.cell)
        channel = term.channel if MESSAGES[key].direction == "UL" else term.cell + 1
        lost = self._fails(snr)
        self._emit(key, {"endpoint": term.name, **values}, channel=channel, level=level, txn=txn, lost=lost)
        if lost:
            self._at(self._rng.uniform(60, 180), self._retry, term, 1, "SIM_TIMEOUT")

    # ---- services
    def _pick(self) -> Terminal | None:
        ready = [t for t in self.terminals if t.linked]
        return self._rng.choice(ready) if ready else None

    def _call(self) -> None:
        self._at(self._every(self.scenario.call_period_ms), self._call)
        first = self._pick()
        if first is None or self._call_open:
            return
        self._call_open = True
        txn, group = next(self._txn), self._rng.choice(GROUPS)
        self._emit("GROUP_CALL_START", {"group": group, "cell": CELLS[first.cell], "priority": 2}, channel=first.cell + 1,
                   level=self._link(first).levels[first.cell], txn=txn, endpoint=group)  # fmt: skip
        delay = 200.0
        for _ in range(self._rng.randrange(1, 4)):
            term = self._pick()
            self._at(delay, self._step, "TALKER_REQUEST", term, txn, {"group": group})
            result = "ACCEPTED" if self._rng.random() < 0.85 else "BUSY"
            self._at(delay + self._rng.uniform(60, 160), self._step, "TALKER_GRANT", term, txn, {"group": group, "result": result})
            delay += self._rng.uniform(500, 1500)
        self._at(delay, self._call_end, first, txn, group)

    def _call_end(self, term: Terminal, txn: int, group: str) -> None:
        self._call_open = False
        self._emit("GROUP_CALL_END", {"group": group, "reason": "SIM_END"}, channel=term.cell + 1,
                   level=self._link(term).levels[term.cell], txn=txn, endpoint=group)  # fmt: skip

    def _alert(self) -> None:
        self._at(self._every(self.scenario.alert_period_ms), self._alert)
        term = self._pick()
        if term is None:
            return
        txn, group = next(self._txn), GROUPS[0]
        self._step("ALERT_RAISE", term, txn, {"group": group, "priority": 1})
        self._at(self._rng.uniform(150, 350), self._alert_spread, term, txn, group)
        for other in self.terminals:
            if other is not term:
                self._at(self._rng.uniform(500, 1500), self._step, "ALERT_CONFIRM", other, txn, {"group": group, "result": "ACCEPTED"})

    def _alert_spread(self, term: Terminal, txn: int, group: str) -> None:
        self._emit("ALERT_SPREAD", {"group": group, "cell": CELLS[term.cell], "priority": 1}, channel=term.cell + 1,
                   level=self._link(term).levels[term.cell], txn=txn, endpoint=group)  # fmt: skip

    def _session(self) -> None:
        self._at(self._every(self.scenario.session_period_ms), self._session)
        term = self._pick()
        if term is None:
            return
        txn, r = next(self._txn), self._rng
        self._step("SESSION_OPEN", term, txn, {"channel": term.channel})
        self._at(r.uniform(80, 200), self._step, "SESSION_ACCEPT", term, txn, {"result": "ACCEPTED"})
        delay = 300.0
        for block in range(1, self.scenario.session_blocks + 1):
            key = "DATA_UP" if r.random() < 0.5 else "DATA_DOWN"
            self._at(delay, self._step, key, term, txn, {"block": block, "payload": r.randbytes(r.randrange(8, 25))})
            delay += r.uniform(120, 420)
        self._at(delay, self._step, "SESSION_CLOSE", term, txn, {"reason": "SIM_END"})

    def _text(self) -> None:
        self._at(self._every(14000 / self.scenario.rate), self._text)
        term = self._pick()
        if term is not None:
            self._step("TEXT_NOTE", term, next(self._txn), {"note": self._rng.choice(NOTES)})
