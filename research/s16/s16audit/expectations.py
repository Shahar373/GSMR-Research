"""What the packaged files themselves say about the expected result, with the provenance of each value.

* Published rows: names, lengths and raw values from SUBSET-076-6-3. They are independent of this project, apart from
  the values that ``adapted`` names. The sequences print no verdict and no octets: the octets were assembled here.
* Laboratory expectations: ``expect`` of lab fixtures. The authors of the decoder wrote them, so they are not
  independent evidence. The audit checks them against the reference as well.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .compare import NAMES
from .inventory import Entry

PUBLISHED = "PUBLISHED"
PLACEHOLDER = "PLACEHOLDER"  # the source prints a symbol, this project inserted a number
REINTERPRETED = "REINTERPRETED"  # the source prints another number of binary digits
ASSUMED = "ASSUMED"  # empty cell

AGREE = "AGREE"  # rows and reference describe the same fields
AGREE_BEFORE_FAULT = "AGREE_BEFORE_FAULT"  # equal up to the point where the data breaks a rule
CONTRADICT = "CONTRADICT"  # the rows are not a layout that the reference admits for these octets
NO_ROWS = "NO_ROWS"


def provenance(e: Entry) -> list[str]:
    """One mark for each row. A note names a variable, not its place, so it applies to all rows of that name."""
    marks = [PUBLISHED] * len(e.rows)
    for note in e.adapted:
        if m := re.match(r"(\w+) is the placeholder .*; (\d+) inserted", note):
            hits, mark = [k for k, r in enumerate(e.rows) if r[0] == m[1] and r[2] == int(m[2])], PLACEHOLDER
        elif m := re.match(r"(\w+) is printed with", note):
            hits, mark = [k for k, r in enumerate(e.rows) if r[0] == m[1]], REINTERPRETED
        elif m := re.match(r"(\w+) is an empty cell; read as a space", note):
            hits, mark = [k for k, r in enumerate(e.rows) if r[0] == m[1] and r[2] == 32], ASSUMED
        elif re.match(r"\d+ padding bits? added", note):
            continue
        else:
            raise ValueError(f"{e.key}: note without a rule: {note}")
        if not hits:
            raise ValueError(f"{e.key}: no row for the note {note}")
        for k in hits:
            marks[k] = mark
    return marks


def octets_follow_rows(e: Entry) -> bool:
    """The octets are the rows, most significant bit first [7.3.2.10], followed by zero bits only."""
    text = "".join(f"{raw:0{bits}b}" for _, bits, raw in e.rows)
    data = "".join(f"{o:08b}" for o in e.data)
    return data.startswith(text) and set(data[len(text) :]) <= {"0"} and len(text) <= e.bit_length <= len(data)


@dataclass(frozen=True)
class RowCheck:
    status: str
    first: int | None = None  # row number from 1
    published: str = ""
    reference: str = ""


def check_rows(e: Entry, expectation) -> RowCheck:
    if not e.rows:
        return RowCheck(NO_ROWS)
    text = "".join(f"{o:08b}" for o in e.data)
    regions = any(r[0].startswith("(") for r in e.rows)  # laboratory rows also name content without a definition
    got = [(NAMES.get(x.name, x.name), x.bits, x.raw, x.offset) if x.kind == "variable"
           else ("(undefined content)", x.bits, int(text[x.offset : x.offset + x.bits], 2), x.offset)
           for x in expectation.leaves if x.kind == "variable" or x.kind == "opaque" and regions]  # fmt: skip
    want, position = [], 0
    for name, bits, raw in e.rows:
        want.append((NAMES.get(name, name), bits, raw, position))
        position += bits
    k = next((k for k, (a, b) in enumerate(zip(want, got)) if a != b), min(len(want), len(got)))
    if k == len(want) == len(got):
        return RowCheck(AGREE)
    at = want[k][3] if k < len(want) else position
    status = AGREE_BEFORE_FAULT if at >= expectation.certain_to else CONTRADICT

    def show(rows):
        return "{} {} bits = {} at bit {}".format(*rows[k]) if k < len(rows) else "end"

    return RowCheck(status, k + 1, show(want), show(got))


def check_recorded(e: Entry, expectation) -> dict | None:
    """Compare what the fixture file records in ``expect`` with the reference. The decoder takes no part in this."""
    if not e.expect:
        return None
    from .compare import from_expectation, label_agrees  # only for the common notation of values
    from .semantics import LABEL, NUMBER

    wrong, records = [], from_expectation(expectation).records
    leaves = expectation.leaves
    for name, nth, value, unit, meaning in e.expect.get("values", ()):
        hits = [(leaf, r) for leaf, r in zip(leaves, records, strict=True) if leaf.name == name]
        if len(hits) < nth:
            wrong.append(f"{name} {nth}: not in the reference")
            continue
        leaf, r = hits[nth - 1]
        m = leaf.meaning
        if m.state == NUMBER and (m.value != value or r.unit != unit) or m.state == LABEL and not label_agrees(name, m.words, meaning):
            wrong.append(f"{name} {nth}: recorded {value} {unit} {meaning}, reference {m.value} {r.unit} {' '.join(m.words)}")
        elif m.state not in (NUMBER, LABEL) and value is not None:
            wrong.append(f"{name} {nth}: recorded {value}, reference has no value")
    verdict = e.expect.get("verdict")
    return {"verdict": verdict, "admissible": verdict in expectation.verdicts, "values": len(e.expect.get("values", ())), "wrong_values": wrong}
