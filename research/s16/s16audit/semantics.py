"""Meaning of single raw values according to the reference. Independent of the decoder under test."""

from __future__ import annotations

from dataclasses import dataclass

from .reference import Variable

SCALE_CM = {0: 10, 1: 100, 2: 1000}  # Q_SCALE [7.5.1.129]

# States of a value
NUMBER = "number"  # a quantity in ``unit``, or a plain identity number
LABEL = "label"  # a listed value: enumeration or special value
SPARE = "spare"  # invalid [3.16.1.1.1]
NOT_VALID = "not_valid"  # M_VERSION only: printed as "not valid"
PREVIOUS = "previous"  # M_VERSION only: X = 0
NOT_USED = "not_used"  # BCD digits printed as "Not Used": the documents do not say that they are spare values
UNDEFINED = "undefined"  # the documents print no meaning for this value
NO_SCALE = "no_scale"  # distance whose Q_SCALE is spare


@dataclass(frozen=True)
class Meaning:
    state: str
    value: float | int | str | None = None
    unit: str = ""
    words: tuple = ()  # words of the printed label; empty for numbers

    @property
    def invalid(self) -> bool:
        return self.state in (SPARE, NOT_VALID)


def bcd(raw: int, bits: int, unused: str) -> Meaning:
    """Digits, left adjusted, filled with F [7.5.1.91.1, 7.5.1.92, 7.5.1.95]."""
    text = f"{raw:0{bits // 4}X}"
    digits = text.rstrip("F")
    if not digits:
        return Meaning(UNDEFINED)
    if any(c in "ABCDE" for c in digits):
        return Meaning(unused)
    if "F" in digits:
        return Meaning(UNDEFINED)  # a filler in front of a digit contradicts "left adjusted"
    return Meaning(NUMBER, digits)


def krint_length(raw: int) -> int:
    """L_NVKRINT [7.5.1.48.1]: 0, 25, 50, 75, 100, 150, 200, then steps of 100 m up to 2700 m."""
    return (0, 25, 50, 75, 100, 150, 200)[raw] if raw <= 6 else 200 + 100 * (raw - 6)


def interpret(v: Variable, raw: int, scale: int | None = None) -> Meaning:
    if not 0 <= raw < 1 << v.bits:
        raise ValueError(f"{raw} does not fit {v.name}, {v.bits} bits")
    if v.kind == "table":
        return Meaning(NUMBER, krint_length(raw), "m")
    listed = next((r for r in v.values if r[0] <= raw <= r[1]), None)
    if v.kind == "bitset":
        if raw == 0:
            return Meaning(v.zero and (LABEL if v.zero == "defined" else SPARE) or UNDEFINED, words=("none",) if v.zero == "defined" else ())
        on = {b for b in range(v.bits) if raw >> b & 1}
        if on & v.spare_bits:
            return Meaning(SPARE)
        names = dict(v.defined_bits)
        if on - names.keys():
            return Meaning(UNDEFINED)
        return Meaning(LABEL, words=tuple(w for b in sorted(on) for w in names[b]))
    if v.kind == "version":
        if listed:
            return Meaning(listed[2], f"{raw >> 4}.{raw & 15}")
        return Meaning(NUMBER, f"{raw >> 4}.{raw & 15}")
    if listed:
        low, high, state, words = listed
        if state in (SPARE, NOT_VALID, NOT_USED):
            return Meaning(state)
        if low == high:
            return Meaning(LABEL, words=words)
        # a range with a common remark, such as "reserved for RBC transmission": the number itself remains the value
        return Meaning(NUMBER, raw, v.unit, words)
    if v.kind == "group":
        return Meaning(NUMBER, f"{raw >> 14}-{raw & 0x3FFF}")
    if v.kind == "digits":
        return bcd(raw, v.bits, v.digit_state)
    if v.kind == "char":
        return Meaning(NUMBER, chr(raw))  # ISO 8859-1 [7.5.1.174]
    if v.kind in ("distance", "signed_distance"):
        if scale not in SCALE_CM:
            return Meaning(NO_SCALE)
        n = raw - (1 << v.bits) if v.kind == "signed_distance" and raw >> (v.bits - 1) else raw
        return Meaning(NUMBER, n * SCALE_CM[scale] / 100, "m")
    if v.kind == "number":
        if v.top is not None and raw > v.top:
            return Meaning(UNDEFINED)
        return Meaning(NUMBER, round(raw * v.step, 2), v.unit)
    if v.kind == "identity":
        return Meaning(NUMBER, raw) if v.top is None or raw <= v.top else Meaning(UNDEFINED)
    return Meaning(UNDEFINED)  # an enumeration that does not list the value
