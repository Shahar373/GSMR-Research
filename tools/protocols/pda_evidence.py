#!/usr/bin/env python3
"""Quality tooling for the S3 evidence register, source catalogue and documents.

The tool works on documentation only.  It reads JSON, Markdown and plain text
copies of published standards.  It has no network access and no notion of radio
or protocol captures.

Sub-commands
------------
validate            structural and semantic checks of the register and catalogue
docs                check evidence references, relative links and code fences
render              regenerate the Markdown views of the register and catalogue
citations --corpus  check every cited phrase against local text copies of the
                    standards (which are copyrighted and therefore not stored here)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REGISTER = ROOT / "requirements/protocols/evidence.json"
SCHEMA = ROOT / "requirements/protocols/evidence.schema.json"
CATALOG = ROOT / "research/protocols/source-catalog.json"
REGISTER_MD = ROOT / "requirements/protocols/evidence-register.md"
CATALOG_MD = ROOT / "research/protocols/source-catalog.md"
DOC_DIRS = tuple(ROOT / d / "protocols" for d in ("docs", "research", "requirements", "simulations", "tests", "tools"))

READABLE = {"TEXT_HELD", "WEB_PAGE_CONSULTED"}
ACCESS = READABLE | {"CATALOGUE_ONLY", "NOT_OBTAINED"}
MIN_ANCHOR = 20  # characters; a single common word would "verify" almost any clause
RANK = {"low": 0, "medium": 1, "high": 2}
EVIDENCE_ID = re.compile(r"PDA-[A-Z0-9]{2,5}-\d{3}")


# --------------------------------------------------------------------------
# Structural validation: the subset of JSON Schema that the register uses.
# --------------------------------------------------------------------------

_TYPES: dict[str, tuple[type, ...]] = {
    "object": (dict,),
    "array": (list,),
    "string": (str,),
    "null": (type(None),),
    "boolean": (bool,),
}
_KNOWN_KEYWORDS = {
    "$schema", "title", "description", "$defs", "$ref", "type", "const", "enum", "pattern", "minLength",
    "maxLength", "minItems", "items", "required", "properties", "additionalProperties",
}  # fmt: skip


def schema_errors(value: Any, schema: dict[str, Any], root: dict[str, Any], path: str = "$") -> Iterator[str]:
    """Yield violations of ``schema``; refuse schema keywords it does not implement."""
    unknown = schema.keys() - _KNOWN_KEYWORDS
    if unknown:
        raise NotImplementedError(f"schema keyword(s) not implemented: {sorted(unknown)}")
    if "$ref" in schema:
        target: Any = root
        for part in schema["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        yield from schema_errors(value, target, root, path)
        return
    if "const" in schema and value != schema["const"]:
        yield f"{path}: expected {schema['const']!r}"
    if "enum" in schema and value not in schema["enum"]:
        yield f"{path}: {value!r} is not an allowed value"
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not isinstance(value, tuple(t for n in names for t in _TYPES[n])):
            yield f"{path}: expected {' or '.join(names)}"
            return
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            yield f"{path}: shorter than {schema['minLength']} characters"
        if len(value) > schema.get("maxLength", len(value)):
            yield f"{path}: longer than {schema['maxLength']} characters"
        if "pattern" in schema and not re.search(schema["pattern"], value):
            yield f"{path}: {value!r} does not match {schema['pattern']}"
    elif isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            yield f"{path}: fewer than {schema['minItems']} item(s)"
        for i, item in enumerate(value):
            yield from schema_errors(item, schema.get("items", {}), root, f"{path}[{i}]")
    elif isinstance(value, dict):
        props = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in value:
                yield f"{path}: missing field {name!r}"
        for name, item in value.items():
            if name in props:
                yield from schema_errors(item, props[name], root, f"{path}.{name}")
            elif schema.get("additionalProperties") is False:
                yield f"{path}: unexpected field {name!r}"


# --------------------------------------------------------------------------
# Semantic validation
# --------------------------------------------------------------------------


def catalog_errors(catalog: dict[str, Any]) -> Iterator[str]:
    seen: Counter[str] = Counter(s["id"] for s in catalog["sources"])
    yield from (f"{sid}: duplicate source id" for sid, n in seen.items() if n > 1)
    for src in catalog["sources"]:
        sid = src["id"]
        if src["access"] not in ACCESS:
            yield f"{sid}: unknown access level {src['access']!r}"
        if src["access"] == "TEXT_HELD" and not (src.get("corpus_key") and src.get("pdf_sha256") and src["url"]):
            yield f"{sid}: a consulted text needs corpus_key, pdf_sha256 and url"
        if src["access"] == "NOT_OBTAINED" and not src.get("access_note"):
            yield f"{sid}: an unobtained source must say why"


def semantic_errors(register: dict[str, Any], catalog: dict[str, Any]) -> Iterator[str]:
    """Rules that keep the register honest.  Each rule has a test."""
    sources = {s["id"]: s for s in catalog["sources"]}
    entries = {e["id"]: e for e in register["statements"]}
    counts = Counter(e["id"] for e in register["statements"])
    yield from (f"{eid}: duplicate id" for eid, n in counts.items() if n > 1)

    for eid, e in entries.items():
        kind, verdict, method = e["classification"], e["validation"]["status"], e["validation"]["method"]
        cites = e["sources"]
        supporting = [c for c in cites if c["stance"] == "supports"]
        contrary = [c for c in cites if c["stance"] == "contradicts"]

        for c in cites:
            src = sources.get(c["source_id"])
            if src is None:
                yield f"{eid}: unknown source {c['source_id']}"
                continue
            if c["specification_version"] != src["version"]:
                yield f"{eid}: cites version {c['specification_version']}, catalogue has {src['version']}"
            if c["section_verified"] and (src["access"] not in READABLE or not c["section"] or not c["anchor"]):
                yield f"{eid}: a verified section needs a consulted text, a section and an anchor phrase"
            elif c["section_verified"] and len(c["anchor"]) < MIN_ANCHOR:
                yield f"{eid}: anchor {c['anchor']!r} is too short to identify a clause"

        if kind == "VERIFIED_PRIMARY":
            ok = [c for c in supporting if c["section_verified"] and _tier(sources, c) == "primary"]
            if not ok:
                yield f"{eid}: VERIFIED_PRIMARY without a verified primary citation"
        elif kind == "VERIFIED_SECONDARY":
            if not supporting or any(_tier(sources, c) == "primary" and c["section_verified"] for c in supporting):
                yield f"{eid}: VERIFIED_SECONDARY needs support, and none of it verified in a primary text"
        elif kind == "DERIVED":
            if not e["derived_from"]:
                yield f"{eid}: DERIVED must name the statements it is derived from"
        elif kind == "CONFLICTING_SOURCES":
            if not (supporting and contrary):
                yield f"{eid}: CONFLICTING_SOURCES needs both a supporting and a contradicting citation"
            if verdict == "SUPPORTED":
                yield f"{eid}: a conflicted statement cannot be SUPPORTED"
        elif kind in ("UNKNOWN", "HYPOTHESIS"):
            if not e["remaining_questions"]:
                yield f"{eid}: {kind} must state what remains open"
            if verdict in ("SUPPORTED", "NOT_SUPPORTED"):
                yield f"{eid}: {kind} cannot carry the settled verdict {verdict}"

        # Missing information is never evidence of absence.
        if verdict == "NOT_SUPPORTED" and not contrary and not e["derived_from"]:
            yield f"{eid}: NOT_SUPPORTED needs contrary evidence; missing evidence is NOT_ESTABLISHED"
        # A synthetic test says nothing about operational networks.
        if e["subject_level"] == "operational_behaviour" and verdict not in ("NOT_TESTED", "NOT_ESTABLISHED"):
            yield f"{eid}: operational behaviour was not observed, so it must be NOT_TESTED or NOT_ESTABLISHED"
        if method == "synthetic_test" and e["protocol_family"] != "methodology":
            yield f"{eid}: synthetic tests may only support statements about the methodology"

        for parent in e["derived_from"]:
            if parent not in entries:
                yield f"{eid}: derived from unknown statement {parent}"
            elif RANK[e["confidence"]] > RANK[entries[parent]["confidence"]]:
                yield f"{eid}: more confident than its premise {parent}"
    yield from _cycles(entries)


def _tier(sources: dict[str, Any], cite: dict[str, Any]) -> str | None:
    tier: str | None = sources.get(cite["source_id"], {}).get("tier")
    return tier


def _cycles(entries: dict[str, Any]) -> Iterator[str]:
    done: set[str] = set()

    def visit(node: str, trail: tuple[str, ...]) -> Iterator[str]:
        if node in trail:
            yield f"{node}: circular derivation {' -> '.join((*trail, node))}"
        elif node in entries and node not in done:
            for parent in entries[node]["derived_from"]:
                yield from visit(parent, (*trail, node))
            done.add(node)

    for eid in entries:
        yield from visit(eid, ())


# --------------------------------------------------------------------------
# Documents
# --------------------------------------------------------------------------


def markdown_files(dirs: Iterable[Path] = DOC_DIRS) -> list[Path]:
    return sorted(p for d in dirs if d.exists() for p in d.rglob("*.md"))


def doc_errors(files: Iterable[Path], known_ids: set[str], generated: set[Path]) -> Iterator[str]:
    cited: set[str] = set()
    for path in files:
        text = path.read_text(encoding="utf-8")
        if text.count("```") % 2:
            yield f"{path.name}: unbalanced code fence"
        found = set(EVIDENCE_ID.findall(text))
        yield from (f"{path.name}: cites unknown evidence {i}" for i in sorted(found - known_ids))
        if path not in generated:
            cited |= found
        for target in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"```.*?```", "", text, flags=re.S)):
            if not re.match(r"[a-z]+:|#", target) and not (path.parent / target.split("#")[0]).exists():
                yield f"{path.name}: broken link {target}"
    yield from (f"{i}: in the register but cited by no document" for i in sorted(known_ids - cited))


# --------------------------------------------------------------------------
# Citation check against a local corpus
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class CitationResult:
    evidence_id: str
    source_id: str
    section: str | None
    outcome: str  # OK, SECTION_MISMATCH, ANCHOR_MISSING, NO_TEXT


def _flatten(text: str) -> tuple[str, list[tuple[int, str]]]:
    """Collapse white space.  Return the flat text and (offset, line) pairs."""
    flat: list[str] = []
    lines: list[tuple[int, str]] = []
    pos = 0
    for raw in text.splitlines():
        line = " ".join(raw.split())
        if not line or line == "ETSI" or re.search(r"\.{5,}", line):
            continue  # blank lines, page furniture and table-of-contents leaders
        lines.append((pos, line))
        flat.append(line)
        pos += len(line) + 1
    return " ".join(flat), lines


def _heading(section: str) -> re.Pattern[str]:
    title = r"[:\s]" if section.startswith(("Table", "Figure", "Annex")) else r"\.?(?:\s|$)"
    return re.compile(re.escape(section) + title)


def _followers(section: str) -> list[re.Pattern[str]]:
    """Headings that would end ``section``: its next sibling and those of its parents."""
    if not re.fullmatch(r"\d+(\.\d+)*", section):
        return []
    parts = [int(p) for p in section.split(".")]
    out = []
    for depth in range(len(parts), 0, -1):
        nxt = ".".join(map(str, [*parts[: depth - 1], parts[depth - 1] + 1]))
        # A bare chapter number also starts table rows, so demand a title after it.
        tail = r"\s+[A-Z][A-Za-z]{2,}" if depth <= 2 else r"\s"
        out.append(re.compile(re.escape(nxt) + tail))
    return out


def locate(text: str, section: str | None, anchor: str) -> str:
    flat, lines = _flatten(text)
    want = " ".join(anchor.split())
    starts = [m.start() for m in re.finditer(re.escape(want), flat)]
    if not starts:
        return "ANCHOR_MISSING"
    if section is None:
        return "OK"
    heading, followers = _heading(section), _followers(section)
    heads = [o for o, line in lines if heading.match(line)]
    ends = [o for o, line in lines if any(f.match(line) for f in followers)]
    for at in starts:
        before = [h for h in heads if h <= at]
        if before and not any(before[-1] < e <= at for e in ends):
            return "OK"
    return "SECTION_MISMATCH"


def check_citations(register: dict[str, Any], catalog: dict[str, Any], corpus: Path) -> list[CitationResult]:
    sources = {s["id"]: s for s in catalog["sources"]}
    cache: dict[str, str | None] = {}
    results = []
    for e in register["statements"]:
        for c in e["sources"]:
            if not c["section_verified"]:
                continue
            key = sources[c["source_id"]].get("corpus_key", c["source_id"])
            if key not in cache:
                file = corpus / f"{key}.txt"
                cache[key] = file.read_text(encoding="utf-8", errors="replace") if file.is_file() else None
            text = cache[key]
            outcome = "NO_TEXT" if text is None else locate(text, c["section"], c["anchor"])
            results.append(CitationResult(e["id"], c["source_id"], c["section"], outcome))
    return results


# --------------------------------------------------------------------------
# Generated Markdown
# --------------------------------------------------------------------------


def _cell(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def render_register(register: dict[str, Any], catalog: dict[str, Any]) -> str:
    sources = {s["id"]: s for s in catalog["sources"]}
    out = [
        "# Evidence register (generated)",
        "",
        "Generated by `tools/protocols/pda_evidence.py render` from [evidence.json](evidence.json). Do not edit by hand.",
        "The JSON also holds anchor phrases, assumptions and validation notes.",
        "",
    ]
    by_family: dict[str, list[dict[str, Any]]] = {}
    for e in register["statements"]:
        by_family.setdefault(e["protocol_family"], []).append(e)
    for family, items in by_family.items():
        out += [f"## {family}", "", "| ID | Statement | Sources | Class | Verdict | Conf. | Release |"]
        out.append("|---|---|---|---|---|---|---|")
        for e in items:
            refs = [
                f"{sources[c['source_id']]['number']} v{c['specification_version']}"
                + (f" §{c['section']}" if c["section"] else "")
                + (" (contradicts)" if c["stance"] == "contradicts" else "")
                for c in e["sources"]
            ] + ([f"derived: {', '.join(e['derived_from'])}"] if e["derived_from"] else [])
            row = [
                f'<a id="{e["id"].lower()}"></a>{e["id"]}', e["description"], "; ".join(refs) or "none",
                e["classification"], e["validation"]["status"], e["confidence"], ", ".join(e["applicable_release"]),
            ]  # fmt: skip
            out.append("| " + " | ".join(map(_cell, row)) + " |")
        out.append("")
    return "\n".join(out)


def render_catalog(catalog: dict[str, Any], register: dict[str, Any]) -> str:
    used = Counter(c["source_id"] for e in register["statements"] for c in e["sources"])
    out = [
        "# Source catalogue (generated)",
        "",
        "Generated by `tools/protocols/pda_evidence.py render` from [source-catalog.json](source-catalog.json), which also",
        "holds the SHA-256 of every PDF. Do not edit by hand.",
        "",
        f"Retrieved {catalog['retrieved']}. Access levels: **TEXT_HELD** = the document text was available",
        "(not that every page was read; only the clauses cited in the register were checked, and a blank *Cited* means",
        "none were); **WEB_PAGE_CONSULTED**; **CATALOGUE_ONLY** = title, edition and date checked on the publisher's page,",
        "body not read; **NOT_OBTAINED** = known to exist or cited elsewhere, not read.",
        "",
        "| Document | Equivalent | Version | Date | Release | Title | Family | Access | Cited | Notes |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for s in catalog["sources"]:
        name = f"[{s['number']}]({s['url']})" if s["url"] else s["number"]
        notes = [s.get("regulatory_status") or s.get("access_note"), s.get("owner_held")]
        note = "; ".join(n for n in notes if n)
        row = [name, s.get("equivalent", ""), s["version"], s["published"] or "", s["release"], s["title"],
               s["family"], s["access"], used[s["id"]] or "", note]  # fmt: skip
        out.append("| " + " | ".join(map(_cell, row)) + " |")
    return "\n".join([*out, ""])


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------


def load() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    register, catalog, schema = (json.loads(p.read_text(encoding="utf-8")) for p in (REGISTER, CATALOG, SCHEMA))
    return register, catalog, schema


def _report(errors: list[str], what: str) -> int:
    for err in errors:
        print(err)
    print(f"{what}: {len(errors)} problem(s)")
    return 1 if errors else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("docs")
    render = sub.add_parser("render")
    render.add_argument("--check", action="store_true", help="fail if the generated files are out of date")
    cit = sub.add_parser("citations")
    cit.add_argument("--corpus", type=Path, required=True, help="directory with <corpus_key>.txt (pdftotext -layout)")
    args = parser.parse_args(argv)
    register, catalog, schema = load()

    if args.cmd == "validate":
        errors = list(schema_errors(register, schema, schema))
        errors = errors or [*catalog_errors(catalog), *semantic_errors(register, catalog)]
        return _report(errors, f"{len(register['statements'])} statements, {len(catalog['sources'])} sources")
    if args.cmd == "docs":
        files = markdown_files()
        ids = {e["id"] for e in register["statements"]}
        return _report(list(doc_errors(files, ids, {REGISTER_MD})), f"{len(files)} documents")
    if args.cmd == "render":
        stale = []
        views = {REGISTER_MD: render_register(register, catalog), CATALOG_MD: render_catalog(catalog, register)}
        for path, text in views.items():
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(f"{path.name}: out of date")
                if not args.check:
                    path.write_text(text, encoding="utf-8")
        return _report(stale, "generated files") if args.check else 0

    results = check_citations(register, catalog, args.corpus)
    for r in results:
        if r.outcome != "OK":
            print(f"{r.outcome:17} {r.evidence_id} {r.source_id} §{r.section}")
    totals = Counter(r.outcome for r in results)
    print(f"{len(results)} citations: " + ", ".join(f"{k}={v}" for k, v in sorted(totals.items())))
    return 0 if set(totals) <= {"OK"} else 1


if __name__ == "__main__":
    sys.exit(main())
