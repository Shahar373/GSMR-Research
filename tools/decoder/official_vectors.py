#!/usr/bin/env python3
"""Turn the ERTMS test sequences of SUBSET-076-6-3 into fixtures and compare the decoder with them.

    official_vectors.py convert external/etcs-vectors FILE.zip...   needs the package access-parser
    official_vectors.py verify external/etcs-vectors [--report FILE]
    official_vectors.py excerpt external/etcs-vectors decoder/fixtures/subset-076-6-3-excerpt.json

The archives come from the European Union Agency for Railways; docs/protocol-decoder/validation-report.md lists names and
digests. ``convert`` concatenates the published rows (name, length, value) and does not import the packet definitions,
so the expected values and the decoder have independent sources.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import logging
import re
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "decoder"))

from railproto.etcs import schema  # noqa: E402
from railproto.etcs.coverage import observed_parts  # noqa: E402
from railproto.fixtures import FIXTURE_SCHEMA, Row, assemble, decode_fixture, differences, load_file  # noqa: E402

KINDS = {0: "BALISE", 1: "LOOP", 2: "RADIO"}
DOCUMENT = {"document": "SUBSET-076-6-3-V320", "edition": "3.2.0", "publisher": "European Union Agency for Railways"}
AUTHORISATION = "published conformance test data, plaintext, used offline"


class RowError(ValueError):
    pass


def parse_value(name: str, bits: int, text: str | None) -> tuple[int, str]:
    """Raw value of a published row, and a remark if the text had to be interpreted."""
    if text is None:
        raise RowError(f"{name}: no value")
    if name == "X_TEXT" and len(text) == 1:
        return ord(text), ""  # the characters are given literally, digits and spaces included
    s = text.strip()
    if m := re.fullmatch(r"([01 ]+?)\s*b", s):
        digits = m[1].replace(" ", "")
        return int(digits, 2), "" if len(digits) == bits else f"{name} is printed with {len(digits)} binary digits for {bits} bits"
    if m := re.fullmatch(r"(\d+)\s*d", s):
        return int(m[1]), ""
    if m := re.fullmatch(r"([0-9A-Fa-f ]+?)\s*(h|bcd)", s):
        return int(m[1].replace(" ", ""), 16), ""
    if bits == 64 and re.fullmatch(r"[0-9A-F]{16}", s):
        return int(s, 16), f"{name} has no base; read as 16 BCD digits"
    if s.isdecimal():
        return int(s), ""
    if re.fullmatch(r"t_train_\d+", s, re.I):
        return 0, f"{name} is the placeholder {s}; 0 inserted"
    raise RowError(f"{name}: {text!r}")


def contradiction(packets: dict, rows: list[Row], kind: str) -> list[str]:
    """Compare the published length fields with the published rows. The decoder is not involved."""
    out = []
    for key, part in packets.items():
        stated = next((r.raw for r in part if r.name == "L_PACKET"), None)
        if key and stated is not None and stated != sum(r.bits for r in part):
            out.append(f"packet {key[1]}: L_PACKET {stated}, rows have {sum(r.bits for r in part)} bits")
    stated = next((r.raw for r in rows if r.name == "L_MESSAGE"), None)
    octets = (sum(r.bits for r in rows) + 7) // 8
    if kind == "RADIO" and stated != octets:
        out.append(f"L_MESSAGE {stated}, rows have {octets} octets")
    return out


def read_database(data: bytes, name: str) -> dict:
    """Convert one database. Every message becomes a fixture; unusable ones are counted with their reason."""
    from access_parser import AccessParser

    logging.disable(logging.CRITICAL)
    with tempfile.NamedTemporaryFile(suffix=".mdb") as tmp:
        tmp.write(data)
        tmp.flush()
        try:
            db = AccessParser(tmp.name)
        except KeyError:
            return {"id": name, "skipped": "database pages are encrypted; not read"}
        head, body, info = (db.parse_table(t) for t in ("TSW_MessageHeader", "TSW_MessageBody", "TSW_TestSequence"))
    messages: dict[tuple, dict] = defaultdict(lambda: {"head": [], "body": [], "type": None, "language": set()})
    for part, table in (("head", head), ("body", body)):
        for i, var in enumerate(table["Var_Name"]):
            m = messages[table["TCSOrder"][i], table["MessageOrder"][i]]
            packet = (table["Pac_Row"][i], table["Pac_ID"][i]) if part == "body" else None
            m[part].append((table["Var_Row"][i], var, table["Var_Len"][i], table["Var_Value"][i], packet))
            m["language"].add(table["Var_Language"][i])
            if part == "head":
                m["type"] = table["MessageType"][i]
    vectors, unusable = [], []
    for (step, order), m in sorted(messages.items()):
        rows, adapted, packets = [], [], defaultdict(list)
        try:
            for _, var, bits, text, packet in sorted(m["head"], key=lambda r: r[0]) + sorted(m["body"], key=lambda r: r[0]):
                raw, remark = parse_value(var, bits, text)
                if raw >> bits:
                    raise RowError(f"{var}: {text!r} does not fit {bits} bits")
                rows.append(Row(var, bits, raw))
                packets[packet].append(rows[-1])
                adapted += [remark] if remark else []
            kind = KINDS[m["type"]]
        except (RowError, KeyError) as e:
            unusable.append({"step": step, "order": order, "reason": str(e)})
            continue
        contradictions = contradiction(packets, rows, kind)
        if len(m["language"]) != 1:
            unusable.append({"step": step, "order": order, "reason": f"rows with several languages: {sorted(m['language'])}"})
            continue
        language = int(next(iter(m["language"])), 2)
        data, length = assemble(rows)
        if kind == "RADIO" and length % 8:
            adapted.append(f"{-length % 8} padding bits added [SUBSET-026-V360, 8.4.4.5]")
            length = len(data) * 8
        vectors.append({"id": f"{name}#{step}.{order}", "kind": kind, "system_version": f"{language >> 4}.{language & 15}", "bit_length": length, "hex": data.hex(),
                        "source": {"step": step, "message": order} | ({"contradictions": contradictions} if contradictions else {}),
                        "adapted": adapted, "rows": [[r.name, r.bits, r.raw] for r in rows]})  # fmt: skip
    return {"id": name, "schema": FIXTURE_SCHEMA, "unusable": unusable, "srs": info["VersionSRS"][0], "vectors": vectors,
            "defaults": {"origin": "OFFICIAL_VECTOR", "plaintext": True, "authorisation": AUTHORISATION,
                         "source": DOCUMENT | {"file": f"{name}.mdb", "sha256": hashlib.sha256(data).hexdigest()}}}  # fmt: skip


def databases(archive: str):
    with zipfile.ZipFile(archive) as outer:
        for inner in outer.namelist():
            if inner.lower().endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(outer.read(inner))) as z:
                    for n in z.namelist():
                        if n.lower().endswith(".mdb"):
                            yield z.read(n), Path(n.replace("\\", "/")).stem


def convert_archive(job: tuple[str, str]) -> list[dict]:
    archive, out = job
    summary = []
    for data, name in databases(archive):
        doc = read_database(data, name)
        if "vectors" in doc:
            (Path(out) / f"{name}.json").write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
        summary.append({"id": name, "messages": len(doc.get("vectors", ())), "unusable": doc.get("unusable", []), "skipped": doc.get("skipped", "")})
    return summary


def convert(out: Path, archives: list[str]) -> int:
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as pool:
        rows = [r for part in pool.map(convert_archive, [(a, str(out)) for a in archives]) for r in part]
    (out / "_conversion.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(f"{len(rows)} databases, {sum(bool(r['skipped']) for r in rows)} not readable, {sum(r['messages'] for r in rows)} messages, "
          f"{sum(len(r['unusable']) for r in rows)} unusable messages")  # fmt: skip
    return 0


def sequences(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("*.json") if not p.name.startswith("_"))


def check_file(path: Path) -> list[dict]:
    out = []
    for f in load_file(path):
        r = decode_fixture(f)
        covered = sum(x.bit_length for x in r.leaves())
        out.append({"id": f.id, "kind": f.kind, "version": r.system_version, "verdict": str(r.verdict), "rows": len(f.rows), "title": r.title,
                    "adapted": list(f.adapted), "contradictions": f.source.get("contradictions", []), "differences": [] if r.unsupported else differences(r, f.rows),
                    "issues": sorted({f"{i.severity} {i.code}" for i in r.issues}), "details": [f"{i.code}: {i.detail}" for i in r.issues],
                    "tiled": covered == r.bit_length, "bytes": f.data.hex(),
                    "parts": sorted(observed_parts(r))})  # fmt: skip
    return out


def verify(folder: Path, report: str | None) -> int:
    with ProcessPoolExecutor() as pool:
        rows = [r for part in pool.map(check_file, sequences(folder), chunksize=8) for r in part]
    if not rows:
        print(f"no vectors in {folder}", file=sys.stderr)
        return 2
    equal = [r for r in rows if not r["differences"] and r["verdict"] != "UNSUPPORTED"]
    print(f"{len(rows)} messages, {len({(r['kind'], r['bytes']) for r in rows})} distinct; {len(equal)} decoded with every row equal "
          f"({sum(r['rows'] for r in equal)} variables)")  # fmt: skip
    print("verdicts:", dict(Counter((r["kind"], r["verdict"]) for r in rows)))
    print("versions:", dict(Counter(r["version"] for r in rows)))
    print("messages with issues:", dict(Counter(i for r in rows for i in r["issues"])))
    print("not tiled:", sum(not r["tiled"] for r in rows))
    for r in [r for r in rows if r["differences"]][:10]:
        print("DIFFERENT", r["id"], r["title"], r["differences"], r["details"][:3])
    if report:
        for r in rows:
            r["sha256"] = hashlib.sha256(bytes.fromhex(r.pop("bytes"))).hexdigest()
        Path(report).write_text(json.dumps(rows, indent=1), encoding="utf-8")
    return 0


def features(f, r) -> set:
    """What a vector can demonstrate: parts of the definitions, or the reaction to a fault, version or length."""
    out = {(f.kind, r.system_version, str(r.verdict))} | {(str(i.severity), i.code, f.kind) for i in r.issues}
    if not differences(r, f.rows):
        out |= observed_parts(r)
        # and every special value or enumeration entry of the variables
        out |= {(x.name, x.raw) for x in r.leaves() if x.raw is not None and x.valid and x.raw in schema.variables()[x.name].values}
        out |= {(x.name, x.raw) for x in r.leaves() if x.name == "NC_TRAIN" and x.valid}
    return out


def features_of_file(path: Path) -> list[tuple]:
    return [(f.id, len(f.data), f.data.hex(), features(f, decode_fixture(f))) for f in load_file(path) if not f.adapted or
            all("padding" in a for a in f.adapted)]  # fmt: skip


def excerpt(folder: Path, out: Path) -> int:
    """Choose few vectors that together show everything the whole collection shows (greedy cover, deterministic)."""
    with ProcessPoolExecutor() as pool:
        rows = [r for part in pool.map(features_of_file, sequences(folder), chunksize=8) for r in part]
    missing, chosen = set().union(*(r[3] for r in rows)), []
    while missing:
        best = max(rows, key=lambda r: (len(r[3] & missing) / (r[1] + 60), r[0]))
        chosen.append(best[0])
        missing -= best[3]
    docs = {n: json.loads((folder / f"{n}.json").read_text(encoding="utf-8")) for n in {c.split("#")[0] for c in chosen}}
    vectors = []
    for c in sorted(chosen):
        doc = docs[c.split("#")[0]]
        v = next(v for v in doc["vectors"] if v["id"] == c)
        v["source"] = {k: doc["defaults"]["source"][k] for k in ("file", "sha256")} | v["source"]
        vectors.append(v)
    head = {"schema": FIXTURE_SCHEMA, "acknowledgement": "Source: European Union Agency for Railways, ERTMS test sequences SUBSET-076-6-3 version 3.2.0. "
            "Reproduced in part under the general permission of the Agency (reproduction is authorised, provided the source is acknowledged). "
            "The rows are unchanged; the octets are their concatenation. Listed under 'adapted' is everything that was added.",
            "defaults": {"origin": "OFFICIAL_VECTOR", "plaintext": True, "authorisation": AUTHORISATION, "source": DOCUMENT}}  # fmt: skip
    lines = ",\n".join(json.dumps(v, separators=(",", ":")) for v in vectors)
    out.write_text(json.dumps(head, indent=1)[:-2] + ',\n "vectors": [\n' + lines + "\n]}\n", encoding="utf-8")
    print(f"{len(vectors)} of {len(rows)} vectors, {out.stat().st_size} bytes")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("convert")
    c.add_argument("folder", type=Path)
    c.add_argument("archives", nargs="+")
    v = sub.add_parser("verify")
    v.add_argument("folder", type=Path)
    v.add_argument("--report")
    e = sub.add_parser("excerpt")
    e.add_argument("folder", type=Path)
    e.add_argument("out", type=Path)
    a = p.parse_args()
    if a.command == "excerpt":
        return excerpt(a.folder, a.out)
    return convert(a.folder, a.archives) if a.command == "convert" else verify(a.folder, a.report)


if __name__ == "__main__":
    sys.exit(main())
