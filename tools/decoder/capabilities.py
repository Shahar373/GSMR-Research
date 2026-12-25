#!/usr/bin/env python3
"""Generate the capability list from the committed fixtures.

    capabilities.py          write decoder/railproto/capabilities.json and the tables of capability-matrix.md
    capabilities.py --check  exit 1 if they are not current

The status of every ETCS definition is measured by decoding the fixtures. Only the list ``OTHER`` is written by hand.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "decoder"))

from railproto.etcs.coverage import defined_outcomes, defined_parts, observed_outcomes, observed_parts  # noqa: E402
from railproto.etcs.languages import VERSIONS, language  # noqa: E402
from railproto.etcs.schema import TO_TRACK, TO_TRAIN  # noqa: E402
from railproto.fixtures import decode_fixture, differences, load_file  # noqa: E402
from railproto.model import Verdict  # noqa: E402

DATA = ROOT / "decoder/railproto/capabilities.json"
PAGE = ROOT / "docs/protocol-decoder/capability-matrix.md"
START, END = "<!-- generated: tools/decoder/capabilities.py -->", "<!-- end of generated part -->"
OFFICIAL = ("subset-076-6-3-v233-excerpt.json", "subset-076-6-3-excerpt.json", "subset-076-6-3-v400-excerpt.json")
LAB = "lab-etcs.json"
SHORT = {"OFFICIAL_VECTOR_VERIFIED": "O", "LAB_FIXTURE_VERIFIED": "L", "SPECIFICATION_VERIFIED": "S", "PARTIALLY_IMPLEMENTED": "P"}
STATUSES = ("SPECIFICATION_VERIFIED", "OFFICIAL_VECTOR_VERIFIED", "LAB_FIXTURE_VERIFIED", "PARTIALLY_IMPLEMENTED", "RESEARCH_ONLY", "UNSUPPORTED", "UNKNOWN")

OTHER = [
    # area, capability, status, basis; the rows of the system versions are added by ``versions``
    ("ETCS", "System versions 3.1 to 3.15", "PARTIALLY_IMPLEMENTED", "reserved for future use; read with the definitions of 3.0 and the warning VERSION_NEWER"),
    ("ETCS", "System versions 0.x, 1.2 to 1.15, 2.4 to 2.15, 4.0 and higher", "UNSUPPORTED", "recognised and refused; no document defines them"),
    ("ETCS", "Values of the national functions carried by packet 44", "UNSUPPORTED", "defined by the owner of each NID_XUSER; shown as undefined content"),
    ("ETCS", "National packets with other numbers", "UNSUPPORTED", "reported as UNKNOWN_PACKET; the known length is used to go on"),
    ("ETCS", "Eurobalise air-gap coding (scrambling, checksum)", "UNSUPPORTED", "input is the user telegram; SUBSET-036 was read only for the size of telegrams"),
    ("ETCS", "Meaning in the on-board equipment (braking curves, modes)", "UNSUPPORTED", "not a function of a decoder"),
    ("Security", "EuroRadio safety layer, keys and message authentication", "RESEARCH_ONLY", "outside the decoder; NID_C, T_TRAIN and all other values are not authenticated"),
    ("Transport", "GSM-R circuit data, packet data and radio blocks", "RESEARCH_ONLY", "outside the decoder; no reception is implemented"),
    ("Voice", "Structure of EIRENE numbers, short codes, function codes and group IDs", "SPECIFICATION_VERIFIED", "EIRENE SRS 16.1.0; no published vectors among the documents reviewed"),
    ("Voice", "User-user element: functional number, tag 5", "SPECIFICATION_VERIFIED", "TS 102 610 V1.3.0, 5.1; the text has no example in octets for this tag"),
    ("Voice", "User-user element: enhanced functional number, compressed initiator number, eREC sectors", "SPECIFICATION_VERIFIED", "TS 102 610 V1.3.0; the printed examples of Figures 13a and 18 to 21 are reproduced"),
    ("Voice", "User-user element: confirmation of high priority calls, driver safety alarm, controller alert", "SPECIFICATION_VERIFIED", "TS 102 610 V1.3.0; no published example"),
    ("Voice", "User-user element: location for addressing (tags 6 to 8), plain text (tag 10)", "UNSUPPORTED", "frame and length are read, the content is shown as undefined; it is specified in documents that were not read"),
    ("Voice", "Priorities and pre-emption", "SPECIFICATION_VERIFIED", "EIRENE SRS 16.1.0, Table 10-1"),
    ("Voice", "Location dependent addressing by cell", "LAB_FIXTURE_VERIFIED", "routing principle of the SRS with invented cells and numbers"),
    ("Voice", "Call states and time line", "LAB_FIXTURE_VERIFIED", "a model of this project with synthetic scenarios, not the GSM protocol states"),
    ("Voice", "GSM full rate codec", "OFFICIAL_VECTOR_VERIFIED", "libgsm (Ubuntu package 1.0.22) with homing added here: all speech and homing sequences of TS 100 961 are bit exact, linear, A-law and u-law; vectors are not redistributed"),
    ("Voice", "G.711 speech, A-law and u-law", "RESEARCH_ONLY", "converted only in the tool that runs the ETSI sequences"),
    ("Voice", "GSM half rate, enhanced full rate, AMR", "UNSUPPORTED", "recognised in fixture metadata only"),
    ("Voice", "Waveform, spectrogram, levels and segmental SNR", "LAB_FIXTURE_VERIFIED", "checked against signals with known results"),
    ("Voice", "Listening quality scores (PESQ, POLQA)", "UNSUPPORTED", "not implemented"),
    ("Voice", "Group and broadcast call signalling (GSM 04.68, 04.69)", "UNSUPPORTED", "no message is parsed"),
    ("Voice", "Codecs in use in existing railway networks", "UNKNOWN", "not investigated in this session"),
]  # fmt: skip


def title(lang, where: str, unit: str) -> str:
    kind, _, number = unit.partition(" ")
    if kind == "Message":
        return lang.messages[int(number)].en
    if kind == "Packet":
        return lang.packets(TO_TRAIN if where == "to train" else TO_TRACK)[int(number)].en
    return ""


def observe() -> dict:
    """Parts and outcomes seen, by (edition or "lab", system version). Only results without a difference count."""
    seen: dict[tuple[str, str], dict] = {}
    for name in (*OFFICIAL, LAB):
        for f in load_file(ROOT / "decoder/fixtures" / name):
            result = decode_fixture(f)
            usable = result.verdict == Verdict.ACCEPTED if name == LAB else not differences(result, f.rows)
            if usable and not result.unsupported:  # others do not count as evidence
                key = ("lab" if name == LAB else f.source["edition"], result.system_version if result.system_version in VERSIONS else "newer")
                s = seen.setdefault(key, {"parts": set(), "outcomes": set(), "containers": set()})
                s["parts"] |= observed_parts(result)
                s["outcomes"] |= observed_outcomes(result)
                s["containers"].add(f.kind)
    return seen


def statistics(seen: dict) -> list[dict]:
    """Seen and defined, for each edition and version by itself. Laboratory fixtures have their own lines."""
    out = []
    for (edition, version), s in sorted(seen.items()):
        if version not in VERSIONS:
            continue
        lang = language(version)
        parts, outcomes = defined_parts(lang), defined_outcomes(lang)
        line = {"source": edition, "version": version, "containers": sorted(s["containers"])}
        for name in ("Message", "Packet"):
            units = [u for u in parts if u[1].startswith(name)]
            line[name.lower() + "s"] = [sum(bool(parts[u] & s["parts"]) for u in units), len(units)]
        every, ways = set().union(*parts.values()), set().union(*outcomes.values())
        line["variables"] = [len(every & s["parts"]), len(every)]
        for name, test in (("conditions", lambda o: "N_ITER" not in o[2]), ("repetitions", lambda o: "N_ITER" in o[2]),
                           ("nested_repetitions", lambda o: "N_ITER" in o[2] and "." in o[2])):  # fmt: skip
            defined = {o for o in ways if test(o)}
            line[name] = [len(defined & s["outcomes"]), len(defined)]
        out.append(line)
    return out


def collect() -> dict:
    seen, definitions = observe(), []
    for version in VERSIONS:
        lang = language(version)
        official = set().union(*(s["parts"] for (e, v), s in seen.items() if v == version and e != "lab"))
        lab = seen.get(("lab", version), {"parts": set()})["parts"]
        for (where, unit), parts in defined_parts(lang).items():
            n, m = len(parts & official), len(parts & lab)
            if unit == "Packet 44":
                status = "PARTIALLY_IMPLEMENTED"
            elif n == len(parts):
                status = "OFFICIAL_VECTOR_VERIFIED"
            elif parts <= official | lab:
                status = "LAB_FIXTURE_VERIFIED"
            else:  # compared with the published text by check_srs.py, but not every variable occurs in a fixture
                status = "SPECIFICATION_VERIFIED"
            definitions.append({"version": version, "direction": where, "definition": unit, "title": title(lang, where, unit),
                                "variables": len(parts), "official": n, "lab": m, "status": status})  # fmt: skip
    return {
        "schema": "railproto-capabilities/2",
        "statuses": list(STATUSES),
        "etcs": definitions,
        "statistics": statistics(seen),
        "other": [dict(zip(("area", "capability", "status", "basis"), row, strict=True)) for row in (*versions(definitions), *OTHER)],
    }


BASIS = {
    "1.0": "SUBSET-026 v2.3.0 with SUBSET-108 v1.2.0, exceptions for X = 1 in v3.6.0; sequences 2.3.3, 3.2.0 and 4.0.0",
    "1.1": "SUBSET-026 v3.6.0, exceptions for X = 1; sequences 3.2.0 and 4.0.0",
    "2.0": "SUBSET-026 v3.6.0; sequences 2.3.3, 3.2.0 and 4.0.0",
    "2.1": "SUBSET-026 v3.6.0; sequences 3.2.0 and 4.0.0",
    "2.2": "SUBSET-026 v4.0.0; sequences 4.0.0",
    "2.3": "SUBSET-026 v4.0.0; sequences 4.0.0, a few balise telegrams with two packet types",
    "3.0": "SUBSET-026 v4.0.0; sequences 4.0.0",
}


def versions(definitions: list[dict]) -> list[tuple]:
    """One row per system version. It has the status of most of its definitions; the exceptions are in the table below."""
    out = []
    for v in VERSIONS:
        count = Counter(x["status"] for x in definitions if x["version"] == v)
        full = count["OFFICIAL_VECTOR_VERIFIED"]
        out.append(("ETCS", f"System version {v}", count.most_common(1)[0][0], f"{full} of {count.total()} definitions completely in official vectors. {BASIS[v]}"))
    return out


def tables(data: dict) -> str:
    out = ["| Area | Capability | Status | Basis |", "|---|---|---|---|"]
    out += [f"| {x['area']} | {x['capability']} | {x['status']} | {x['basis']} |" for x in data["other"]]
    kinds = ("messages", "packets", "variables", "conditions", "repetitions", "nested_repetitions")
    for text, rows in (("Official vectors", [x for x in data["statistics"] if x["source"] != "lab"]), ("Laboratory fixtures", [x for x in data["statistics"] if x["source"] == "lab"])):
        out += ["", f"## {text}: seen / defined", "",
                "| Edition | System version | Containers | Messages | Packets | Variables | Outcomes of conditions | Outcomes of repetitions | Of these nested |",
                "|---|---|---|---:|---:|---:|---:|---:|---:|"]  # fmt: skip
        out += [f"| {x['source']} | {x['version']} | {', '.join(x['containers'])} | " + " | ".join("{} / {}".format(*x[k]) for k in kinds) + " |" for x in rows]
    out += ["", "## ETCS definitions by system version", "", "| Status | " + " | ".join(VERSIONS) + " |", "|---|" + "---:|" * len(VERSIONS)]
    count = Counter((x["status"], x["version"]) for x in data["etcs"])
    out += [f"| {s} | " + " | ".join(str(count[s, v]) for v in VERSIONS) + " |" for s in STATUSES if any(count[s, v] for v in VERSIONS)]
    units: dict[tuple[str, str], dict] = {}
    for x in data["etcs"]:
        units.setdefault((x["direction"], x["definition"]), {})[x["version"]] = x
    out += ["", "O: every variable occurs in official vectors. L: complete only together with laboratory fixtures. S: compared with the text of the specification only. P: content of applications outside ETCS stays undecoded. The number gives the variables in "
            "official vectors and the variables defined, where they differ. A dash: not defined in this version.", "",
            "| Direction | Definition | Title | " + " | ".join(VERSIONS) + " |", "|---|---|---|" + "---|" * len(VERSIONS)]  # fmt: skip

    def order(unit):
        kind, _, number = unit[1].partition(" ")
        return unit[0] != "to train", ("Balise", "Loop", "Message", "Packet").index(kind), int(number) if number.isdigit() else 0

    def cell(x):
        if not x:
            return "-"
        return SHORT[x["status"]] + (f" {x['official']}/{x['variables']}" if x["official"] < x["variables"] else "")

    for unit in sorted(units, key=order):
        x = units[unit]
        out.append(f"| {unit[0]} | {unit[1]} | {list(x.values())[-1]['title']} | " + " | ".join(cell(x.get(v)) for v in VERSIONS) + " |")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    data = collect()
    text = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    page = PAGE.read_text(encoding="utf-8") if PAGE.exists() else f"{START}\n{END}\n"
    head, _, rest = page.partition(START)
    new = f"{head}{START}\n\n{tables(data)}\n\n{END}{rest.partition(END)[2]}"
    if argv == ["--check"]:
        current = DATA.exists() and DATA.read_text(encoding="utf-8") == text and page == new
        print("capabilities are current" if current else "run tools/decoder/capabilities.py")
        return 0 if current else 1
    DATA.write_text(text, encoding="utf-8")
    PAGE.write_text(new, encoding="utf-8")
    for version in VERSIONS:
        print(version, dict(Counter(x["status"] for x in data["etcs"] if x["version"] == version)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
