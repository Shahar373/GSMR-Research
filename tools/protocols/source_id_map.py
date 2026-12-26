"""Map the source identifiers of the foundation catalogue to those of the S3 catalogue.

Both catalogues are only read. No identifier is changed; the map is a third file that points at both.

    python3 tools/protocols/source_id_map.py build     write the map and its Markdown view
    python3 tools/protocols/source_id_map.py check     fail if either file is out of date
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
FOUNDATION = ROOT / "standards/catalog.json"
S3 = ROOT / "research/protocols/source-catalog.json"
MAP_JSON = ROOT / "research/protocols/source-id-map.json"
MAP_MD = ROOT / "research/protocols/source-id-map.md"
FOUNDATION_COMMIT = "a29468d"  # the foundation state that was compared

RELATIONS = {
    "SAME_FILE": "Both catalogues record the same SHA-256. The identifiers are interchangeable.",
    "SAME_EDITION": "Same document and edition by number and version, but at least one side records no hash.",
    "SAME_DOCUMENT": "Same document, but at least one side records no edition. Settle the edition before moving a citation.",
    "OTHER_EDITION": "Same document number, different edition. **Not interchangeable**: compare before moving a citation.",
    "RENUMBERED": "Same specification under its GSM number and its later 3GPP number. **Not interchangeable.**",
}

SPLIT = "Edition 4.0.0 is split into parts; part 3 covers FRMCS only"

# Pairs that the document numbers cannot show.
MANUAL = {
    ("ERA-CCS-APPENDIX-A", "ERA-CCS-TSI-APPENDIX-A"): ("SAME_DOCUMENT", "Same ERA web page"),
    ("EU-2023-1695", "EU-CCS-TSI-2023-1695"): ("SAME_DOCUMENT", "Same legal act; neither side read it"),
    ("EN-50159", "CENELEC-EN-50159"): ("SAME_DOCUMENT", "Same standard; neither side read it"),
    ("SUBSET-037-V2", "UNISIG-SUBSET-037-1-4.0.0"): ("OTHER_EDITION", SPLIT),
    ("SUBSET-037-V2", "UNISIG-SUBSET-037-2-4.0.0"): ("OTHER_EDITION", SPLIT),
}


def document_number(text: str) -> str:
    """'ETSI TS 100 911' and 'TS 100 911' name the same document; so do 'EIRENE FRS' and 'EIRENE FRS (…)'."""
    text = re.sub(r"\(.*?\)", "", text)
    text = re.sub(r"^(ETSI|UIC|MORANE|UNISIG|ITU-T)\s+", "", text)
    return re.sub(r"[\s.]", "", text).upper()


def edition(version: str | None) -> tuple[int, ...] | None:
    """Compare 'V8.4.0' with '8.4.0' and '5.0' with '5'. None when there is no numeric edition."""
    if not version or not re.fullmatch(r"[Vv]?\d+(\.\d+)*", version):
        return None
    parts = [int(p) for p in version.lstrip("Vv").split(".")]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def specification(number: str, equivalent: str | None) -> tuple[int, int] | None:
    """Series and number in the original GSM scheme: 05.08, 45.008 and TS 145 008 all give (5, 8)."""
    etsi = re.fullmatch(r"(?:ETSI )?T[SR] 1([2-5]\d) (\d{3})", number)
    named = re.search(r"\b(\d\d)\.(\d{2,3})\b", equivalent or "")
    if not (etsi or named):
        return None
    series, item = (int(g) for g in (etsi or named).groups())  # type: ignore[union-attr]
    if series > 40:
        return series - 40, item
    return (series - 20, item) if series > 20 else (series, item)


def compare(f: dict[str, Any], s: dict[str, Any]) -> tuple[str, str] | None:
    manual = MANUAL.get((f["id"], s["id"]))
    if manual:
        return manual
    if f["sha256"] and f["sha256"] == s.get("pdf_sha256"):
        return "SAME_FILE", "SHA-256"
    if document_number(f["identifier"]) == document_number(s["number"]):
        ours, theirs = edition(s["version"]), edition(f["version"])
        if ours and ours == theirs:
            return "SAME_EDITION", "Document number and version"
        if not (ours and theirs):
            return "SAME_DOCUMENT", f"{f['version'] or 'no edition recorded'} and {s['version']}"
        return "OTHER_EDITION", f"{f['version'].lstrip('V')} and {s['version']}"
    spec = specification(f["identifier"], f["alternative_identifier"])
    if spec and spec == specification(s["number"], s.get("equivalent")):
        return "RENUMBERED", f"{f['identifier'].removeprefix('ETSI ')} and {s['number']}"
    return None


def build(foundation: list[dict[str, Any]], s3: list[dict[str, Any]]) -> dict[str, Any]:
    links = []
    for f in foundation:
        for s in s3:
            found = compare(f, s)
            if found:
                links.append({"foundation_id": f["id"], "s3_id": s["id"], "relation": found[0], "basis": found[1]})
    rank = list(RELATIONS)
    links.sort(key=lambda x: (rank.index(x["relation"]), x["foundation_id"], x["s3_id"]))
    linked_f, linked_s = {x["foundation_id"] for x in links}, {x["s3_id"] for x in links}
    return {
        "schema": "source-id-map/1",
        "foundation_catalogue": {"path": "standards/catalog.json", "commit": FOUNDATION_COMMIT, "entries": len(foundation)},
        "s3_catalogue": {"path": "research/protocols/source-catalog.json", "entries": len(s3)},
        "relations": RELATIONS,
        "links": links,
        "foundation_only": sorted(f["id"] for f in foundation if f["id"] not in linked_f),
        "s3_only": sorted(s["id"] for s in s3 if s["id"] not in linked_s),
    }


def render(data: dict[str, Any]) -> str:
    links = data["links"]
    out = [
        "# Source identifier map",
        "",
        "Generated by `python3 tools/protocols/source_id_map.py build`. Do not edit. The data is in",
        "[source-id-map.json](source-id-map.json).",
        "",
        f"Left: `standards/catalog.json` of the foundation at `{data['foundation_catalogue']['commit']}` "
        f"({data['foundation_catalogue']['entries']} entries). Right: [the S3 catalogue](source-catalog.md) "
        f"({data['s3_catalogue']['entries']} entries). **No identifier was changed in either.**",
        "",
        "| Relation | Pairs | Meaning |",
        "|---|---|---|",
    ]
    out += [f"| `{r}` | {sum(x['relation'] == r for x in links)} | {text} |" for r, text in data["relations"].items()]
    out += [f"| Only in the foundation | {len(data['foundation_only'])} | No counterpart in S3 |"]
    out += [f"| Only in S3 | {len(data['s3_only'])} | No counterpart in the foundation |", ""]
    out += [
        "One identifier can appear in several pairs, because a catalogue may hold several editions. `RENUMBERED` follows",
        "the numbers only: when a specification was split, as GSM 04.08 was, the other part has to be found by reading.",
        "",
    ]
    for relation in data["relations"]:
        out += [f"## {relation}", "", "| Foundation | S3 | Basis |", "|---|---|---|"]
        out += [f"| `{x['foundation_id']}` | `{x['s3_id']}` | {x['basis']} |" for x in links if x["relation"] == relation]
        out.append("")
    for key, title in (("foundation_only", "Only in the foundation"), ("s3_only", "Only in S3")):
        out += [f"## {title}", "", *(f"- `{i}`" for i in data[key]), ""]
    return "\n".join(out)


def load() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    foundation, s3 = (json.loads(p.read_text(encoding="utf-8")) for p in (FOUNDATION, S3))
    return foundation["entries"], s3["sources"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("cmd", choices=("build", "check"))
    cmd = parser.parse_args(argv).cmd
    data = build(*load())
    stale = 0
    for path, text in ((MAP_JSON, json.dumps(data, indent=1, ensure_ascii=False) + "\n"), (MAP_MD, render(data))):
        if path.exists() and path.read_text(encoding="utf-8") == text:
            continue
        if cmd == "build":
            path.write_text(text, encoding="utf-8")
        else:
            print(f"{path.name}: out of date")
            stale = 1
    counts = {r: sum(x["relation"] == r for x in data["links"]) for r in RELATIONS}
    print(", ".join(f"{k}={v}" for k, v in counts.items()), end=", ")
    print(f"foundation_only={len(data['foundation_only'])}, s3_only={len(data['s3_only'])}")
    return stale


if __name__ == "__main__":
    sys.exit(main())
