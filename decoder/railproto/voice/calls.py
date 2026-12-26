"""Voice call scenarios for the laboratory: services, priorities and a checked time line.

The priorities and pre-emption rules are those of [EIRENE-SRS, 10.2]. The states are a model of this project for teaching
and display. They are not the protocol states of GSM 04.08, 04.68 or 04.69, which were not reviewed for this module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class Service(StrEnum):
    POINT_TO_POINT = "POINT_TO_POINT"
    GROUP = "GROUP"  # VGCS: one talker at a time, talkers can change
    BROADCAST = "BROADCAST"  # VBS: only the originator talks
    MULTI_PARTY = "MULTI_PARTY"


@dataclass(frozen=True, slots=True)
class Priority:
    level: int  # eMLPP code, 0 is the highest
    name: str
    name_he: str
    answered_automatically: bool | None  # None: not applicable; level 3 is mandatory for cab radios only


PRIORITIES = {
    p.level: p
    for p in (
        Priority(0, "Railway emergency", "חירום רכבתי", True),
        Priority(1, "Control-command (safety)", "שליטה ובקרה, בטיחות", None),
        Priority(2, "Public emergency and high priority", "חירום ציבורי ועדיפות גבוהה", True),
        Priority(3, "Railway operation", "תפעול הרכבת", True),
        Priority(4, "Railway information and all other calls", "מידע רכבתי וכל שאר השיחות", False),
    )
}


def may_preempt(new: int, existing: int) -> bool:
    """A call may pre-empt calls of every lower priority, and none of its own level [EIRENE-SRS, 10.2.1, Table 10-1]."""
    if new not in PRIORITIES or existing not in PRIORITIES:
        raise ValueError("priorities are 0 to 4")
    return new < existing


class State(StrEnum):
    IDLE = "IDLE"
    SETUP = "SETUP"
    ALERTING = "ALERTING"
    ACTIVE = "ACTIVE"  # both directions, point-to-point
    LISTENING = "LISTENING"
    TALKING = "TALKING"
    RELEASED = "RELEASED"


MOVES = {
    Service.POINT_TO_POINT: {(State.IDLE, State.SETUP), (State.IDLE, State.ALERTING), (State.IDLE, State.ACTIVE), (State.SETUP, State.ACTIVE),
                             (State.ALERTING, State.ACTIVE), (State.SETUP, State.RELEASED), (State.ALERTING, State.RELEASED), (State.ACTIVE, State.RELEASED)},
    Service.GROUP: {(State.IDLE, State.SETUP), (State.IDLE, State.LISTENING), (State.SETUP, State.TALKING), (State.SETUP, State.RELEASED),
                    (State.TALKING, State.LISTENING), (State.LISTENING, State.TALKING), (State.TALKING, State.RELEASED), (State.LISTENING, State.RELEASED)},
}  # fmt: skip
MOVES[Service.BROADCAST] = MOVES[Service.GROUP] - {(State.TALKING, State.LISTENING), (State.LISTENING, State.TALKING)}
MOVES[Service.MULTI_PARTY] = MOVES[Service.POINT_TO_POINT]


@dataclass(frozen=True, slots=True)
class Call:
    id: str
    service: Service
    number: str
    priority: int


@dataclass(frozen=True, slots=True)
class Change:
    t_ms: int
    party: str
    call: str
    state: State
    note: str = ""


@dataclass(slots=True)
class Scenario:
    title: str
    title_he: str
    calls: tuple[Call, ...]
    changes: tuple[Change, ...]
    end_ms: int
    synthetic: bool = field(default=True, init=False)

    def check(self) -> list[str]:
        """Rules that a scenario must keep. An empty list means that it is consistent with the model."""
        calls = {c.id: c for c in self.calls}
        state: dict[tuple[str, str], State] = {}
        out, previous = [], 0
        for c in self.changes:
            where = f"{c.t_ms} ms, {c.party}, {c.call}"
            if c.call not in calls:
                out.append(f"{where}: unknown call")
                continue
            if c.t_ms < previous or c.t_ms > self.end_ms:
                out.append(f"{where}: out of order")
            previous = max(previous, c.t_ms)
            call, old = calls[c.call], state.get((c.party, c.call), State.IDLE)
            if (old, c.state) not in MOVES[call.service]:
                out.append(f"{where}: {old} to {c.state} is not possible in a {call.service} call")
            if c.state == State.TALKING:
                others = [p for (p, k), s in state.items() if k == c.call and s == State.TALKING and p != c.party]
                if others:
                    out.append(f"{where}: {others[0]} is already talking")
            if c.state in (State.ACTIVE, State.TALKING, State.LISTENING):
                for (p, k), s in state.items():
                    if p == c.party and k != c.call and s in (State.ACTIVE, State.TALKING, State.LISTENING):
                        verb = "must release it first" if may_preempt(call.priority, calls[k].priority) else "cannot pre-empt it"
                        out.append(f"{where}: still in {k}, {verb}")
            state[c.party, c.call] = c.state
        return out

    def segments(self) -> list[tuple[str, str, State, int, int]]:
        """(party, call, state, start, end) for drawing, without idle and released times."""
        out, current = [], {}
        for c in self.changes:
            key = (c.party, c.call)
            if key in current:
                state, start = current.pop(key)
                out.append((*key, state, start, c.t_ms))
            if c.state not in (State.IDLE, State.RELEASED):
                current[key] = (c.state, c.t_ms)
        out += [(*key, state, start, self.end_ms) for key, (state, start) in current.items()]
        return sorted(out, key=lambda s: (s[3], s[0], s[1]))


S = State
SCENARIOS = {
    "emergency": Scenario(
        "Railway emergency call pre-empts an operational call", "שיחת חירום רכבתית קוטעת שיחה תפעולית",
        (Call("A", Service.POINT_TO_POINT, "1200", 3), Call("B", Service.GROUP, "5000001299", 0), Call("C", Service.POINT_TO_POINT, "1612", 4)),
        (Change(0, "Driver 1", "A", S.SETUP, "short code, routed by the location of the train"), Change(600, "Controller", "A", S.ALERTING),
         Change(2500, "Controller", "A", S.ACTIVE), Change(2500, "Driver 1", "A", S.ACTIVE),
         Change(9000, "Driver 2", "B", S.SETUP, "group 299"),
         Change(10200, "Driver 1", "A", S.RELEASED, "pre-empted: priority 0 over 3"), Change(10200, "Controller", "A", S.RELEASED),
         Change(10500, "Driver 2", "B", S.TALKING), Change(10500, "Driver 1", "B", S.LISTENING, "answered automatically"),
         Change(10900, "Controller", "B", S.LISTENING),
         Change(17000, "Driver 2", "B", S.LISTENING, "releases the uplink"), Change(18000, "Controller", "B", S.TALKING),
         Change(24000, "Controller", "B", S.RELEASED, "ends the call"), Change(24000, "Driver 1", "B", S.RELEASED), Change(24000, "Driver 2", "B", S.RELEASED),
         Change(27000, "Driver 1", "C", S.SETUP, "automatic confirmation after a random delay"), Change(27900, "Driver 1", "C", S.RELEASED)), 30000),
    "shunting": Scenario(
        "Shunting group with changing talkers", "קבוצת עיתוק עם דוברים מתחלפים", (Call("A", Service.GROUP, "5000002501", 3),),
        (Change(0, "Leader", "A", S.SETUP), Change(1000, "Leader", "A", S.TALKING), Change(1000, "Driver", "A", S.LISTENING), Change(1300, "Member", "A", S.LISTENING),
         Change(5000, "Leader", "A", S.LISTENING), Change(5600, "Driver", "A", S.TALKING), Change(8000, "Driver", "A", S.LISTENING),
         Change(8500, "Member", "A", S.TALKING), Change(11000, "Member", "A", S.LISTENING), Change(14000, "Leader", "A", S.RELEASED),
         Change(14000, "Driver", "A", S.RELEASED), Change(14000, "Member", "A", S.RELEASED)), 15000),
    "broadcast": Scenario(
        "Broadcast to the public address of several trains", "שידור למערכת הכריזה של כמה רכבות", (Call("A", Service.BROADCAST, "5100003203", 4),),
        (Change(0, "Controller", "A", S.SETUP), Change(1200, "Controller", "A", S.TALKING), Change(1300, "Train 1", "A", S.LISTENING), Change(1500, "Train 2", "A", S.LISTENING),
         Change(9000, "Controller", "A", S.RELEASED), Change(9000, "Train 1", "A", S.RELEASED), Change(9000, "Train 2", "A", S.RELEASED)), 10000),
}  # fmt: skip
