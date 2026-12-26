"""Command line of the audit. Offline: it reads packaged files and writes local files, nothing else.

  PYTHONPATH=research/s16 python3 -m s16audit report OUT.json      audit all packaged fixtures
  PYTHONPATH=research/s16 python3 -m s16audit compare OLD NEW      two reports; exit status 1 if anything changed
  PYTHONPATH=research/s16 python3 -m s16audit explain ENTRY        fields of one fixture: reference against decoder
  PYTHONPATH=research/s16 python3 -m s16audit probes               synthetic probes; exit status 1 if there is a new difference
  PYTHONPATH=research/s16 python3 -m s16audit data [--check]       regenerate research/s16/data and the generated documents
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import adapter, compare, coverage, identity, inventory, oracle, register, report

HOME = Path(__file__).resolve().parent.parent
DATA = HOME / "data"


def artefacts() -> dict[Path, str]:
    """Every generated file of the deliverable, with its text."""
    r = report.build()
    tally = coverage.collect()
    out = {DATA / name: text for name, text in coverage.tables(tally, r).items()}
    out[DATA / "report.json"] = report.dump(r)
    out[DATA / "identity-index.json"] = json.dumps(identity.index(inventory.load()), indent=1, ensure_ascii=False) + "\n"
    out[DATA / "probe-summary.json"] = json.dumps({
        "outcomes": {o: n for (origin, o), n in sorted(tally.outcomes.items()) if origin == "probes"}, "findings": tally.findings_of("probes")},
        indent=1, ensure_ascii=False) + "\n"  # fmt: skip
    out[HOME / "docs" / "coverage-matrices.md"] = coverage.matrix(tally)
    out[HOME / "docs" / "discrepancy-register.md"] = register.markdown(register.load())
    return out


def main(argv: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(prog="s16audit", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="command", required=True)
    s.add_parser("report").add_argument("out", type=Path)
    c = s.add_parser("compare")
    c.add_argument("old", type=Path)
    c.add_argument("new", type=Path)
    s.add_parser("explain").add_argument("entry")
    s.add_parser("probes")
    s.add_parser("data").add_argument("--check", action="store_true")
    args = a.parse_args(argv)

    if args.command == "report":
        r = report.build()
        args.out.write_text(report.dump(r), encoding="utf-8", newline="\n")
        print(json.dumps(r["summary"], indent=1))
        return 0
    if args.command == "compare":
        result = report.compare_reports(*(json.loads(p.read_text(encoding="utf-8")) for p in (args.old, args.new)))
        print(json.dumps(result, indent=1, ensure_ascii=False))
        return 1 if result["changes"] else 0
    if args.command == "explain":
        found = [e for e in inventory.load() if args.entry in (e.key, e.id, identity.entry_content_id(e), identity.occurrence_id(e))]
        if not found:
            print("no such entry", file=sys.stderr)
            return 2
        for e in found:
            x = oracle.expect(e.data, e.kind, e.bit_length, e.session_version)
            o = adapter.observe_entry(e)
            print(e.key, "| expected", " or ".join(sorted(x.verdicts)), x.rules(), "| decoder", o.verdict, sorted({i[0] for i in o.issues}))
            left, right = compare.from_expectation(x), compare.from_observation(o)
            actual = {q.path: q for q in right.records}
            for q in left.records:
                m = actual.get(q.path)
                print(f"  bit {q.offset:5} {q.bits:3}  {q.path:34} raw {q.raw!s:>12} | " + (f"{m.value} {m.unit} {m.label}" if m else "not in the decoder result"))
            for d in compare.compare(left, right).differences:
                print("  DIFFERENCE", d.to_dict())
        return 0
    if args.command == "probes":
        t = coverage.collect()
        known = json.loads((DATA / "probe-summary.json").read_text(encoding="utf-8"))["findings"]
        new = [f for f in t.findings_of("probes") if f not in known]
        print(json.dumps({"outcomes": {o: n for (origin, o), n in t.outcomes.items() if origin == "probes"}, "new_findings": new}, indent=1))
        return 1 if new else 0
    stale = []
    for path, text in artefacts().items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(path.relative_to(HOME).as_posix())
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
    print("stale: " + ", ".join(stale) if stale else "generated files are current" if args.check else "written")
    return 1 if stale else 0


if __name__ == "__main__":
    raise SystemExit(main())
