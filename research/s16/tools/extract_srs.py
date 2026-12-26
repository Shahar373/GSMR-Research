#!/usr/bin/env python3
"""Rebuild and check the S16 reference from the published SUBSET-026 PDF files. Development tool, not needed at run time.

    python3 research/s16/tools/extract_srs.py --v360 DIR --v400 DIR --write
    python3 research/s16/tools/extract_srs.py --v360 DIR --v400 DIR          (check only)

DIR holds the unpacked PDF files of SUBSET-026-V360 or SUBSET-026-V400 (addresses and digests: standards/catalog.json).
The documents are not part of this repository. Needs pdfplumber.

Two results:

1. reference/variables.json: length, range, resolution and value classes of every variable, read from the tables of
   chapter 7.5 and of the exceptions in chapter 6.5. Descriptions are not copied. For enumerations, up to four words of
   each printed label are kept so that swapped labels can be found.
2. A check of reference/definitions.txt, which was transcribed by hand: variable order, lengths and iteration depth of
   every packet table must agree with the extracted tables.

This tool does not import the decoder under test.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from s16audit import reference  # noqa: E402

HEADING = re.compile(r"^\s*(\d+(?:\.\d+)+)\s+(.*)$", re.M)
SMALL = {"of", "the", "a", "an", "to", "for", "is", "in", "on", "by", "and", "or", "with", "has", "this", "that", "ref", "be", "as", "shall"}


def tables(pdf_path: Path):
    """Yield (text before the table, text since the previous table, rows, page) in reading order."""
    import pdfplumber

    text = new = ""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            low = 0
            for table in page.find_tables():
                _, top, _, bottom = table.bbox
                if top > low:
                    between = "\n" + (page.crop((0, low, page.width, top)).extract_text() or "")
                    text, new = text + between, new + between
                low = max(low, min(bottom, page.height))
                yield text, new, [[(c or "").strip() for c in row] for row in table.extract()], page.page_number
                text, new = text[-3000:] + "\n", ""
            if low < page.height:
                between = "\n" + (page.crop((0, low, page.width, page.height)).extract_text() or "")
                text, new = text + between, new + between


def heading(text: str):
    """The last heading that names a packet or a variable: (clause, 'P'|'V', number or name)."""
    flat = re.sub(r"[ \t]+", " ", text)
    found = None
    for m in re.finditer(r"(?:^|\n)\s*(\d+(?:\.\d+)+)\s+([^\n]*(?:\n(?!\s*\d+\.\d+\.\d)[^\n]*)?)", flat):
        clause, title = m[1], m[2]
        if "shall not apply" in title.replace("\n", " "):
            continue
        p = re.search(r"Packet [Nn]umber (\d+)", title)
        v = re.search(r"\(([A-Z]+_[A-Z0-9_]+)\)", title) or re.match(r"([A-Z]+_[A-Z0-9]+(?:_[A-Z0-9]+)*)\s*(?:\n|$|\()", title)
        if p and (clause.startswith("7.4.") or "table" in title.lower() or "section" in title.lower()):
            found = (clause, "P", int(p[1]))
        elif v and (clause.startswith("7.5.") or clause.startswith("6.5.")):
            found = (clause, "V", v[1])
    return found


def collect(pdf_path: Path):
    packets, variables, active, mode = {}, {}, None, None
    for text, new, rows, page in tables(pdf_path):
        first = {r[0] for r in rows}
        head = heading(text)
        starts_packet = any(c.startswith("Transmitted") for c in first)
        starts_variable = "Length of variable" in first
        if head and (starts_packet or starts_variable or "Name" in first or "Description" in first):
            if head[1] == "P" and (starts_packet or "Description" in first):
                direction = "R" if head[0].startswith("7.4.3") or "7.4.3" in text[text.rfind(head[0]):][:80] else "T"
                active = packets.setdefault((direction, head[2], head[0]), {"page": page, "media": "", "rows": []})
                active["kind"] = "P"
            elif head[1] == "V":
                active = variables.setdefault((head[2], head[0]), {"page": page, "length": "", "special": []})
                active["kind"], mode = "V", "head"
            else:
                active = None
        elif re.search(r"\n\s*\d+(?:\.\d+){2,}\s+(?!Chapter)", new):
            active = None  # a numbered clause ends the table
        if active is None:
            continue
        for row in rows:
            if active["kind"] == "P":
                if row[0].startswith("Transmitted"):
                    active["media"] = next((c for c in row[1:] if c), "")
                elif row[0] != "Description" and len(row) >= 3 and row[-3] not in ("", "Variable"):
                    active["rows"].append(row[-3:])
                elif len(row) == 2 and re.match(r"[A-Z]+_", row[0]):
                    active["rows"].append([*row, ""])
            else:
                if row[0] == "Length of variable":
                    mode = "length"
                elif row[0] in ("Name", "Description"):
                    mode = "head"
                elif row[0].startswith("Special"):
                    mode = "special"
                    active["special"].append(row[1:])
                elif mode == "length":
                    active["length"], active["min"], active["max"], active["resolution"] = (row + [""] * 4)[:4]
                    mode = "after"
                elif mode in ("special", "after"):
                    active["special"].append(row)
    return packets, variables


# ---- packets
def printed_layout(rows):
    out = []
    for name, bits, _ in rows:
        m = re.match(r"([A-Z]+_[A-Z0-9_]+)\s*(?:\(\s*([a-zA-Z_,\s]+)\s*\))?", name.replace("\n", " "))
        if name.replace("\n", " ").startswith("Other data"):
            out.append(("OTHER", None, 0))
        elif m:
            depth = 0 if not m[2] else m[2].count(",") + 1
            size = sum(int(x) for x in re.findall(r"\d+", bits)) if bits else None
            out.append((m[1], size, depth))
    return out


def defined_layout(d, ref, version):
    out = [(n, ref.variable(n, version).bits, 0) for n in d.header]

    def walk(items, depth):
        for i in items:
            if i.kind == "var":
                out.append((i.name, None if i.name == "OTHER" else ref.variable(i.name, version).bits, depth))
            elif i.kind == "group":
                walk(i.body, depth)
            else:
                out.append((i.name, ref.variable(i.name, version).bits, depth))
                walk(i.body, depth + 1)

    walk(d.body, 0)
    return out


def check(ref, editions):
    problems, checked = [], 0
    use = [("V400-6", "6.5.1", "1.1"), ("V360-6", "6.5.1", "1.0"), ("V360-7", "7.4", "2.1"), ("V400-7", "7.4", "3.0"), ("V400-6", "6.5.2", "2.3")]
    for edition, prefix, version in use:
        for (direction, number, clause), t in editions[edition][0].items():
            if not clause.startswith(prefix):
                continue
            wanted = 72 if version == "1.1" and number == 73 else number  # 6.5.1.5.15 renames the packet
            d = ref.packet(direction, wanted, version)
            if d is None:
                problems.append(f"{edition} {clause}: packet {direction}{number} has no definition for {version}")
                continue
            printed, mine = printed_layout(t["rows"]), defined_layout(d, ref, version)
            if edition == "V400-6" and version == "1.1":
                same = {"Q_NVSBTSMPERM": "Q_NVSRBKTRG", "Q_INTEGRITY": "Q_LENGTH"}  # names only, V360 names are used for X = 1
                printed = [(same.get(n, n), b, k) for n, b, k in printed]
            checked += 1
            media = {"BALISE", "LOOP", "RBC", "RIU"} if t["media"] == "Any" else set(re.findall(r"[A-Z]+", t["media"].upper()))
            if t["media"] and media != d.media:  # the row is lost where a table starts at a page break
                problems.append(f"{edition} {clause}: packet {direction}{number} for {version}: printed media {sorted(media)}, defined {sorted(d.media)}")
            if printed != mine:
                problems.append(f"{edition} {clause}: packet {direction}{number} for {version}\n   printed {printed}\n   defined {mine}")
    return checked, problems


# ---- variables
def numbers(token: str, bits: int):
    """The raw values named by the first column of a special-value row: (low, high), a bit pattern, or None."""
    t = re.sub(r"[’'\s]", "", token.replace("–", "-").replace("‐", "-"))
    if re.fullmatch(r"[xX01]+", t) and len(t) == bits and re.search("[xX]", t):
        return "mask", t.lower()
    m = re.fullmatch(r"([0-9A-F]+)(?:-([0-9A-F]+))?", t)
    if not m:
        return None
    low, high = m[1], m[2] or m[1]

    def value(s):
        if bits > 1 and len(s) == bits and set(s) <= {"0", "1"}:
            return int(s, 2)
        if len(s) * 4 == bits and set(s) == {"F"}:
            return int(s, 16)
        return int(s) if s.isdecimal() else None

    a, b = value(low), value(high)
    return None if a is None or b is None or b >= 1 << bits else ("range", a, b)


def keywords(label: str, limit: int = 4):
    words = [w for w in re.findall(r"[A-Za-z0-9.]+", label.split("(ref")[0].replace("’", "")) if w.lower() not in SMALL]
    return [w.lower().rstrip(".") for w in words[:limit]]


def describe(name, clause, t):
    bits = sum(int(x) for x in re.findall(r"\d+", t["length"])) if t["length"] else None
    d = {"clause": clause, "bits": bits, "min": t.get("min", ""), "max": t.get("max", ""), "resolution": t.get("resolution", "").replace("\n", " "),
         "values": [], "notes": []}  # fmt: skip
    labels: list[str] = []
    for row in t["special"]:
        cells = [c.replace("\n", " ") for c in row if c]
        if not cells:
            continue
        found = numbers(cells[0], bits) if bits else None
        label = " ".join(cells[1:])
        if found is None or not label:
            d["notes"].append([cells[0][:24], keywords(label)])
        else:
            state = "spare" if label.lower().startswith("spare") else "not_used" if label.lower().startswith("not used") else "defined"
            labels.append(label)
            d["values"].append([*found, state, [] if state != "defined" else keywords(label) or (["infinity"] if not re.search(r"\w", label) else [label.strip().lower()])])
    alike = []
    for value, label in zip(d["values"], labels, strict=True):  # four words, unless two values of the variable then look alike
        if value[-1] and sum(v[-1] == keywords(label) for v in d["values"]) > 1:
            alike.append((value, keywords(label, 16)))
    for value, words in alike:
        value[-1] = words
    return d


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--v360", type=Path, required=True)
    a.add_argument("--v400", type=Path, required=True)
    a.add_argument("--write", action="store_true")
    args = a.parse_args()
    jobs = {f"{label}-{c}": next(folder.glob(f"*026-{c} *.pdf")) for label, folder in (("V360", args.v360), ("V400", args.v400)) for c in (6, 7)}
    with ProcessPoolExecutor(max_workers=4) as pool:
        editions = dict(zip(jobs, pool.map(collect, jobs.values()), strict=True))
    if args.write:
        out = {k: {} for k in ("V360-7", "V360-6", "V400-7", "V400-6")}
        for key in out:
            for (name, clause), t in editions[key][1].items():
                out[key].setdefault(name, []).append(describe(name, clause, t))
        path = HERE / "reference" / "extracted-variables.json"
        body = ",\n".join(f'"{k}": {{\n' + ",\n".join(f"{json.dumps(n)}: {json.dumps(v, ensure_ascii=False)}" for n, v in sorted(d.items())) + "\n}"
                          for k, d in out.items())  # fmt: skip
        path.write_text("{\n" + body + "\n}\n", encoding="utf-8")
        print("written", path.name, {k: len(v) for k, v in out.items()})
        for k, d in out.items():
            print(k, [n for n, v in d.items() if any(not x["bits"] for x in v)])
    checked, problems = check(reference.load(), editions)
    print(f"{checked} packet tables compared, {len(problems)} differences")
    print("\n".join(problems))
    return bool(problems)


if __name__ == "__main__":
    raise SystemExit(main())
