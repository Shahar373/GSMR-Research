"""Interpretation of single variable values [SUBSET-026-V360, 7.3.2 and 7.5]."""

from __future__ import annotations

from typing import NamedTuple

from .schema import VariableDef

SCALE_DM = {0: 1, 1: 10, 2: 100}  # Q_SCALE to decimetres
SPARE = "spare value"


class Meaning(NamedTuple):
    value: object
    unit: str
    text: str
    valid: bool = True


def version_text(raw: int) -> str:
    """X.Y: X in the three most significant bits, Y in the other four [7.5.1.79]."""
    return f"{raw >> 4}.{raw & 15}"


def _digits(raw: int, count: int) -> Meaning:
    text = f"{raw:0{count}X}"
    digits = text.rstrip("F")
    return Meaning(digits, "", "" if digits else "no digits", digits.isdecimal() or not digits)


def _distance(raw: int, scale: int | None) -> Meaning:
    if scale is None:
        raise LookupError("distance without Q_SCALE")  # an error in the schema, not in the data
    if scale not in SCALE_DM:
        return Meaning(None, "", "unknown, Q_SCALE is spare")  # Q_SCALE itself is reported as invalid
    return Meaning(raw * SCALE_DM[scale] / 10, "m", "")


def interpret(v: VariableDef, raw: int, scale: int | None = None) -> Meaning:
    if not 0 <= raw < 1 << v.bits:
        raise ValueError(f"{raw} does not fit {v.name}")
    if v.kind == "version":
        good = not any(low <= raw <= high for low, high in v.spare)
        return Meaning(version_text(raw), "", "" if good else "not a valid version", good)
    if v.kind != "bitset" and any(low <= raw <= high for low, high in v.spare):  # a bitset lists spare bits, not values
        return Meaning(None, "", SPARE, False)
    if raw in v.values and v.kind != "bitset":
        return Meaning(None, "", v.values[raw])
    match v.kind:
        case "number":
            return Meaning(round(raw * v.step, 2) if isinstance(v.step, float) else raw * v.step, v.unit, "")
        case "distance":
            return _distance(raw, scale)
        case "signed_distance":  # two's complement [7.3.2.7]
            return _distance(raw - (1 << v.bits) if raw >> v.bits - 1 else raw, scale)
        case "bitset":
            if raw == 0:
                return Meaning(None, "", v.none or SPARE, v.none is not None)
            on = [b for b in range(v.bits) if raw >> b & 1]
            spare = [b for b in on if b not in v.values]
            return Meaning(None, "", "; ".join([v.values[b] for b in on if b in v.values] + [f"spare bit {b}" for b in spare]), not spare)
        case "digits":
            return _digits(raw, v.bits // 4)
        case "national":  # every value is allowed, only some are listed
            return Meaning(raw, "", "non-interoperable value")
        case "balise_group":
            return Meaning(f"{raw >> 14}-{raw & 0x3FFF}", "", f"NID_C {raw >> 14}, NID_BG {raw & 0x3FFF}")
        case "char":
            return Meaning(chr(raw), "", "")  # ISO 8859-1 equals the first 256 code points
        case "kr_length":  # 7.5.1.48.1: 0 to 100 m in steps of 25, 150 m, then steps of 100 from 200 m
            return Meaning(raw * 25 if raw <= 4 else 150 if raw == 5 else 200 + 100 * (raw - 6), "m", "")
    raise ValueError(f"{v.name}: value {raw} has no definition")
