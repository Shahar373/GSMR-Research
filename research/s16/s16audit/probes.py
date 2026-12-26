"""Synthetic telegrams and messages, built from the independent reference and not from the decoder under test.

The packaged fixtures show only the values that somebody wrote down. Probes reach the other packets, versions and
values. They are octets in memory: nothing is transmitted, received or stored as a recording.
"""

from __future__ import annotations

import random
from collections.abc import Iterator
from dataclasses import dataclass

from .reference import BALISE_HEADER, LOOP_HEADER, VERSIONS, Packet, Reference

FIXED = {"Q_UPDOWN": 1, "N_PIG": 0, "N_TOTAL": 1, "M_DUP": 0, "Q_LINK": 1, "Q_DIR": 1, "M_ACK": 0}


@dataclass(frozen=True)
class Probe:
    id: str
    container: str
    version: str
    bits: str  # text of 0 and 1

    @property
    def data(self) -> bytes:
        text = self.bits + "0" * (-len(self.bits) % 8)
        return bytes(int(text[k : k + 8], 2) for k in range(0, len(text), 8))

    @property
    def bit_length(self) -> int:
        return len(self.bits)


class Builder:
    def __init__(self, ref: Reference, version: str, rng: random.Random, force: dict | None = None):
        self.ref, self.version, self.rng = ref, version, rng
        self.force = dict(force or {})  # variable: raw value, used at its first place
        self.used = False
        self.loops = 1

    def bits(self, name: str, raw: int) -> str:
        return f"{raw:0{self.ref.variable(name, self.version).bits}b}"

    def value(self, name: str) -> int:
        if name in self.force:
            self.used = True
            return self.force.pop(name)
        if name in FIXED:
            return FIXED[name]
        v = self.ref.variable(name, self.version)
        if name == "Q_SCALE":
            return self.rng.randrange(3)
        if v.kind == "enum":
            good = [k for low, high, state, _ in v.values if state == "defined" for k in {low, high}]
            return self.rng.choice(good) if good else 0
        if v.kind == "bitset":
            return 1 << self.rng.choice(v.defined_bits)[0] if v.defined_bits else 1
        if v.kind == "digits":
            return int("".join(self.rng.choice("0123456789") for _ in range(v.bits // 4 - 1)) + "F", 16)
        if v.kind == "number" and v.top:
            return self.rng.randrange(v.top + 1)
        if v.kind == "char":
            return self.rng.randrange(0x41, 0x5B)
        if name in ("NID_TSR", "NID_LX"):
            return self.rng.randrange(1, 100)
        while True:
            raw = self.rng.randrange(1 << min(v.bits, 14) - 1)
            if not any(low <= raw <= high and state == "spare" for low, high, state, _ in v.values):
                return raw

    def body(self, items: tuple, env: dict) -> str:
        out = ""
        for i in items:
            if i.when and not all((env[n] in values) == wanted for n, wanted, values in i.when):
                continue
            if i.kind == "group":
                out += self.body(i.body, env)
            elif i.kind == "loop":
                n = self.force.pop(i.name, self.loops) if i.name in self.force else self.loops
                out += self.bits(i.name, n)
                for _ in range(n):
                    out += self.body(i.body, env)
            elif i.name == "OTHER":
                out += "1010"
            else:
                env[i.name] = raw = self.value(i.name)
                out += self.bits(i.name, raw)
        return out

    def packet(self, d: Packet, env: dict | None = None, length: int = 0) -> str:
        """``length`` is added to the correct L_PACKET."""
        env = env if env is not None else {}
        head = f"{d.number:08b}"
        if "Q_DIR" in d.header:
            env["Q_DIR"] = self.value("Q_DIR")
            head += self.bits("Q_DIR", env["Q_DIR"])
        body = self.body(d.body, env)
        if "L_PACKET" not in d.header:
            return head + body
        return head + f"{(len(head) + 13 + len(body) + length) % 8192:013b}" + body

    def telegram(self, container: str, packets: list[str], end: bool = True) -> str:
        x, y = map(int, self.version.split("."))
        fixed = {"M_VERSION": x << 4 | y, "Q_MEDIA": int(container == "LOOP")}
        out = ""
        for name in BALISE_HEADER if container == "BALISE" else LOOP_HEADER:
            out += self.bits(name, fixed[name] if name in fixed and name not in self.force else self.value(name))
        return out + "".join(packets) + ("1" * 8 if end else "")

    def message(self, d, packets: list[str], octets: int = 0) -> str:
        """``octets`` is added to the correct L_MESSAGE."""
        head, tail, env = f"{d.number:08b}", "", {}
        for name in d.header[2:]:
            tail += self.bits(name, self.value(name))
        text = tail + self.body(d.body, env) + "".join(packets)
        total = 18 + len(text)
        text += "0" * (-total % 8)
        return head + f"{((18 + len(text)) // 8 + octets) % 1024:010b}" + text


def container_of(d: Packet) -> str:
    return next(c for c in ("BALISE", "LOOP") if c in d.media) if d.media & {"BALISE", "LOOP"} else "RADIO"


def wrap(ref: Reference, b: Builder, d: Packet, text: str) -> tuple[str, str] | None:
    """Put a packet where it is allowed: a telegram if possible, otherwise the first message that lists it."""
    if d.direction == "T" and d.media & {"BALISE", "LOOP"}:
        c = container_of(d)
        return c, b.telegram(c, [text], end=d.number != 255)
    for m in ref.messages:
        if m.direction != d.direction or b.version not in m.versions:
            continue
        choice = next((c for c in m.required if d.number in c), None)
        if choice is None and d.number not in m.optional:
            continue
        others = [b.packet(ref.packet(m.direction, min(c), b.version)) for c in m.required if c is not choice]
        parts = [*others, text] if choice is None else [text, *others] if m.required.index(choice) == 0 else [*others, text]
        return "RADIO", b.message(m, parts)
    return None


def interesting(v) -> list[int]:
    """All values up to 7 bits; for longer variables the limits, the listed values and their neighbours."""
    top = (1 << v.bits) - 1
    if v.bits <= 7:
        return list(range(top + 1))
    out = {0, 1, 2, 3, top - 1, top, top >> 1, (top >> 1) + 1}
    for low, high, *_ in v.values:
        out |= {low - 1, low, low + 1, high - 1, high, high + 1}
    if v.top is not None:
        out |= {v.top - 1, v.top, v.top + 1}
    if v.kind == "bitset":
        out |= {1 << b for b in range(v.bits)} | {3}
    if v.kind == "digits":
        d = v.bits // 4
        out |= {int(x, 16) for x in ("1" * d, "12" + "F" * (d - 2), "F" * (d - 2) + "12", "9" * (d - 1) + "A", "0" * d, "1B" + "F" * (d - 2))}
    return sorted(k for k in out if 0 <= k <= top)


def paths(items: tuple, name: str, env: tuple = ()) -> Iterator[dict]:
    """Assignments of other variables that make ``name`` present."""
    for i in items:
        need = env + tuple((n, min(values) if wanted else next(k for k in range(1, 99) if k not in values)) for n, wanted, values in i.when)
        if i.name == name:
            yield dict(need)
        yield from paths(i.body, name, need)


def value_sweep(ref: Reference, versions=VERSIONS, seed: int = 16) -> Iterator[Probe]:
    """Each variable of each version with every interesting value, in the first packet, message or header that has it."""
    for version in versions:
        done = set()
        for d in sorted((p for p in ref.packets if version in p.versions), key=lambda p: (p.direction, p.number)):
            names: list[str] = []

            def collect(items):
                for i in items:
                    if i.name and i.kind == "var" and i.name != "OTHER":
                        names.append(i.name)
                    collect(i.body)

            collect(d.body)
            for name in dict.fromkeys(["Q_DIR", *names] if "Q_DIR" in d.header else names):
                if name in done:
                    continue
                need = next(paths(d.body, name), {}) if name != "Q_DIR" else {}
                done.add(name)
                for raw in interesting(ref.variable(name, version)):
                    b = Builder(ref, version, random.Random(f"{seed}/{version}/{name}/{raw}"), {**need, name: raw})
                    found = wrap(ref, b, d, b.packet(d))
                    if found and b.used:
                        yield Probe(f"value/{version}/{d.direction}{d.number}/{name}={raw}", found[0], version, found[1])
        for m in (m for m in ref.messages if version in m.versions):
            for name in [*m.header[2:], *(i.name for i in m.body)]:
                if name in done:
                    continue
                done.add(name)
                for raw in interesting(ref.variable(name, version)):
                    b = Builder(ref, version, random.Random(f"{seed}/{version}/{name}/{raw}"), {name: raw})
                    text = b.message(m, [b.packet(ref.packet(m.direction, min(c), version)) for c in m.required])
                    if b.used:
                        yield Probe(f"value/{version}/M{m.number}/{name}={raw}", "RADIO", version, text)
        for c, header in (("BALISE", BALISE_HEADER), ("LOOP", LOOP_HEADER)):
            for name in header:
                if name in done or name in ("M_VERSION", "Q_MEDIA"):
                    continue
                done.add(name)
                for raw in interesting(ref.variable(name, version)):
                    b = Builder(ref, version, random.Random(f"{seed}/{version}/{name}/{raw}"), {name: raw})
                    yield Probe(f"value/{version}/{c}/{name}={raw}", c, version, b.telegram(c, []))


def structure_sweep(ref: Reference, versions=VERSIONS, seed: int = 16) -> Iterator[Probe]:
    """Layout, media and faults for every packet and message number of every version, defined or not."""
    for version in versions:
        rng = random.Random(f"{seed}/{version}")
        for number in range(255):
            d = ref.packet("T", number, version)
            for c in ("BALISE", "LOOP"):
                b = Builder(ref, version, rng)
                b.loops = rng.choice((0, 1, 2))
                if d is None:
                    text = f"{number:08b}01{33:013b}" + "1010101010"
                    yield Probe(f"packet/{version}/{c}/{number}/undefined", c, version, b.telegram(c, [text]))
                    continue
                for variant in range(6):
                    b.loops = (0, 1, 2)[variant % 3]
                    yield Probe(f"packet/{version}/{c}/{number}/{variant}", c, version, b.telegram(c, [b.packet(d)]))
                if d.header != ("NID_PACKET",):
                    for delta in (-1, 1, 8):
                        yield Probe(f"packet/{version}/{c}/{number}/length{delta:+d}", c, version, b.telegram(c, [b.packet(d, length=delta)]))
                yield Probe(f"packet/{version}/{c}/{number}/twice", c, version, b.telegram(c, [b.packet(d), b.packet(d)]))
        for number in range(256):
            m = ref.message(number, version)
            if m is None:
                yield Probe(f"message/{version}/{number}/undefined", "RADIO", version, f"{number:08b}{11:010b}" + "0" * 70)
                continue
            for variant in range(3):
                b = Builder(ref, version, rng)
                b.loops = variant
                needed = [b.packet(ref.packet(m.direction, max(c) if variant else min(c), version)) for c in m.required]
                base = f"message/{version}/{number}/{variant}"
                yield Probe(base, "RADIO", version, b.message(m, needed))
                yield Probe(base + "/long", "RADIO", version, b.message(m, needed, 1))
                yield Probe(base + "/short", "RADIO", version, b.message(m, needed, -1))
            if m.required:
                yield Probe(f"message/{version}/{number}/missing", "RADIO", version, b.message(m, needed[:-1]))
            if len(needed) > 1:
                yield Probe(f"message/{version}/{number}/order", "RADIO", version, b.message(m, needed[::-1]))
            for p in range(256):
                d = ref.packet(m.direction, p, version)
                if d and d.header != ("NID_PACKET",) and not any(p in c for c in m.required):
                    b.loops = 1
                    yield Probe(f"message/{version}/{number}/with{p}", "RADIO", version, b.message(m, [*needed, b.packet(d)]))


def damage_sweep(ref: Reference, count: int = 2000, seed: int = 16) -> Iterator[Probe]:
    """Single flipped bits and cuts at random places of otherwise valid telegrams and messages."""
    rng = random.Random(seed)
    for k in range(count):
        version = rng.choice(VERSIONS)
        b = Builder(ref, version, rng)
        b.loops = rng.choice((0, 1, 2))
        if k % 2:
            m = rng.choice([m for m in ref.messages if version in m.versions])
            c, text = "RADIO", b.message(m, [b.packet(ref.packet(m.direction, min(x), version)) for x in m.required])
        else:
            c = rng.choice(("BALISE", "LOOP"))
            choice = [p for p in ref.packets if p.direction == "T" and version in p.versions and c in p.media and p.number != 255]
            text = b.telegram(c, [b.packet(p) for p in rng.sample(choice, 3)])
        if k % 3:
            at = rng.randrange(len(text))
            yield Probe(f"damage/{k}/flip{at}", c, version, text[:at] + "10"[int(text[at])] + text[at + 1 :])
        else:
            yield Probe(f"damage/{k}/cut", c, version, text[: rng.randrange(1, len(text))])


def rule_sweep(ref: Reference, versions=VERSIONS, seed: int = 16) -> Iterator[Probe]:
    """Pairs of packets for the rules that no single packet can break: identities, combinations and senders."""
    for version in versions:
        def build(number, **force):
            return Builder(ref, version, random.Random(f"{seed}/{version}/{number}"), force).packet(ref.packet("T", number, version))

        cases: list[tuple[str, str, list[str]]] = []
        for number, a, b in ((65, {"NID_TSR": 7}, {"NID_TSR": 8}), (66, {"NID_TSR": 7}, {"NID_TSR": 8}), (88, {"NID_LX": 7}, {"NID_LX": 8}),
                             (6, {"NID_VBCMK": 7, "NID_C": 3}, {"NID_VBCMK": 8, "NID_C": 3})):  # fmt: skip
            d = ref.packet("T", number, version)
            if d is None:
                continue
            if "BALISE" in d.media:
                cases += [(f"same-identity-{number}", "BALISE", [build(number, **a)] * 2), (f"two-identities-{number}", "BALISE", [build(number, **a), build(number, **b)])]
            if "RBC" in d.media:
                force = {k: v + 128 for k, v in a.items()}
                cases += [(f"same-identity-{number}", "RADIO", [build(number, **force)] * 2)]
        if version[0] == "1":
            cases += [("203-alone", "RADIO", [build(203)]), ("203-with-3", "RADIO", [build(3), build(203)])]
        if version == "2.3":
            for q in (0, 1, 2):
                cases += [(f"245-{q}-alone", "RADIO", [build(245, Q_NETWORKTYPE=q)]), (f"245-{q}-with-45", "RADIO", [build(45), build(245, Q_NETWORKTYPE=q)])]
        cases += [("senders-rbc", "RADIO", [build(27), build(5)]), ("senders-riu", "RADIO", [build(45), build(254)]), ("senders-mixed", "RADIO", [build(27), build(254)])]
        for name, c, packets in cases:
            b = Builder(ref, version, random.Random(seed))
            text = b.message(ref.message(24, version), packets) if c == "RADIO" else b.telegram(c, packets)
            yield Probe(f"rule/{version}/{c}/{name}", c, version, text)
        if version[0] != "1":
            b = Builder(ref, version, random.Random(seed), {"NID_BG": 16383})
            yield Probe(f"rule/{version}/BALISE/unknown-group", "BALISE", version, b.telegram("BALISE", []))
        for ack in (0, 1):
            b = Builder(ref, version, random.Random(seed), {"M_ACK": ack})
            yield Probe(f"rule/{version}/RADIO/39-ack-{ack}", "RADIO", version, b.message(ref.message(39, version), []))
