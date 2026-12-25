"""Which parts of the definitions a set of decoded messages has exercised.

A part is one variable at one nesting depth in a header, message or packet, for example ``("to train", "Packet 27",
"V_DIFF", 2)``. A definition counts as covered only when all its parts have been seen.

An outcome is one way through a structure: a condition that holds or not, or a repetition that occurs zero times, once or
more often. For example ``("to train", "Packet 27", "3.3 Q_DIFF", "holds")``; the numbers are the place in the definition.
"""

from __future__ import annotations

from ..model import DecodeResult, Field, Verdict
from .languages import for_version, language
from .schema import BALISE_HEADER, LOOP_HEADER, OPAQUE, TEXT, TO_TRACK, TO_TRAIN, Language, Repeat, When

Part = tuple[str, str, str, int]
SHORT = {TO_TRAIN: "to train", TO_TRACK: "to track"}


def _parts(body: tuple, depth: int = 0) -> set[tuple[str, int]]:
    out: set[tuple[str, int]] = set()
    for item in body:
        if isinstance(item, str):
            out.add((item, depth))
        elif isinstance(item, When):
            out |= _parts(item.body, depth)
        elif isinstance(item, Repeat):
            out |= {("N_ITER", depth)} | _parts(item.body, depth + 1)
        elif item is TEXT:
            out.add(("X_TEXT", depth + 1))
        elif item is OPAQUE:
            out.add(("(undefined content)", depth))
    return out


def _outcomes(body: tuple, place: str = "") -> set[tuple[str, str]]:
    out: set[tuple[str, str]] = set()
    for k, item in enumerate(body):
        here = f"{place}{k}"
        if isinstance(item, When):
            out |= {(f"{here} {item.name}", "holds"), (f"{here} {item.name}", "fails")} | _outcomes(item.body, f"{here}.")
        elif isinstance(item, Repeat):
            out |= {(f"{here} N_ITER", n) for n in ("none", "one", "several")} | _outcomes(item.body, f"{here}.")
    return out


def _bodies(lang: Language):
    yield "to train", "Balise header", BALISE_HEADER
    yield "to train", "Loop header", LOOP_HEADER
    for m in lang.messages.values():
        yield SHORT[m.direction], f"Message {m.number}", m.header + m.body
    for direction in (TO_TRAIN, TO_TRACK):
        for p in lang.packets(direction).values():
            yield SHORT[direction], f"Packet {p.number}", p.header + p.body


def defined_parts(lang: Language | None = None) -> dict[tuple[str, str], set[Part]]:
    """All parts by definition: headers, messages (without their packets) and packets in both directions."""
    return {(where, unit): {(where, unit, n, d) for n, d in _parts(body)} for where, unit, body in _bodies(lang or language("2.1"))}


def defined_outcomes(lang: Language) -> dict[tuple[str, str], set[tuple[str, str, str, str]]]:
    """All outcomes by definition. Definitions without conditions and repetitions have none."""
    return {(where, unit): {(where, unit, *o) for o in _outcomes(body)} for where, unit, body in _bodies(lang)}


def observed_parts(result: DecodeResult) -> set[Part]:
    """Parts that occur in one decoded message."""
    if result.unsupported or not result.fields:
        return set()
    if result.container == "RADIO":
        number = result.fields[0].children[0].raw
        where, own = SHORT[for_version(result.system_version).messages[number].direction], f"Message {number}"
    else:
        where, own = "to train", "Balise header" if result.container == "BALISE" else "Loop header"
    out: set[Part] = set()

    def visit(f: Field, unit: str) -> None:
        if f.kind == "packet":
            unit = f.name
        for c in f.children:
            visit(c, unit)
        if f.kind == "variable" or f.kind == "opaque" and unit != own:
            out.add((where, unit, f.name, len(f.index)))

    for f in result.fields:
        visit(f, own)
    return out


def observed_outcomes(result: DecodeResult) -> set[tuple[str, str, str, str]]:
    """Outcomes in one accepted message; a rejected one can end early. The definitions are walked again along the values."""
    if result.verdict != Verdict.ACCEPTED:
        return set()
    lang, out = for_version(result.system_version), set()
    direction = lang.messages[result.fields[0].children[0].raw].direction if result.container == "RADIO" else TO_TRAIN

    def walk(body: tuple, values, env: dict, unit: str, place: str) -> None:
        for k, item in enumerate(body):
            here = f"{place}{k}"
            if isinstance(item, str):
                env[item] = next(values).raw
            elif isinstance(item, When):
                holds = env[item.name] in item.values
                out.add((SHORT[direction], unit, f"{here} {item.name}", "holds" if holds else "fails"))
                if holds:
                    walk(item.body, values, env, unit, f"{here}.")
            elif isinstance(item, Repeat):
                count = next(values).raw
                out.add((SHORT[direction], unit, f"{here} N_ITER", ("none", "one", "several")[min(count, 2)]))
                for _ in range(count):
                    walk(item.body, values, dict(env), unit, f"{here}.")
            elif item is TEXT:
                for _ in range(env["L_TEXT"]):
                    next(values)

    for f in result.fields:
        for p in f.walk():
            if p.kind != "packet":
                continue
            definition = lang.packets(direction).get(p.children[0].raw)
            if definition:
                walk(definition.header + definition.body, p.leaves(), {}, p.name, "")
    return out
