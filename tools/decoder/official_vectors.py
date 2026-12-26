#!/usr/bin/env python3
"""Turn the ERTMS test sequences of SUBSET-076-6-3 into fixtures and compare the decoder with them.

    official_vectors.py convert external/etcs-vectors --edition 3.2.0 FILE.zip...
    official_vectors.py convert external/etcs-vectors-400 --edition 4.0.0 FILE.zip...
    official_vectors.py convert external/etcs-vectors-233 --edition 2.3.3 FOLDER
    official_vectors.py verify external/etcs-vectors [--report FILE]
    official_vectors.py excerpt external/etcs-vectors decoder/fixtures/subset-076-6-3-excerpt.json

The archives come from the European Union Agency for Railways; docs/protocol-decoder/validation-report.md lists names and
digests. Edition 3.2.0 consists of databases (needs the package access-parser), edition 4.0.0 of PDF files (needs pdftotext),
edition 2.3.3 of protected databases, which are not read, and Word files with the same tables (unpack the inner archives
into one folder; needs LibreOffice). ``convert`` concatenates the published rows (name, length, value) and does not import the packet definitions,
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

from railproto.etcs.coverage import observed_outcomes, observed_parts  # noqa: E402
from railproto.etcs.languages import for_version  # noqa: E402
from sequence_text import messages, text_of  # noqa: E402

from railproto.fixtures import FIXTURE_SCHEMA, Row, assemble, decode_fixture, differences, load_file  # noqa: E402

SUFFIX = {"2.3.3": ".doc", "3.2.0": ".mdb", "4.0.0": ".pdf"}
KINDS = {0: "BALISE", 1: "LOOP", 2: "RADIO"}
PUBLISHER = "European Union Agency for Railways"
DOCUMENTS = {e: {"document": f"SUBSET-076-6-3-V{e.replace('.', '')}", "edition": e, "publisher": PUBLISHER} for e in ("2.3.3", "3.2.0", "4.0.0")}
INVARIANT = (32, 38, 39, 154, 155, 156)  # the same in every version [SUBSET-026-V360, 8.5]; 38 in issue 2.3.0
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
    if re.fullmatch(name + r"[_x\d]*\s*d?", s, re.I):
        return 0, f"{name} is the placeholder {s}; 0 inserted"
    if name == "X_TEXT" and not s:
        return ord(" "), "X_TEXT is an empty cell; read as a space"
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


def vector(name: str, kind: str, version: str, source: dict, rows: list[Row], packets: dict, adapted: list[str]) -> dict:
    contradictions = contradiction(packets, rows, kind)
    data, length = assemble(rows)
    if kind == "RADIO" and length % 8:
        adapted.append(f"{-length % 8} padding bits added [SUBSET-026-V360, 8.4.4.5]")
        length = len(data) * 8
    return {"id": name, "kind": kind, "system_version": version, "bit_length": length, "hex": data.hex(),
            "source": source | ({"contradictions": contradictions} if contradictions else {}),
            "adapted": adapted, "rows": [[r.name, r.bits, r.raw] for r in rows]}  # fmt: skip


def read_document(text: str, name: str, edition: str, digest: str) -> dict:
    """Convert the text of one printed sequence. It does not print the version of a radio session.

    The version is the lower one of what the RBC states in message 32 and the highest version with the same X that the
    train lists in packet 2 of message 159. A train without packet 2 supports the version in the file name (edition
    4.0.0) or 1.0 (edition 2.3.3).
    """
    train = next((f"{v[0]}.{v[1]}" for v in re.findall(r"_SV(\d\d)$", name)), "1.0")
    vectors, unusable, track, supported = [], [], {}, []

    def session(unit: str) -> str:
        rbc = track.get(unit, train)
        return min(rbc, max((v for v in supported if v[0] == rbc[0]), default=train))

    for order, m in enumerate(messages(text)):
        if not m.kind:
            continue
        rows, adapted, packets, start = [], [], defaultdict(list), None
        try:
            for k, (var, bits, printed) in enumerate(m.rows):
                raw, remark = parse_value(var, bits, printed)
                if raw >> bits:
                    raise RowError(f"{var}: {printed!r} does not fit {bits} bits")
                rows.append(Row(var, bits, raw))
                start = (k, raw) if var == "NID_PACKET" else start
                packets[start].append(rows[-1])
                adapted += [remark] if remark else []
        except RowError as e:
            unusable.append({"step": m.step, "order": order, "reason": str(e)})
            continue
        if m.kind == "RADIO" and rows[0] == Row("NID_MESSAGE", 8, 32):
            raw = next((r.raw for r in rows if r.name == "M_VERSION"), None)
            track[m.unit] = f"{raw >> 4}.{raw & 15}" if raw is not None else train
        invariant = m.kind == "RADIO" and rows[0].raw in INVARIANT
        if m.kind == "RADIO" and rows[0].raw == 159 and Row("NID_PACKET", 8, 2) in rows:
            supported = [f"{r.raw >> 4}.{r.raw & 15}" for r in rows if r.name == "M_VERSION"]
        stated = next((f"{r.raw >> 4}.{r.raw & 15}" for r in rows if r.name == "M_VERSION"), train)
        version = stated if m.kind != "RADIO" else train if invariant else session(m.unit)
        source = {"step": m.step, "message": order}
        if m.kind == "RADIO" and not invariant and m.unit not in track:
            source["session"] = "version of the train; no message 32 before this one"
        vectors.append(vector(f"{name}#{m.step}.{order}", m.kind, version, source, rows, packets, adapted))
    return {"id": name, "schema": FIXTURE_SCHEMA, "unusable": unusable, "vectors": vectors,
            "defaults": {"origin": "OFFICIAL_VECTOR", "plaintext": True, "authorisation": AUTHORISATION,
                         "source": DOCUMENTS[edition] | {"file": name, "sha256": digest}}}  # fmt: skip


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
    found: dict[tuple, dict] = defaultdict(lambda: {"head": [], "body": [], "type": None, "language": set()})
    for part, table in (("head", head), ("body", body)):
        for i, var in enumerate(table["Var_Name"]):
            m = found[table["TCSOrder"][i], table["MessageOrder"][i]]
            packet = (table["Pac_Row"][i], table["Pac_ID"][i]) if part == "body" else None
            m[part].append((table["Var_Row"][i], var, table["Var_Len"][i], table["Var_Value"][i], packet))
            m["language"].add(table["Var_Language"][i])
            if part == "head":
                m["type"] = table["MessageType"][i]
    vectors, unusable = [], []
    for (step, order), m in sorted(found.items()):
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
        if len(m["language"]) != 1:
            unusable.append({"step": step, "order": order, "reason": f"rows with several languages: {sorted(m['language'])}"})
            continue
        language = int(next(iter(m["language"])), 2)
        vectors.append(vector(f"{name}#{step}.{order}", kind, f"{language >> 4}.{language & 15}", {"step": step, "message": order}, rows, packets, adapted))
    return {"id": name, "schema": FIXTURE_SCHEMA, "unusable": unusable, "srs": info["VersionSRS"][0], "vectors": vectors,
            "defaults": {"origin": "OFFICIAL_VECTOR", "plaintext": True, "authorisation": AUTHORISATION,
                         "source": DOCUMENTS["3.2.0"] | {"file": f"{name}.mdb", "sha256": hashlib.sha256(data).hexdigest()}}}  # fmt: skip


def files(archive: str, suffix: str):
    """Files with this suffix in a folder, a ZIP file, or ZIP files inside one."""
    if Path(archive).is_dir():
        for p in sorted(Path(archive).rglob("*" + suffix)):
            yield p.read_bytes(), p.stem
        return
    with zipfile.ZipFile(archive) as outer:
        for n in outer.namelist():
            if n.lower().endswith(suffix):
                yield outer.read(n), Path(n.replace("\\", "/")).stem
            elif n.lower().endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(outer.read(n))) as z:
                    for k in z.namelist():
                        if k.lower().endswith(suffix):
                            yield z.read(k), Path(k.replace("\\", "/")).stem


def convert_file(job: tuple[bytes, str, str, str]) -> dict:
    data, name, edition, out = job
    if edition == "3.2.0":
        doc = read_database(data, name)
    else:
        doc = read_document(text_of(data, SUFFIX[edition]), name, edition, hashlib.sha256(data).hexdigest())
    if "vectors" in doc:
        (Path(out) / f"{name}.json").write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    return {"id": name, "messages": len(doc.get("vectors", ())), "unusable": doc.get("unusable", []), "skipped": doc.get("skipped", "")}


def convert(out: Path, edition: str, archives: list[str]) -> int:
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with ProcessPoolExecutor() as pool:
        for a in archives:  # one archive at a time, they are large
            rows += pool.map(convert_file, ((data, name, edition, str(out)) for data, name in files(a, SUFFIX[edition])))
    (out / "_conversion.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(f"{len(rows)} sequences, {sum(bool(r['skipped']) for r in rows)} not readable, {sum(r['messages'] for r in rows)} messages, "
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
    if not differences(r, f.rows) and not r.unsupported:
        out |= {(r.system_version, *x) for x in observed_parts(r) | observed_outcomes(r)}
        variables = for_version(r.system_version).variables
        # and every special value or enumeration entry of the variables
        out |= {(x.name, x.raw) for x in r.leaves() if x.raw is not None and x.valid and x.raw in variables[x.name].values}
        out |= {(x.name, x.raw) for x in r.leaves() if x.name == "NC_TRAIN" and x.valid}
    return out


def features_of_file(path: Path) -> list[tuple]:
    return [(f.id, len(f.data), f.data.hex(), features(f, decode_fixture(f))) for f in load_file(path)
            if not any("empty cell" in a for a in f.adapted)]  # fmt: skip


def excerpt(folder: Path, out: Path) -> int:
    """Choose few vectors that together show everything the whole collection shows (greedy cover, deterministic).

    Vectors that ``out`` already holds stay in it.
    """
    with ProcessPoolExecutor() as pool:
        rows = [r for part in pool.map(features_of_file, sequences(folder), chunksize=8) for r in part]
    chosen = [v["id"] for v in json.loads(out.read_text(encoding="utf-8"))["vectors"]] if out.exists() else []
    missing = set().union(*(r[3] for r in rows)) - set().union(*(r[3] for r in rows if r[0] in set(chosen)))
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
    edition = doc["defaults"]["source"]["edition"]
    head = {"schema": FIXTURE_SCHEMA, "acknowledgement": f"Source: European Union Agency for Railways, ERTMS test sequences SUBSET-076-6-3 version {edition}. "
            "Reproduced in part under the general permission of the Agency (reproduction is authorised, provided the source is acknowledged). "
            "The rows are unchanged; the octets are their concatenation. Listed under 'adapted' is everything that was added.",
            "defaults": {"origin": "OFFICIAL_VECTOR", "plaintext": True, "authorisation": AUTHORISATION, "source": DOCUMENTS[edition]}}  # fmt: skip
    lines = ",\n".join(json.dumps(v, separators=(",", ":")) for v in vectors)
    out.write_text(json.dumps(head, indent=1)[:-2] + ',\n "vectors": [\n' + lines + "\n]}\n", encoding="utf-8")
    print(f"{len(vectors)} of {len(rows)} vectors, {out.stat().st_size} bytes")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("convert")
    c.add_argument("folder", type=Path)
    c.add_argument("--edition", choices=SUFFIX, required=True)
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
    return convert(a.folder, a.edition, a.archives) if a.command == "convert" else verify(a.folder, a.report)


if __name__ == "__main__":
    sys.exit(main())
