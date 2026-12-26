"""Coverage matrices: what the packaged fixtures and the synthetic probes exercise, counted with the independent reference."""

from __future__ import annotations

import csv
import io
from collections import Counter, defaultdict
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor

from . import adapter, compare, inventory, oracle, probes
from .reference import VERSIONS, load

ORIGINS = ("official", "laboratory", "probes")


class Tally:
    def __init__(self):
        self.packets, self.messages, self.rules, self.silent, self.outcomes = Counter(), Counter(), Counter(), Counter(), Counter()
        self.values: dict[tuple, set] = defaultdict(set)
        self.findings: list[dict] = []

    def add(self, origin: str, name: str, x, o=None) -> None:
        for direction, number in x.packets:
            self.packets[direction, number, x.applied, x.container, origin] += 1
        if x.message is not None:
            self.messages[x.message, x.applied, origin] += 1
        for r in x.rules():
            self.rules[r, origin] += 1
        for leaf in x.leaves:
            if leaf.meaning is not None:
                self.values[leaf.name, x.applied, origin].add(leaf.raw)
        if o is not None:
            c = compare.compare(compare.from_expectation(x), compare.from_observation(o))
            self.outcomes[origin, c.outcome] += 1
            for r in adapter.unreported(x, o):
                self.silent[r, origin] += 1
            if c.differences:
                self.findings.append({"origin": origin, "name": name, "outcome": c.outcome, "differences": [d.to_dict() for d in c.differences]})

    def findings_of(self, origin: str) -> list[dict]:
        return sorted(({k: v for k, v in f.items() if k != "origin"} for f in self.findings if f["origin"] == origin), key=lambda f: f["name"])

    def merge(self, other: Tally) -> None:
        for name in ("packets", "messages", "rules", "silent", "outcomes"):
            getattr(self, name).update(getattr(other, name))
        for k, v in other.values.items():
            self.values[k] |= v
        self.findings += other.findings


def jobs() -> list[tuple[str, str]]:
    return [(kind, v) for kind in ("value", "structure", "rule") for v in VERSIONS] + [("damage", "")]


def sweep(job: tuple[str, str]) -> Iterable[probes.Probe]:
    ref, (kind, version) = load(), job
    if kind == "damage":
        return probes.damage_sweep(ref)
    return {"value": probes.value_sweep, "structure": probes.structure_sweep, "rule": probes.rule_sweep}[kind](ref, (version,))


def run_job(job: tuple[str, str]) -> Tally:
    t = Tally()
    for p in sweep(job):
        x = oracle.expect(p.data, p.container, p.bit_length, p.version)
        t.add("probes", p.id, x, adapter.observe(p.data, p.container, p.bit_length, p.version))
    return t


def collect(with_probes: bool = True, workers: int = 4) -> Tally:
    total = Tally()
    for e in inventory.load():
        x = oracle.expect(e.data, e.kind, e.bit_length, e.session_version)
        total.add("laboratory" if e.origin == "LAB_GENERATED" else "official", e.key, x, adapter.observe_entry(e))
    if with_probes:
        with ProcessPoolExecutor(workers) as pool:
            for t in pool.map(run_job, jobs()):
                total.merge(t)
    return total


def _csv(header: list, rows: list) -> str:
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return out.getvalue()


def tables(t: Tally, report: dict) -> dict[str, str]:
    """File name -> text."""
    ref, out = load(), {}
    rows = []
    for d in sorted(ref.packets, key=lambda d: (d.direction != "T", d.number, d.versions)):
        for v in d.versions:
            per = [[t.packets[d.direction, d.number, v, c, o] for o in ORIGINS] for c in ("BALISE", "LOOP", "RADIO")]
            rows.append([d.direction, d.number, v, d.clause, "+".join(sorted(d.media)), *(n for c in per for n in c)])
    out["coverage-packets.csv"] = _csv(["direction", "packet", "version", "clause", "defined_media", *(f"{c}_{o}" for c in ("balise", "loop", "radio") for o in ORIGINS)], rows)
    out["coverage-messages.csv"] = _csv(["direction", "message", "version", "clause", *ORIGINS], [
        [m.direction, m.number, m.versions[0], m.clause, *(t.messages[m.number, m.versions[0], o] for o in ORIGINS)]
        for m in sorted(ref.messages, key=lambda m: (m.direction != "T", m.number, m.versions))])  # fmt: skip
    rows = []
    for v in VERSIONS:
        for n in sorted(ref.names(v)):
            d = ref.variable(n, v)
            seen = [t.values[n, v, o] for o in ORIGINS]
            rows.append([n, v, d.edition, d.clause, d.bits, d.kind, *(len(s) for s in seen), "yes" if len(seen[2]) == 1 << d.bits else "no"])
    out["coverage-variables.csv"] = _csv(["variable", "version", "edition", "clause", "bits", "kind", *(f"distinct_values_{o}" for o in ORIGINS), "probes_exhaustive"], rows)
    out["coverage-rules.csv"] = _csv(["rule", "clause", "admissible_verdicts", "decoder_issue", *ORIGINS, *(f"unreported_{o}" for o in ORIGINS), "rule_text"], [
        [r, clause, " or ".join(sorted(verdicts)), adapter.ISSUE_FOR[r] or "none", *(t.rules[r, o] for o in ORIGINS), *(t.silent[r, o] for o in ORIGINS), text]
        for r, (verdicts, clause, text) in oracle.RULES.items()])  # fmt: skip
    out["inventory.csv"] = _csv(["entry", "content_id", "occurrence_id", "evidence", "container", "declared_version", "applied_version", "expected_verdicts", "rules", "observed_verdict",
                                 "outcome", "class", "published_rows", "published_status", "placeholders", "reinterpreted", "unreported_rules"], [
        [r["entry"], r["content_id"], r["occurrence_id"], r["evidence"], r["container"], r["declared_version"] or "", r["applied_version"] or "",
         "|".join(r["expected"]["verdicts"]), "|".join(r["expected"]["rules"]), r["observed"]["verdict"], r["outcome"], r["class"], r["published"]["rows"],
         r["published"]["status"], r["published"]["values_not_published"].get("PLACEHOLDER", 0), r["published"]["values_not_published"].get("REINTERPRETED", 0),
         "|".join(r["unreported_rules"])] for r in report["results"]])  # fmt: skip
    return out


def matrix(t: Tally) -> str:
    """Packet and message numbers against versions as Markdown."""
    ref = load()

    def cell(defined, counts):
        if not defined:
            return "·"
        official, lab, probe = counts
        return f"**{official}**" if official else f"L{lab}" if lab else "p" if probe else "0"

    lines = ["# Coverage matrices", "", "Generated by `python3 -m s16audit data`. Do not edit.", "",
             "Cells: **n** = occurrences in fixtures from SUBSET-076-6-3; Ln = only in n laboratory fixtures; p = only in synthetic probes; "
             "0 = not exercised; · = not defined in this version. The CSV files in `data/` have all numbers.", ""]  # fmt: skip
    for title, keys in (("Packets, track to train", "T"), ("Packets, train to track", "R")):
        numbers = sorted({d.number for d in ref.packets if d.direction == keys})
        lines += [f"## {title}", "", "| Packet | " + " | ".join(VERSIONS) + " |", "|---:|" + "---:|" * len(VERSIONS)]
        for n in numbers:
            cells = [cell(ref.packet(keys, n, v), [sum(t.packets[keys, n, v, c, o] for c in ("BALISE", "LOOP", "RADIO")) for o in ORIGINS]) for v in VERSIONS]
            lines.append(f"| {n} | " + " | ".join(cells) + " |")
        lines.append("")
    lines += ["## Radio messages", "", "| Message | " + " | ".join(VERSIONS) + " |", "|---:|" + "---:|" * len(VERSIONS)]
    for n in sorted({m.number for m in ref.messages}):
        lines.append(f"| {n} | " + " | ".join(cell(ref.message(n, v), [t.messages[n, v, o] for o in ORIGINS]) for v in VERSIONS) + " |")
    lines += ["", "## Rules", "", "| Rule | Clause | Admissible verdict | Decoder issue | Official | Laboratory | Probes |", "|---|---|---|---|---:|---:|---:|"]
    for r, (verdicts, clause, _) in oracle.RULES.items():
        lines.append(f"| {r} | {clause} | {' or '.join(sorted(verdicts))} | {adapter.ISSUE_FOR[r] or 'none'} | " + " | ".join(str(t.rules[r, o]) for o in ORIGINS) + " |")
    return "\n".join(lines) + "\n"
