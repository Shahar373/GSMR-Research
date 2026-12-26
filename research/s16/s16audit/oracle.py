"""Expected result of an ETCS telegram or message, derived from the independent reference.

``expect`` returns the fields, the rules that the data breaks and the verdicts that the documents admit. It is a second
implementation of the layouts, written from the published tables. It does not import the decoder under test.

The documents do not settle everything. Two results express that:

* ``verdicts`` is a set. It has one member if a cited rule decides, and several if the documents leave the reaction open.
* ``certain_to`` is the bit position up to which the documents determine the fields. After a structural fault, any
  further interpretation is a convention of the implementation and not an expectation.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import semantics
from .reference import BALISE_HEADER, LOOP_HEADER, MESSAGE_HEADER, REPEATABLE, VERSIONS, Reference, Variable, load

ACCEPTED, REJECTED, UNSUPPORTED = "ACCEPTED", "REJECTED", "UNSUPPORTED"
# Rule: (admissible verdicts if it is broken, clause, text). "V360"/"V400" give the edition of a clause that differs.
RULES = {
    "SPARE_VALUE": ({REJECTED}, "3.16.1.1.1", "a spare value makes the message inconsistent"),
    "LENGTH_PACKET": ({REJECTED}, "7.5.1.49, 3.16.1.1", "L_PACKET differs from the length of the packet content"),
    "LENGTH_MESSAGE": ({REJECTED}, "8.4.4.2.1", "L_MESSAGE differs from the length of the message"),
    "INCOMPLETE": ({REJECTED}, "3.16.1.1", "the data ends inside an element"),
    "PACKET_UNKNOWN": ({REJECTED}, "7.3.3.4", "packet identifier without a definition counts as an invalid value"),
    "PACKET_MISSING": ({REJECTED}, "8.4.1.1, 3.16.1.1", "a predefined packet of the message is absent"),
    "PACKET_REPEATED": ({REJECTED}, "8.4.1.4, 8.4.1.5", "at most one instance of a packet type for a direction"),
    "END_MISSING": ({REJECTED}, "8.4.2.1, 8.4.3.1", "no packet 255"),
    "DIRECTION": ({REJECTED}, "8.4.2.1, 8.4.3.1", "a down link telegram has no defined content"),
    "MEDIA": ({REJECTED}, "8.4.2.1, 8.4.3.1", "Q_MEDIA contradicts the container"),
    "MESSAGE_UNKNOWN": ({REJECTED, UNSUPPORTED}, "8.4.4.1.1", "message identifier without a definition"),
    "VERSION_NOT_VALID": ({REJECTED, UNSUPPORTED}, "7.5.1.79", "M_VERSION has a value that is printed as not valid"),
    "VERSION_IGNORED": ({UNSUPPORTED}, "3.17.3.5", "information of this system version is to be ignored"),
    # Rules for the trackside. V400 3.16.1.1.1 leaves it open whether a receiver checks them.
    "DIGIT_NOT_USED": ({ACCEPTED, REJECTED}, "7.5.1.91.1, 7.5.1.95", "BCD digit A to E is printed as not used, not as spare"),
    "VALUE_UNDEFINED": ({ACCEPTED, REJECTED}, "7.5", "no meaning is printed for the value"),
    "PACKET_MEDIA": ({ACCEPTED, REJECTED}, "7.3.3.10", "the packet is not defined for this transmission medium"),
    "PACKET_NOT_LISTED": ({ACCEPTED, REJECTED}, "8.4.4.4", "the packet is not listed for the message"),
    "SENDER_CONFLICT": ({ACCEPTED, REJECTED}, "8.4.4.4.1", "no single sender, RBC or RIU, may send this combination"),
    "PACKET_VERSION": ({ACCEPTED, REJECTED}, "6.5.1.7", "the packet requires a higher Y of the system version"),
    "PACKET_POSITION": ({ACCEPTED, REJECTED}, "8.4.2.3", "the VBC marker is not the first packet"),
    "ORDER": ({ACCEPTED, REJECTED}, "8.4.1.2", "elements are not in the order of the message format"),
    "IDENTITY_REPEATED": ({ACCEPTED, REJECTED}, "8.4.1.4.2, .3, .5, .9", "repeated packets must have different identities"),
    "COMBINATION": ({ACCEPTED, REJECTED}, "6.5.1.7.5, 6.5.2.4.4, 6.5.2.4.5", "the packet needs or excludes another packet"),
    "EDITION_CONFLICT": ({ACCEPTED, REJECTED}, "6.5.1.5.14, .16, 6.5.1.6.6.5, 6.5.1.7.6",
                         "V230 defines the element for X = 1, V360 and V400 withdraw, forbid or require it"),
    "ACK_NOT_ZERO": ({ACCEPTED, REJECTED}, "8.4.4.6.3", "message 39 has M_ACK = 0"),
    "GROUP_POSITION": ({ACCEPTED, REJECTED}, "7.5.1.81, 7.5.1.82", "N_PIG is beyond N_TOTAL"),
    "IDENTITY_MEDIA": ({ACCEPTED, REJECTED}, "7.5.1.90.2, 7.5.1.99", "the identity is reserved for another transmission medium"),
    "GROUP_UNKNOWN": ({ACCEPTED, REJECTED}, "7.5.1.85", "NID_BG 16383 is only for linking information"),
}
NEEDS_1_1 = {"BALISE": {2, 6, 135, 145, 200, 203, 206, 207, 239}, "LOOP": {206, 207, 239}, "RADIO": {203, 206, 207, 239}}  # 6.5.1.7.1 to .4
FROM_RIU = {"1": {45, 254}, "2.0": {44, 45, 143, 180, 254}, "2.3": {44, 45, 143, 180, 245, 254}}  # message 24, 6.5.1.6.5, 8.4.4.4.1, 6.5.2.3.17.1


def effective_version(session: str, onboard: str) -> str:
    """Version whose layouts apply to a radio session with X = 2 [SUBSET-026-V400, 6.5.2.3.2 to 6.5.2.3.8].

    A centre of version 2.2 or 2.3 uses the older layouts with a train that supports only an older Y. The version that
    message 32 states is therefore not enough to read a message.
    """
    if session[0] != "2" or onboard[0] != "2":
        return session
    if session >= "2.1" and onboard == "2.0":
        return "2.1"  # 6.5.2.3.3 covers trains of 2.0 and 2.1 and allows packet 2 or 3
    return min(session, onboard)


@dataclass(frozen=True)
class Leaf:
    name: str
    kind: str  # variable, opaque, padding, filler, unparsed
    offset: int
    bits: int
    raw: int | None = None
    index: tuple = ()
    packet: int = 0  # ordinal of the packet in the data, 0 for the fixed part
    number: int | None = None  # its NID_PACKET
    meaning: semantics.Meaning | None = None


@dataclass(frozen=True)
class Breach:
    rule: str
    offset: int
    bits: int
    detail: str = ""


@dataclass
class Expectation:
    container: str
    version: str  # as stated by the data or agreed for the session
    applied: str = ""  # version whose definitions were used, empty if none
    leaves: list[Leaf] = field(default_factory=list)
    breaches: list[Breach] = field(default_factory=list)
    certain_to: int = 0
    message: int | None = None
    packets: list[tuple[str, int]] = field(default_factory=list)

    @property
    def verdicts(self) -> frozenset:
        """Verdicts that no broken rule excludes. Decisive rules win over open ones."""
        sets = [RULES[b.rule][0] for b in self.breaches]
        decisive = [s for s in sets if len(s) == 1]
        if {UNSUPPORTED} in decisive:
            return frozenset({UNSUPPORTED})
        if any(UNSUPPORTED in s for s in sets):
            return frozenset({REJECTED, UNSUPPORTED})
        if decisive:
            return frozenset({REJECTED})
        return frozenset({ACCEPTED, REJECTED}) if sets else frozenset({ACCEPTED})

    @property
    def verdict(self) -> str:
        return next(iter(self.verdicts)) if len(self.verdicts) == 1 else "UNDETERMINED"

    def rules(self) -> list[str]:
        return sorted({b.rule for b in self.breaches})


class _End(Exception):
    pass


class _Short(Exception):
    pass


class _Reader:
    def __init__(self, data: bytes, bits: int):
        if not 0 <= bits <= len(data) * 8:
            raise ValueError("bit_length does not fit the data")
        self.text = "".join(f"{o:08b}" for o in data)[:bits]
        self.at, self.stop, self.total = 0, bits, bits

    def take(self, n: int) -> int:
        if self.at + n > self.stop:
            raise _Short
        self.at += n
        return int(self.text[self.at - n : self.at], 2)

    def look(self, n: int) -> int | None:
        return int(self.text[self.at : self.at + n], 2) if self.at + n <= self.stop else None


class _Walk:
    def __init__(self, data: bytes, bits: int, container: str, ref: Reference):
        self.r, self.ref = _Reader(data, bits), ref
        self.out = Expectation(container, "")
        self.version = ""
        self.newer = False
        self.packet_no, self.packet_id = 0, None
        self.limit: int | None = None
        self.seen: list[dict] = []

    # ---- output
    def breach(self, rule, offset, bits, detail=""):
        self.out.breaches.append(Breach(rule, offset, bits, detail))

    def uncertain(self, position: int) -> None:
        self.limit = position if self.limit is None else min(self.limit, position)

    def region(self, kind: str) -> None:
        n = self.r.stop - self.r.at
        if n > 0:
            self.out.leaves.append(Leaf(f"({kind})", kind, self.r.at, n, packet=self.packet_no, number=self.packet_id))
            self.r.at = self.r.stop

    def read(self, name: str, env: dict, index: tuple) -> int:
        v: Variable = self.ref.variable(name, self.version or VERSIONS[-1])
        at, raw = self.r.at, self.r.take(v.bits)
        m = semantics.interpret(v, raw, env.get("Q_SCALE"))
        env[name] = raw
        self.out.leaves.append(Leaf(name, "variable", at, v.bits, raw, index, self.packet_no, self.packet_id, m))
        if name != "M_VERSION" or self.version:  # the version of the telegram itself is judged by ``settle``
            if m.invalid:
                self.breach("SPARE_VALUE", at, v.bits, f"{name} = {raw}")
            elif m.state == semantics.NOT_USED:
                self.breach("DIGIT_NOT_USED", at, v.bits, f"{name} = {raw:X}")
            elif m.state == semantics.UNDEFINED:
                self.breach("VALUE_UNDEFINED", at, v.bits, f"{name} = {raw}")
        if name == "NID_BG" and raw == 16383 and self.packet_id != 5:
            self.breach("GROUP_UNKNOWN", at, v.bits)
        if name in ("NID_TSR", "NID_LX") and raw != 255 or name == "NID_LX":
            radio = self.out.container == "RADIO" and self.out.message != 37  # message 37 is radio infill
            if (raw >= 127) != radio:
                self.breach("IDENTITY_MEDIA", at, v.bits, f"{name} = {raw}")
        return raw

    def holds(self, when: tuple, env: dict) -> bool:
        return all((env[name] in values) == wanted for name, wanted, values in when)

    def body(self, items: tuple, env: dict, index: tuple) -> None:
        for i in items:
            if i.when and not self.holds(i.when, env):
                continue
            if i.kind == "group":
                self.body(i.body, env, index)
            elif i.kind == "loop":
                for k in range(1, self.read(i.name, env, index) + 1):
                    self.body(i.body, env, (*index, k))
            elif i.name == "OTHER":
                self.region("opaque")
            else:
                self.read(i.name, env, index)
                if i.name == "Q_SUITABILITY" and self.version[0] == "1" and self.packet_id == 70 and env[i.name] == 0:
                    self.breach("EDITION_CONFLICT", self.r.at - 2, 2, "packet 70 with a loading gauge")

    # ---- packets
    def packet(self, direction: str) -> int:
        r, start = self.r, self.r.at
        outer = r.stop
        self.packet_no += 1
        self.packet_id = number = r.look(8)
        d = self.ref.older.packet(direction, number, self.version)
        if d and number != 70:
            self.breach("EDITION_CONFLICT", start, 8, f"packet {number}")
        d = d or self.ref.packet(direction, number, self.version)
        env: dict[str, int] = {}
        header = d.header if d else ("NID_PACKET", "Q_DIR", "L_PACKET") if direction == "T" else ("NID_PACKET", "L_PACKET")
        self.out.packets.append((direction, number))
        self.seen.append({"d": d, "number": number, "at": start, "env": env, "first": len(self.out.leaves)})
        try:
            if d is None and number == 0 and direction == "T":
                self.read("NID_PACKET", env, ())
                self.breach("PACKET_UNKNOWN", start, 8, "packet 0 has no length and no definition for X = 1")
                self.uncertain(r.at)
                raise _End
            for name in header:
                self.read(name, env, ())
            if "L_PACKET" not in env:
                self.body(d.body, env, ())
                return number
        except _Short:
            self.breach("INCOMPLETE", r.at, r.stop - r.at, f"packet {number}")
            self.uncertain(r.at)
            raise _End from None
        end = start + env["L_PACKET"]
        if end < r.at:
            self.breach("LENGTH_PACKET", r.at - 13, 13, f"packet {number}: L_PACKET {env['L_PACKET']} is shorter than the header")
            self.uncertain(r.at)
            raise _End
        cut = end > outer
        if cut:
            self.breach("INCOMPLETE", outer, 0, f"packet {number} has {env['L_PACKET']} bits, {outer - start} are present")
        r.stop = min(end, outer)
        try:
            if d is None:
                if not self.newer:
                    self.breach("PACKET_UNKNOWN", start, 8, f"packet {number}")
                self.region("opaque")
            else:
                self.body(d.body, env, ())
                if r.at < r.stop:
                    self.breach("LENGTH_PACKET", r.at, r.stop - r.at, f"packet {number}: content ends {r.stop - r.at} bits before L_PACKET")
                    self.uncertain(r.at)
        except _Short:
            if not cut:
                self.breach("LENGTH_PACKET", r.at, r.stop - r.at, f"packet {number}: content is longer than L_PACKET {env['L_PACKET']}")
            self.uncertain(r.at)
        self.region("unparsed")
        r.stop = outer
        if cut:
            self.uncertain(r.at)
            raise _End
        return number

    # ---- rules about several packets
    def packet_rules(self, direction: str) -> None:
        container, x = self.out.container, self.version[0]
        used: dict[tuple, int] = {}
        numbers = [s["number"] for s in self.seen if s["d"]]
        identities: dict[tuple, int] = {}
        for s in self.seen:
            d, n, env, at = s["d"], s["number"], s["env"], s["at"]
            if d is None:
                continue
            if container != "RADIO" and container not in d.media:
                self.breach("PACKET_MEDIA", at, 8, f"packet {n}")
            if x == "1" and self.version == "1.0" and direction == "T" and n in NEEDS_1_1[container]:
                self.breach("PACKET_VERSION", at, 8, f"packet {n} needs 1.1")
            if n not in REPEATABLE[direction].get(x, set()) if direction == "T" else n not in REPEATABLE["R"]:
                q = env.get("Q_DIR")
                directions = {None: (None,), 0: (0,), 1: (1,), 2: (0, 1), 3: (3,)}[q]
                if any((n, k) in used for k in directions):
                    self.breach("PACKET_REPEATED", at, 8, f"packet {n}")
                used.update({(n, k): at for k in directions})
            keys = {65: ("NID_TSR",), 66: ("NID_TSR",), 88: ("NID_LX",), 6: ("NID_VBCMK", "NID_C")}.get(n) if direction == "T" else None
            if keys and all(k in env for k in keys) and not (n == 65 and env["NID_TSR"] == 255):
                key = (n, *(env[k] for k in keys))
                if key in identities:
                    self.breach("IDENTITY_REPEATED", at, 8, f"packet {n}: {', '.join(f'{k} = {env[k]}' for k in keys)}")
                identities[key] = at
        if direction == "T":
            at = {s["number"]: s for s in reversed(self.seen)}
            if 203 in numbers and 3 not in numbers and container == "RADIO":
                self.breach("COMBINATION", at[203]["at"], 8, "packet 203 without packet 3")
            if 245 in numbers and container == "RADIO":
                q = at[245]["env"].get("Q_NETWORKTYPE")
                if q in (1, 2) and 45 not in numbers or q == 0 and 45 in numbers:
                    self.breach("COMBINATION", at[245]["at"], 8, f"packet 245 with Q_NETWORKTYPE {q}")
            # for a balise the rule concerns the whole group, which one telegram does not show

    # ---- containers
    def settle(self, raw: int, at: int, bits: int) -> bool:
        self.out.version = text = f"{raw >> 4}.{raw & 15}"
        if text in VERSIONS:
            self.version = self.out.applied = text
            return True
        if raw >> 4 == 3:
            self.version, self.newer = "3.0", True
            self.out.applied = "3.0"
            return True
        if raw >> 4 in (1, 2):
            self.breach("VERSION_NOT_VALID", at, bits, text)
        else:
            self.breach("VERSION_IGNORED", at, bits, text)
        return False

    def telegram(self) -> None:
        r, balise = self.r, self.out.container == "BALISE"
        env: dict[str, int] = {}
        try:
            for name in BALISE_HEADER if balise else LOOP_HEADER:
                self.read(name, env, ())
                if name == "M_VERSION" and not self.settle(env[name], r.at - 7, 7):
                    self.uncertain(r.at)
                    self.region("opaque")
                    return
        except _Short:
            self.breach("INCOMPLETE", r.at, r.stop - r.at, "header")
            self.uncertain(r.at)
            raise _End from None
        if env["Q_UPDOWN"] == 0:
            self.breach("DIRECTION", 0, 1)
            self.uncertain(r.at)
        if env["Q_MEDIA"] != (not balise):
            self.breach("MEDIA", 8, 1)
        if balise and env["N_PIG"] > env["N_TOTAL"]:
            self.breach("GROUP_POSITION", 9, 6)
        ended = False
        try:
            while r.stop - r.at >= 8:
                at = r.at
                number = self.packet("T")
                if number == (200 if self.version[0] == "1" else 0) and self.packet_no > 1 and balise:
                    self.breach("PACKET_POSITION", at, 8, f"packet {number}")
                if number == 255:
                    ended = True
                    self.packet_id = None
                    self.region("filler")
                    break
            if not ended:
                self.breach("END_MISSING", r.at, r.stop - r.at)
                self.uncertain(r.at)
                self.packet_id = None
                self.region("unparsed")
        finally:
            self.packet_rules("T")

    def radio(self, version: str) -> None:
        r = self.r
        x, y = map(int, version.split("."))
        if not self.settle(x << 4 | y, 0, 0):
            self.uncertain(0)
            self.region("opaque")
            return
        env: dict[str, int] = {}
        number = r.look(8)
        self.out.message = number
        d = self.ref.message(number, self.version) if number is not None else None
        if d is None and (d := self.ref.older.message(number, self.version)):
            self.breach("EDITION_CONFLICT", 0, 8, f"message {number}")
        try:
            for name in d.header if d else MESSAGE_HEADER["T"][:2]:
                self.read(name, env, ())
                if name == "L_MESSAGE" and env[name] * 8 != r.total:
                    self.breach("LENGTH_MESSAGE", 8, 10, f"L_MESSAGE {env[name]}, {r.total / 8:g} octets")
                    self.uncertain(min(r.total, env[name] * 8))
                    if env[name] * 8 >= r.at:
                        r.stop = min(r.stop, env[name] * 8)
            if d is None:
                if self.newer:
                    self.out.breaches.append(Breach("MESSAGE_UNKNOWN", 0, 8, f"message {number}, to be ignored [3.17.3.11]"))
                else:
                    self.breach("MESSAGE_UNKNOWN", 0, 8, f"message {number}")
                self.uncertain(r.at)
                self.region("opaque")
                return
            self.body(d.body, env, ())
        except _Short:
            self.breach("INCOMPLETE", r.at, r.stop - r.at, "fixed part")
            self.uncertain(r.at)
            raise _End from None
        if number == 39 and env["M_ACK"]:
            self.breach("ACK_NOT_ZERO", 50, 1)
        try:
            while r.stop - r.at >= 8:
                self.packet(d.direction)
        finally:
            self.message_rules(d)
            self.packet_rules(d.direction)
        self.packet_id = None
        self.region("padding")

    def message_rules(self, d) -> None:
        numbers = [s["number"] for s in self.seen if s["d"]]
        for choice in d.required:
            if not choice & set(numbers) and d.number == 159 and self.version[0] == "1":
                self.breach("EDITION_CONFLICT", 0, 8, "message 159 without packet 3")
            elif not choice & set(numbers):
                self.breach("PACKET_MISSING", 0, 8, f"packet {' or '.join(map(str, sorted(choice)))}")
        allowed = set(d.optional).union(*d.required)
        if self.version[0] == "1" and allowed >= self.ref.lists["common", self.version]:
            allowed |= {76}  # V230 lists it among the common optional packets; EDITION_CONFLICT reports it
        for s in self.seen:
            if s["d"] and not d.media & s["d"].media:
                self.breach("PACKET_MEDIA", s["at"], 8, f"packet {s['number']} in message {d.number}")
            if s["d"] and s["number"] not in allowed:
                self.breach("PACKET_NOT_LISTED", s["at"], 8, f"packet {s['number']} in message {d.number}")
        fixed = [next((k for k, c in enumerate(d.required) if n in c), len(d.required)) for n in numbers]
        if fixed != sorted(fixed):
            self.breach("ORDER", self.seen[0]["at"], 8, f"packets {numbers}")
        if d.number == 24 and set(numbers) <= allowed:
            riu = FROM_RIU["1" if self.version[0] == "1" else "2.3" if self.version == "2.3" else "2.0"]
            rbc = {21, 27} | self.ref.lists["common", self.version]
            if not set(numbers) <= riu and not set(numbers) <= rbc:
                self.breach("SENDER_CONFLICT", self.seen[0]["at"], 8, f"packets {numbers}")


def expect(data: bytes, container: str, bit_length: int, system_version: str | None = None, ref: Reference | None = None) -> Expectation:
    w = _Walk(data, bit_length, container, ref or load())
    try:
        if container == "RADIO":
            w.radio(system_version)
        else:
            w.telegram()
    except _End:
        pass
    w.r.stop, w.packet_id = w.r.total, None
    w.region("unparsed")
    w.out.certain_to = bit_length if w.limit is None else w.limit
    w.out.breaches.sort(key=lambda b: (b.offset, b.rule))
    return w.out
