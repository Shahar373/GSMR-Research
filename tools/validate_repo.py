#!/usr/bin/env python3
"""Offline consistency checks for the research repository.

Usage: python3 tools/validate_repo.py
Exit code 0 when no problem is found.
"""
import csv
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).parent))
import build_cr_table  # noqa: E402
import build_traceability  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = {"VERIFIED_PRIMARY", "VERIFIED_SECONDARY", "DERIVED", "HYPOTHESIS", "UNKNOWN", "CONFLICTING_SOURCES", "NOT_APPLICABLE"}
REVIEW = {"TARGETED", "RETRIEVED", "IDENTIFIED"}
CLASSES = {"NORMATIVE", "NORMATIVE_MI", "OPTIONAL", "INFORMATIVE", "INFORMATIVE_OPTION_SELECTION", "REGULATORY", "HISTORICAL_FACT"}
ORIGINS = {"GSM_INHERITED", "ASCI", "RAILWAY_SPECIFIC", "FRMCS"}
FORBIDDEN = {".pdf", ".doc", ".docx", ".zip", ".iq", ".cfile", ".wav", ".pcap", ".pcapng", ".key", ".pem"}


def tracked_files():
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [ROOT / p for p in out.stdout.splitlines() if (ROOT / p).exists()]


def slug(heading):
    h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading).strip().lower()
    h = re.sub(r"[^\w\- ]", "", h)
    return h.replace(" ", "-")


def strip_code(text):
    text = re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)
    return re.sub(r"`[^`\n]*`", "", text)


def anchors(path):
    seen, out = {}, set()
    for h in re.findall(r"^#{1,6} +(.+?) *$", re.sub(r"^```.*?^```", "", path.read_text(encoding="utf-8"), flags=re.S | re.M), re.M):
        s = slug(h)
        n = seen.get(s, 0)
        seen[s] = n + 1
        out.add(s if n == 0 else f"{s}-{n}")
    return out


def check_links(md, problems):
    for f in md:
        for target in re.findall(r"\]\(([^)\s]+)\)", strip_code(f.read_text(encoding="utf-8"))):
            if re.match(r"[a-z]+:", target):
                continue
            path, _, frag = target.partition("#")
            dest = (f.parent / unquote(path)).resolve() if path else f
            if not dest.exists():
                problems.append(f"{f.relative_to(ROOT)}: broken link {target}")
            elif frag and dest.suffix == ".md" and unquote(frag) not in anchors(dest):
                problems.append(f"{f.relative_to(ROOT)}: missing anchor {target}")


def check_catalog(problems):
    entries = json.loads((ROOT / "standards/catalog.json").read_text(encoding="utf-8"))["entries"]
    ids = [e["id"] for e in entries]
    problems += [f"catalog: duplicate id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    known = set(ids)
    for e in entries:
        if e["review_level"] not in REVIEW:
            problems.append(f"catalog {e['id']}: bad review_level")
        if not re.match(r"https?://", e["source_url"] or ""):
            problems.append(f"catalog {e['id']}: no source URL")
        if e["review_level"] == "TARGETED" and not e["reviewed_clauses"]:
            problems.append(f"catalog {e['id']}: TARGETED without reviewed clauses")
        if e["review_level"] == "IDENTIFIED" and e["retrieved"]:
            problems.append(f"catalog {e['id']}: IDENTIFIED but marked retrieved")
        # a dependency is a catalogue id, or the plain name (with spaces) of a document outside the catalogue
        problems += [f"catalog {e['id']}: unknown dependency {d}" for d in e["dependencies"] if d not in known and " " not in d]
    return {e["id"]: e for e in entries}


def check_requirements(catalog, questions, problems):
    reqs = json.loads((ROOT / "standards/requirements.json").read_text(encoding="utf-8"))["requirements"]
    ids = [r["id"] for r in reqs]
    problems += [f"requirements: duplicate id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for r in reqs:
        w = r["id"]
        if not re.fullmatch(r"REQ-[A-Z]{3}-\d{3}", w):
            problems.append(f"{w}: malformed id")
        if r["specification"] not in catalog:
            problems.append(f"{w}: specification {r['specification']} not in catalogue")
        elif r["research_status"] == "VERIFIED_PRIMARY" and catalog[r["specification"]]["review_level"] != "TARGETED":
            problems.append(f"{w}: VERIFIED_PRIMARY but {r['specification']} was not reviewed")
        for field, allowed in (("research_status", EVIDENCE), ("classification", CLASSES), ("origin", ORIGINS)):
            if r[field] not in allowed:
                problems.append(f"{w}: bad {field} {r[field]}")
        if r["section_verified"] != bool(r["section"]):
            problems.append(f"{w}: section_verified does not match section")
        for ev in r["evidence"].split(";"):
            name, _, test = ev.strip().partition("::")
            p = ROOT / name
            if not p.exists():
                problems.append(f"{w}: evidence {name} missing")
            elif test and f"def {test}(" not in p.read_text(encoding="utf-8"):
                problems.append(f"{w}: test {test} missing")
        problems += [f"{w}: unknown question {q}" for q in r["open_questions"] if q not in questions]
    rows = list(csv.DictReader(build_traceability.OUT.open(encoding="utf-8")))
    if build_traceability.OUT.read_text(encoding="utf-8") != build_traceability.render() or len(rows) != len(reqs):
        problems.append("traceability.csv is stale: run tools/build_traceability.py")
    return set(ids)


CR_LISTING = {"LISTED", "LISTED_OPTIONAL", "NOT_LISTED"}
CR_VERIFICATION = {"COVER_READ", "HISTORY_ONLY"}
MAP_RELATION = {"IDENTICAL_FILE", "DIFFERENT_EDITION", "ONLY_S1", "ONLY_S3", "OBTAINED_AFTER_S3", "OBTAINED_BY_S1", "WEB_PAGE"}


def check_change_requests(catalog, problems):
    before = len(problems)
    crs = build_cr_table.load()["change_requests"]
    ids = [r["id"] for r in crs]
    problems += [f"change requests: duplicate id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for r in crs:
        w = f"change request {r['id']}"
        problems += [f"{w}: {f} is empty" for f in ("baseline_edition", "release", "title", "approval", "normative", "source") if not r[f]]
        if r["listing"] not in CR_LISTING or r["baseline_status"] not in {"IN_BASELINE", "NOT_IN_BASELINE"} or r["verification"] not in CR_VERIFICATION:
            problems.append(f"{w}: unknown state")
        if (r["listing"] == "LISTED_OPTIONAL") != bool(r["option"]):
            problems.append(f"{w}: option does not match listing")
        if r["listing"] != "NOT_LISTED" and not r["clauses"]:
            problems.append(f"{w}: listed without affected clauses")
        if r["clauses_absent_from_baseline"] and not set(r["clauses_absent_from_baseline"]) <= set(r["clauses"]):
            problems.append(f"{w}: absent clause that is not affected")
        if r["source"].split(",")[0] not in catalog:
            problems.append(f"{w}: source not in catalogue")
        problems += [f"{w}: superseded by unknown {s}" for s in r["superseded_by"] if s not in ids or s == r["id"]]
    if len(problems) == before and build_cr_table.OUT.read_text(encoding="utf-8") != build_cr_table.render():
        problems.append("change-request-table.md is stale: run tools/build_cr_table.py")


def check_source_map(catalog, problems):
    rows = list(csv.DictReader((ROOT / "standards/cross-session-source-map.csv").open(encoding="utf-8")))
    seen = [i for r in rows for i in r["s1_id"].split()]  # one row may name two editions
    problems += [f"source map: {i} is not in the catalogue" for i in sorted(set(seen) - set(catalog))]
    problems += [f"source map: {i} is missing" for i in sorted(set(catalog) - set(seen))]
    for r in rows:
        if r["relation"] not in MAP_RELATION:
            problems.append(f"source map: {r['document']}: unknown relation {r['relation']}")
        if r["relation"] == "IDENTICAL_FILE" and r["sha256_match"] != "YES":
            problems.append(f"source map: {r['document']}: called identical without equal hashes")


def defined_ids(path, prefix):
    """IDs defined as the first cell of a table row or as a heading, once each."""
    found = re.findall(rf"^(?:\| *|#+ +)({prefix}-[A-Z0-9]+-?\d*)\b", path.read_text(encoding="utf-8"), re.M)
    return found


def check_references(md, reqs, catalog, questions, problems):
    disc = set(defined_ids(ROOT / "docs/00-foundation/discrepancies.md", "DISC"))
    hyp = set(defined_ids(ROOT / "research/hypotheses/hypotheses.md", "HYP"))
    cor = defined_ids(ROOT / "docs/00-foundation/correction-log.md", "COR")
    conf = defined_ids(ROOT / "research/questions/cross-session-conflicts.md", "CONF")
    problems += [f"duplicate id {i}" for i in sorted({i for i in cor + conf if (cor + conf).count(i) > 1})]
    for f in md:
        text = f.read_text(encoding="utf-8")
        for pat, known in ((r"\bCOR-\d+\b", set(cor)), (r"\bCONF-\d+\b", set(conf)),
                           (r"\bREQ-[A-Z]{3}-\d{3}\b", reqs), (r"\bRQ-[A-Z0-9]+-\d+\b", questions), (r"\bDISC-\d+\b", disc), (r"\bHYP-\d+\b", hyp)):
            problems += [f"{f.relative_to(ROOT)}: undefined {i}" for i in sorted(set(re.findall(pat, text)) - known)]
        # citations are written [CATALOG-ID] or [CATALOG-ID, clause]
        for cid in set(re.findall(r"\[([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+)(?:,[^\]]*)?\](?!\()", strip_code(text))):
            if cid not in catalog:
                problems.append(f"{f.relative_to(ROOT)}: citation [{cid}] not in catalogue")
            elif catalog[cid]["review_level"] == "IDENTIFIED":
                problems.append(f"{f.relative_to(ROOT)}: cites unreviewed document [{cid}]")


def check_diagrams(md, problems):
    embedded = {}
    for f in md:
        for name, body in re.findall(r"<!-- diagram: ([\w-]+)\.mmd -->\n```mermaid\n(.*?)^```", f.read_text(encoding="utf-8"), re.S | re.M):
            embedded.setdefault(name, []).append((f, body))
    for src in sorted((ROOT / "docs/diagrams").glob("*.mmd")):
        uses = embedded.pop(src.stem, [])
        if not uses:
            problems.append(f"diagram {src.name} is not embedded anywhere")
        problems += [f"{f.relative_to(ROOT)}: diagram {src.name} differs from its source" for f, b in uses if b.strip() != src.read_text(encoding="utf-8").strip()]
    problems += [f"diagram {n}.mmd has no source file" for n in embedded]


def main():
    problems = []
    files = tracked_files()
    md = [f for f in files if f.suffix == ".md"]
    for f in files:
        if f.suffix.lower() in FORBIDDEN:
            problems.append(f"{f.relative_to(ROOT)}: file type must not be committed")
        if f.stat().st_size == 0:
            problems.append(f"{f.relative_to(ROOT)}: empty file")
        if f.suffix == ".json":
            json.loads(f.read_text(encoding="utf-8"))
    qs = defined_ids(ROOT / "research/questions/open-questions.md", "RQ") + defined_ids(ROOT / "research/questions/phases-3-to-11.md", "RQ")
    problems += [f"questions: duplicate id {q}" for q in sorted({q for q in qs if qs.count(q) > 1})]
    catalog = check_catalog(problems)
    reqs = check_requirements(catalog, set(qs), problems)
    check_change_requests(catalog, problems)
    check_source_map(catalog, problems)
    check_links(md, problems)
    check_references(md, reqs, catalog, set(qs), problems)
    check_diagrams(md, problems)
    print("\n".join(problems) or "no problems found")
    print(f"{len(md)} Markdown files, {len(catalog)} catalogue entries, {len(reqs)} requirements, {len(qs)} questions")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
