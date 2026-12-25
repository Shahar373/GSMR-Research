#!/usr/bin/env python3
"""Compare the definitions of one system version with the text of SUBSET-026.

    check_srs.py VERSION "SUBSET-026-6.pdf" "SUBSET-026-7.pdf" "SUBSET-026-8.pdf"

Versions 1.0 to 2.1 are compared with issue 3.6.0, versions 2.2 to 3.0 with issue 4.0.0. The PDF files are not part of
the repository. The program needs pdftotext. It compares, in order, the name and length of every row of every packet
table, the transmission media, the lists of packets, the fixed variables and packets of every radio message, the optional
packets, the length of every variable and the spare values of enumerations. If chapter 6 replaces or withdraws a table for
the version, the definition must follow that clause. It does not check the conditions of optional rows, which stand in the
remarks, or the wording of values.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "decoder"))

from railproto.etcs.languages import language  # noqa: E402
from railproto.etcs.schema import OPAQUE, TEXT, TO_TRACK, TO_TRAIN, Repeat, When  # noqa: E402

CLAUSE = re.compile(r"^(\d+(?:\.\d+)+)\s+(.*)")
# Clauses of chapter 6 that apply to a version, as listed in 6.5.2.3 for X = 2, and the clauses with the lists of packets
EXCEPTIONS = {
    "2.0": ("6.5.1.5.25.1",),
    "2.1": ("6.5.1.5.25.1",),
    "2.2": ("6.5.1.5.12.1", "6.5.1.5.27.3", "6.5.1.5.27.4", "6.5.1.5.27.5", "6.5.1.5.35.2", "6.5.2.3.6.1", "6.5.2.3.6.2", "6.5.2.3.12.1", "6.5.2.3.12.2",
            "6.5.2.3.13.1", "6.5.1.6.6.3.2"),
    "2.3": ("6.5.1.5.12.1", "6.5.1.5.27.3", "6.5.1.5.27.4", "6.5.1.5.27.5", "6.5.2.3.12.1", "6.5.2.3.12.2", "6.5.2.3.13.1", "6.5.2.3.16.2"),
}  # fmt: skip
LISTS = {  # track packets, train packets, optional packets by message, common optional packets
    "1": ("6.5.1.5.2", "6.5.1.5.2.1", "6.5.1.6.5", "6.5.1.6.6"),
    "2.0": ("7.4.1.1", "6.5.2.3.2.1", "8.4.4.4.1", "8.4.4.4.1.1"),
    "2.1": ("7.4.1.1", "6.5.2.3.3.1", "8.4.4.4.1", "8.4.4.4.1.1"),
    "2.2": ("6.5.2.3.14.1", "", "8.4.4.4.1", "6.5.2.3.15.1"),
    "2.3": ("6.5.2.3.16.1", "7.4.1.2", "6.5.2.3.17.1", "6.5.2.3.18.1"),
    "": ("7.4.1.1", "7.4.1.2", "8.4.4.4.1", "8.4.4.4.1.1"),
}
# Where the definitions deliberately hold more than the lists say; discrepancies.md gives the reasons
KNOWN = {"1": {"packets": {76}, "optional": {(33, 49), *((n, 76) for n in (3, 24, 28, 33)), *((37, n) for n in (3, 42, 45, 49, 57, 58, 72, 76, 79, 131, 140, 203))}}}

PAGE = re.compile(r"^\s*(SUBSET-026-\d.*|\d\.\d\.\d\s+Chapter.*|\d\d/\d\d/\d{4}.*|ERA \* UNISIG.*)$")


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


def clauses(lines: list[str]) -> dict[str, tuple[str, list[str]]]:
    """Heading (up to the first colon or full stop) and text of every numbered clause."""
    out, current = {}, None
    for line in lines:
        m = CLAUSE.match(line)
        if m and "....." not in line:
            current = out.setdefault(m[1], [])
            current.clear()  # the last occurrence counts; earlier ones stand in the table of contents
            current.append(m[2])
        elif current is not None:
            current.append(line)
    return {c: (re.split(r":\s*$", " ".join(x.strip() for x in t[:3]), maxsplit=1, flags=re.M)[0], t) for c, t in out.items()}


def numbers(lines: list[str]) -> set[int]:
    return {int(n) for line in lines for n in re.findall(r"(?<![\w.])\d+(?![\w.])", line)}


def spare(lines: list[str], bits: int) -> set[int]:
    """Values that a table marks as spare."""

    def number(text: str) -> int:
        text = text.replace(" ", "")
        return int(text, 2 if len(text) == bits and set(text) <= {"0", "1"} else 10)

    out = set()
    for line in lines:
        if m := re.match(r"^(?:Special/Reserved Values)?\s*(\d[\d ]*?)(?:\s*[–-]+\s*(\d[\d ]*?))?\s+(?:to\s+(\d+)\s+)?Spare", line, re.I):
            low = number(m[1])
            out |= set(range(low, number(m[2] or m[3] or m[1]) + 1))
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__)
        return 2
    version = argv[0]
    lang = language(version)
    six, seven, eight = (text_of(p) for p in argv[1:])
    variables, problems, equal = lang.variables, [], 0
    text = clauses(seven) | clauses(eight) | clauses(six)
    chapter6 = {c: t for c, t in text.items() if (c.startswith(("6.5.1.5.", "6.5.1.6.")) if version[0] == "1" else c in EXCEPTIONS.get(version, ()))}
    replaced = {f"{'packet ' + m[1] if m[1] else m[2]}": (c, "shall not" in h) for c, (h, _) in chapter6.items()
                if (m := re.search(r"\(Packet Number (\d+)|\(([A-Z]+(?:_[A-Z0-9]+)+)\)|section [\d.]+ \((M_\w+)\)", h))}  # fmt: skip
    # packets
    tables = {("", c, n): r for (c, n), r in sections(seven, "Packet Number").items()}
    tables |= {("6", c, n): r for (c, n), r in sections(six, "Packet Number").items() if c in chapter6}
    for direction, prefix in ((TO_TRAIN, "7.4.2"), (TO_TRACK, "7.4.3")):
        for n, d in lang.packets(direction).items():
            if d.chapter != "7" and not d.clause.startswith("6"):
                continue  # defined in chapter 8 or in another document
            table = tables.get(("6" if d.clause[0] == "6" else "", d.clause, n))
            change = replaced.get(f"packet {n}")
            if table is None:
                problems.append(f"packet {n} {direction}: no table under {d.clause}")
                continue
            if d.clause[0] == "7" and change and direction == TO_TRAIN and chapter6[change[0]][0].count(prefix):
                problems.append(f"packet {n} {direction}: {change[0]} changes it, here {d.clause}")
            want, got = rows(table), [(v, variables[v].bits) for v in flat(d.header + d.body)]
            if want != got:
                problems.append(f"packet {n} {direction}:\n  document {want}\n  here     {got}")
            else:
                equal += 1
            if direction == TO_TRAIN and media(table) != set(d.media):
                problems.append(f"packet {n}: transmitted by {media(table)}, here {d.media}")
    print(f"{equal} packet tables equal")
    # lists of packets
    key = next(k for k in (version, version[0], "") if k in LISTS)
    track, train, optional, common = LISTS[key]
    known = KNOWN.get(version[0], {})
    for clause, direction in ((track, TO_TRAIN), (train, TO_TRACK)):
        if clause:
            listed = {int(m[1]) for line in text[clause][1] if (m := re.match(r"^\s*(\d+)\s{2,}\S", line))}
            here = set(lang.packets(direction)) - (known.get("packets", set()) if direction == TO_TRAIN else set())
            if listed - {255} != here - {255}:
                problems.append(f"list {clause}: only in the document {sorted(listed - here - {255})}, only here {sorted(here - listed - {255})}")
            else:
                print(f"list {clause} equal, {len(here)} packets")
    shared = numbers(text[common][1][1:])
    listed = {}
    for line in text[optional][1][1:]:
        if m := re.match(r"^\s*\D.*?\s{2,}(\d+)\s{2,}(.*)", line):
            listed[int(m[1])] = current = [m[2]]
        elif listed:
            current.append(line)
    for n, words in listed.items():
        want = numbers(words) | (shared if "common optional" in re.sub(r"\s+", " ", " ".join(words)) else set())
        got = set(lang.messages[n].optional) - {p for m, p in known.get("optional", ()) if m == n} if n in lang.messages else set()
        if want != got:
            problems.append(f"optional packets of message {n}: only in the document {sorted(want - got)}, only here {sorted(got - want)}")
    print(f"{len(listed)} messages with optional packets compared")
    # variables
    found, spares = lengths(seven), {}
    for c, (h, t) in text.items():
        m = re.match(r"^([A-Z]+(?:_[A-Z0-9]+)+)\s*(?:\(|Name|$)", h) if c.startswith("7.5") else re.search(r"\(([A-Z]+(?:_[A-Z0-9]+)+)\)", h) if c in chapter6 else None
        if not m or "shall not apply" in h:
            continue
        if c in chapter6 and (n := next((x for line in t if (x := re.match(r"^\s*(\d+) bits?\b", line))), None)):
            found[m[1]] = int(n[1])
            if m[1] not in variables:
                problems.append(f"variable {m[1]}: {c} defines it, not known here")
            elif variables[m[1]].clause != c:
                problems.append(f"variable {m[1]}: {c} changes it, here {variables[m[1]].clause}")
        spares[c, m[1]] = t
    unknown = sorted(n for n in variables if n not in found)
    wrong = sorted(n for n in variables if n in found and found[n] != variables[n].bits)
    print(f"{sum(n in found and found[n] == v.bits for n, v in variables.items())} variable lengths equal")
    if unknown or wrong:
        problems.append(f"variables without a length in the document {unknown}, with another length {wrong}")
    equal = 0
    for name, v in variables.items():
        if v.kind == "enum" and (v.clause, name) in spares:
            want, got = spare(spares[v.clause, name], v.bits), {x for low, high in v.spare for x in range(low, high + 1)}
            if want != got:
                problems.append(f"variable {name}: spare values in {v.clause} {sorted(want)[:20]}, here {sorted(got)[:20]}")
            else:
                equal += 1
    print(f"{equal} enumerations with equal spare values")
    # messages
    equal = 0
    found = {n: (c, r) for (c, n), r in sections(eight, "Message").items()}
    found |= {n: (c, r) for (c, n), r in sections(six, "Message").items() if c in chapter6}
    if missing := set(lang.messages) - set(found) - {38 if version[0] == "1" else -1}:
        problems.append(f"messages without a table in the document: {sorted(missing)}")
    if extra := set(found) - set(lang.messages):
        print("messages of the document that this version does not have:", sorted(extra))
    for n in sorted(found.keys() & lang.messages.keys()):
        clause, table = found[n]
        d = lang.messages[n]
        names = [m[1] for line in table if (m := re.match(r"^\s*\d+\s+([A-Z]+(?:_[A-Z0-9]+)+)", line))]
        packs = {int(x) for line in table for m in re.finditer(r"Packet(?: type|s)? (\d+)((?:\s*(?:,|or|and)\s*(?:Packet )?\d+)*)", line, re.I)
                 for x in re.findall(r"\d+", m[0])}  # fmt: skip
        want = [v for v in d.header + d.body if isinstance(v, str)]
        same = len(names) == len(want) and all(w.startswith(n) for n, w in zip(names, want, strict=True))  # long names are cut in the table
        if not same or clause != d.clause and "," not in d.clause or not packs >= {p for c in d.required for p in c} - {2, 3}:
            problems.append(f"message {n} ({clause}, here {d.clause}):\n  document {names} {packs}\n  here     {want} {d.required}")
        else:
            equal += 1
    print(f"{equal} messages equal")
    for p in problems:
        print("DIFFERENT", p)
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
