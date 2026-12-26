"""Compare two readings of the same data field by field.

A reading is a verdict, a list of issue codes and a list of ``Record``. It can come from the oracle, from the decoder
under test, or from a stored run. An equal verdict never ends the comparison: that is the purpose of this module.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass, field, replace
from functools import cache

from . import semantics
from .reference import FOLDER

LEVELS = ("verdict", "issues", "structure", "raw", "semantics")

IDENTICAL = "IDENTICAL"
SAME_VERDICT_DIFFERENT_FIELDS = "SAME_VERDICT_DIFFERENT_FIELDS"
SAME_VERDICT_DIFFERENT_ISSUES = "SAME_VERDICT_DIFFERENT_ISSUES"
DIFFERENT_VERDICT = "DIFFERENT_VERDICT"


class _Unasserted:
    """The expected side makes no statement. It equals nothing and is skipped by ``compare``."""

    def __repr__(self) -> str:
        return "UNASSERTED"


UNASSERTED = _Unasserted()
# One variable, several published names. The first name is the canonical one.
NAMES = {"Q_LENGTH": "Q_INTEGRITY", "Q_STATUS": "Q_STATUSLRBG", "Q_NVSRBKTRG": "Q_NVSBTSMPERM", "V_LOA": "V_EMA", "T_LOA": "T_EMA", "NID_STM": "NID_NTC"}
KINDS = {"variable": "variable"}  # every other kind is a region without a value: opaque, padding, filler, unparsed
UNITS = {"m/s2": "m/s²", "hours": "h"}


@dataclass(frozen=True)
class Record:
    path: str  # header/NID_C, p2/D_LINK[1], p2/M_NVKVINT[1]#2
    name: str
    kind: str
    offset: int
    bits: int
    raw: object = None
    value: object = None
    unit: object = ""
    valid: object = True
    label: object = ""  # text, or a tuple of words that the text must reflect


@dataclass(frozen=True)
class Difference:
    level: str
    path: str
    aspect: str  # missing, unexpected, name, offset, bits, raw, value, unit, valid, label, verdict, issue
    expected: object
    actual: object

    def to_dict(self) -> dict:
        def plain(v):
            return " ".join(v) if isinstance(v, tuple) else v if isinstance(v, (int, float, str, bool, type(None))) else str(v)

        return {"level": self.level, "path": self.path, "aspect": self.aspect, "expected": plain(self.expected), "actual": plain(self.actual)}


@dataclass(frozen=True)
class Reading:
    verdict: object  # str, or a frozenset of admissible verdicts
    records: tuple
    issues: tuple = ()
    certain_to: int | None = None  # records beyond this bit are not compared


@dataclass
class Comparison:
    outcome: str
    differences: list = field(default_factory=list)

    @property
    def levels(self) -> list[str]:
        found = {d.level for d in self.differences}
        return [x for x in LEVELS if x in found]


def _paths(leaves) -> list[str]:
    """Paths do not contain positions, so that a shifted field is reported as shifted and not as another field."""
    seen, out, packet = Counter(), [], 0
    for x in leaves:
        if x.kind == "variable" and x.name == "NID_PACKET":
            packet += 1
        group = f"p{packet}" if packet and x.kind not in ("padding", "filler") else "header" if not packet else "end"
        name = x.name if x.kind == "variable" else f"({x.kind})"
        path = f"{group}/{name}" + (f"[{','.join(map(str, x.index))}]" if x.index else "")
        seen[path] += 1
        out.append(path if seen[path] == 1 else f"{path}#{seen[path]}")
    return out


def _canonical(leaves) -> list:
    return [replace(x, name=NAMES.get(x.name, x.name)) for x in leaves]


def from_expectation(x) -> Reading:
    """``oracle.Expectation`` as a reading. What the documents leave open becomes UNASSERTED."""
    leaves, out = _canonical(x.leaves), []
    for leaf, path in zip(leaves, _paths(leaves)):
        r = Record(path, leaf.name if leaf.kind == "variable" else "", leaf.kind, leaf.offset, leaf.bits, leaf.raw)
        m = leaf.meaning
        if m is None:
            r = replace(r, raw=UNASSERTED, value=UNASSERTED, unit=UNASSERTED, valid=UNASSERTED, label=UNASSERTED)
        elif m.state == semantics.NUMBER:
            r = replace(r, value=m.value, unit=UNITS.get(m.unit, m.unit), label=UNASSERTED)  # remarks about ranges are not a label
        elif m.state == semantics.LABEL:
            # a listed value has a text. The documents print no number for it, so a number is not checked
            r = replace(r, value=UNASSERTED, unit=UNASSERTED, label=m.words)
        else:
            r = replace(r, value=UNASSERTED, unit=UNASSERTED, label=UNASSERTED, valid=False if m.invalid else UNASSERTED)
        out.append(r)
    return Reading(x.verdicts, tuple(out), certain_to=x.certain_to)


def from_observation(o) -> Reading:
    leaves = _canonical(o.leaves)
    out = [Record(path, x.name if x.kind == "variable" else "", x.kind, x.offset, x.bits, x.raw, x.value, x.unit, x.valid, x.meaning)
           for x, path in zip(leaves, _paths(leaves))]  # fmt: skip
    return Reading(o.verdict, tuple(out), tuple(sorted(i[0] for i in o.issues)))


@cache
def _synonyms() -> dict:
    data = json.loads((FOLDER / "label-synonyms.json").read_text(encoding="utf-8"))
    return {(n, words): tuple(labels) for n, entries in data["labels"].items() for words, labels in entries.items()}


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+|\d+(?:\.\d+)?", text.lower()))


def label_agrees(name: str, words: tuple, text: str) -> bool:
    """True if ``text`` reflects the printed label: every distinctive word or number occurs, or a person reviewed the pair."""
    if not text:
        return False
    if text in _synonyms().get((name, " ".join(words)), ()):
        return True
    want, have = _tokens(" ".join(words)), _tokens(text)
    return bool(want) and want <= have


def _same(aspect: str, name: str, a, b) -> bool:
    if a is UNASSERTED or b is UNASSERTED:
        return True
    if aspect == "label" and isinstance(a, tuple):
        return label_agrees(name, a, b)
    if isinstance(a, float) and isinstance(b, (int, float)) or isinstance(b, float) and isinstance(a, (int, float)):
        return abs(a - b) < 1e-9
    return type(a) is type(b) and a == b


def compare(expected: Reading, actual: Reading, issues: bool = False) -> Comparison:
    """All differences, not only the first one. ``issues`` also compares the issue codes, which only two runs of one decoder share."""
    out: list[Difference] = []
    admissible = expected.verdict if isinstance(expected.verdict, frozenset) else frozenset({expected.verdict})
    if actual.verdict not in admissible:
        out.append(Difference("verdict", "", "verdict", " or ".join(sorted(admissible)), actual.verdict))
    if issues and expected.issues != actual.issues:
        out.append(Difference("issues", "", "issue", " ".join(expected.issues), " ".join(actual.issues)))
    limit = min((r.certain_to for r in (expected, actual) if r.certain_to is not None), default=None)

    def inside(records):
        return {r.path: r for r in records if limit is None or r.offset + r.bits <= limit}

    left, right = inside(expected.records), inside(actual.records)
    for path, e in left.items():
        a = right.get(path)
        if a is None:
            out.append(Difference("structure", path, "missing", e.offset, None))
            continue
        for level, aspects in (("structure", ("offset", "bits")), ("raw", ("raw",)), ("semantics", ("value", "unit", "valid", "label"))):
            for aspect in aspects:
                if not _same(aspect, e.name, getattr(e, aspect), getattr(a, aspect)):
                    out.append(Difference(level, path, aspect, getattr(e, aspect), getattr(a, aspect)))
    out += [Difference("structure", p, "unexpected", None, a.offset) for p, a in right.items() if p not in left]
    levels = {d.level for d in out}
    outcome = (DIFFERENT_VERDICT if "verdict" in levels else SAME_VERDICT_DIFFERENT_FIELDS if levels - {"issues"}
               else SAME_VERDICT_DIFFERENT_ISSUES if levels else IDENTICAL)  # fmt: skip
    return Comparison(outcome, out)


# ---- digests, for a compact record of a run
_VIEWS = {"structure": ("path", "kind", "offset", "bits"), "raw": ("path", "offset", "bits", "raw"), "semantics": ("path", "raw", "value", "unit", "valid", "label")}


def digest(reading: Reading, view: str) -> str:
    rows = [[getattr(r, a) for a in _VIEWS[view]] for r in reading.records]
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()[:16]


def digests(reading: Reading) -> dict:
    return {v: digest(reading, v) for v in _VIEWS}
