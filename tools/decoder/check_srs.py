#!/usr/bin/env python3
"""Compare the packet, message and variable definitions with the text of SUBSET-026.

    check_srs.py "SUBSET-026-7 v360.pdf" "SUBSET-026-8 v360.pdf"

The PDF files are not part of the repository. The program needs pdftotext. It compares, in order, the name and length of
every row of every packet table, the transmission media, the fixed variables and packets of every radio message, and the
length of every variable. It does not check the conditions of optional rows, which stand in the remarks, or value tables.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "decoder"))

from railproto.etcs import schema  # noqa: E402
from railproto.etcs.schema import MESSAGES, OPAQUE, TEXT, TO_TRACK, TO_TRAIN, Repeat, When  # noqa: E402

PAGE = re.compile(r"^\s*(SUBSET-026-\d.*|3\.6\.0\s.*|\d\d/\d\d/\d{4}\s.*|ERA \* UNISIG.*)$")


def text_of(pdf: str) -> list[str]:
    out = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
    return [line for line in out.replace("\f", "\n").split("\n") if line.strip() and not PAGE.match(line)]


def sections(lines: list[str], title: str) -> dict[tuple[str, int], list[str]]:
    """Sections whose heading contains ``title`` and a number, without the table of contents."""
    out, current = {}, None
    for line in lines:
        if m := re.match(r"^(\d+(?:\.\d+)+)\s+(.*)", line):
            t = re.search(title + r"\s*(\d+)\s*:", m[2], re.I)
            current = None
            if t and "....." not in line:
                current = out.setdefault((m[1], int(t[1])), [])
        elif current is not None:
            current.append(line)
    return out


def rows(lines: list[str]) -> list[tuple[str, int]]:
    """Table rows. Lines without a length are remarks that happen to start with the name of a variable."""
    pattern = re.compile(r"^\s*(?:Content\s+)?([A-Z]+(?:_[A-Z0-9]+)+)(?:\s*\([^)]*\))?\s+(\d+)(?:\s*\+\s*(\d+))?(?=\s|$)")
    out = []
    for before, line in zip(["", *lines], lines):  # noqa: B905
        if m := pattern.match(line):
            out.append((m[1], int(m[2]) + int(m[3] or 0)))
        elif (m := re.match(r"^\s*([A-Z]+(?:_[A-Z0-9]+)+)(?:\([^)]*\))?\s", line)) and (n := re.match(r"^\s{40,70}(\d+)\s", before)):
            out.append((m[1], int(n[1])))  # the length is set one line higher than the name
    return out


def media(lines: list[str]) -> set[str]:
    text = next((line for line in lines if line.startswith("Transmitted")), "").upper()
    return {"BALISE", "LOOP", "RBC", "RIU"} if "ANY" in text else set(re.findall(r"BALISE|LOOP|RBC|RIU", text))


def lengths(lines: list[str]) -> dict[str, int]:
    """Length of every variable in 7.5, taken from the first "N bits" after its heading."""
    out, name = {}, None
    for line in lines:
        if m := re.match(r"^7\.5\.[01]\.[\d.]+\s+([A-Z]+(?:_[A-Z0-9]+)+)\s*(?:\(|$)", line):
            name = m[1]
        elif name and (m := re.match(r"^\s*(\d+)(?:\s*\+\s*(\d+))? bits?\b", line)):
            out[name] = int(m[1]) + int(m[2] or 0)
            name = None
    return out


def flat(body: tuple) -> list[str]:
    out = []
    for item in body:
        if isinstance(item, str):
            out.append(item)
        elif isinstance(item, When):
            out += flat(item.body)
        elif isinstance(item, Repeat):
            out += ["N_ITER", *flat(item.body)]
        elif item is TEXT:
            out.append("X_TEXT")
        elif item is not OPAQUE:
            raise TypeError(item)
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    seven, eight = text_of(argv[0]), text_of(argv[1])
    variables, problems, equal = schema.variables(), [], 0
    tables = sections(seven, "Packet Number")
    for direction, prefix in ((TO_TRAIN, "7.4.2"), (TO_TRACK, "7.4.3")):
        found = {n: (c, r) for (c, n), r in tables.items() if c.startswith(prefix)}
        defined = {n: d for n, d in schema.packets(direction).items() if d.chapter == "7"}
        if found.keys() != defined.keys():
            problems.append(f"packets {direction}: only in the document {sorted(found.keys() - defined.keys())}, only here {sorted(defined.keys() - found.keys())}")
        for n in sorted(found.keys() & defined.keys()):
            clause, table = found[n]
            d = defined[n]
            want, got = rows(table), [(v, variables[v].bits) for v in flat(d.header + d.body)]
            if clause != d.clause:
                problems.append(f"packet {n} {direction}: clause {clause}, here {d.clause}")
            if want != got:
                problems.append(f"packet {n} {direction}:\n  document {want}\n  here     {got}")
            else:
                equal += 1
            if direction == TO_TRAIN and media(table) != set(d.media):
                problems.append(f"packet {n}: transmitted by {media(table)}, here {d.media}")
    print(f"{equal} packet tables equal")
    found = lengths(seven)
    for name in sorted(found.keys() | variables.keys()):
        if name not in found or name not in variables or found[name] != variables[name].bits:
            problems.append(f"variable {name}: document {found.get(name)}, here {variables[name].bits if name in variables else None}")
    print(f"{sum(name in variables and variables[name].bits == n for name, n in found.items())} variable lengths equal")
    equal = 0
    found = {n: (c, r) for (c, n), r in sections(eight, "Message").items()}
    if found.keys() != MESSAGES.keys():
        problems.append(f"messages: only in the document {sorted(found.keys() - MESSAGES.keys())}, only here {sorted(MESSAGES.keys() - found.keys())}")
    for n in sorted(found.keys() & MESSAGES.keys()):
        clause, table = found[n]
        d = MESSAGES[n]
        names = [m[1] for line in table if (m := re.match(r"^\s*\d+\s+([A-Z]+(?:_[A-Z0-9]+)+)", line))]
        numbers = {int(x) for line in table for m in re.finditer(r"Packet(?: type|s)? (\d+)((?:\s*(?:,|or|and)\s*(?:Packet )?\d+)*)", line, re.I)
                   for x in re.findall(r"\d+", m[0])}  # fmt: skip
        want = [v for v in d.header + d.body if isinstance(v, str)]
        same = len(names) == len(want) and all(w.startswith(n) for n, w in zip(names, want, strict=True))  # long names are cut in the table
        if not same or clause != d.clause or not numbers >= {p for c in d.required for p in c} - {2, 3}:
            problems.append(f"message {n} ({clause}, here {d.clause}):\n  document {names} {numbers}\n  here     {want} {d.required}")
        else:
            equal += 1
    print(f"{equal} messages equal")
    for p in problems:
        print("DIFFERENT", p)
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
