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

from railproto.etcs import schema  # noqa: E402
from railproto.etcs.coverage import defined_parts, observed_parts  # noqa: E402
from railproto.fixtures import decode_fixture, differences, load_file  # noqa: E402
from railproto.model import Verdict  # noqa: E402

DATA = ROOT / "decoder/railproto/capabilities.json"
PAGE = ROOT / "docs/protocol-decoder/capability-matrix.md"
START, END = "<!-- generated: tools/decoder/capabilities.py -->", "<!-- end of generated part -->"
STATUSES = ("SPECIFICATION_VERIFIED", "OFFICIAL_VECTOR_VERIFIED", "LAB_FIXTURE_VERIFIED", "PARTIALLY_IMPLEMENTED", "RESEARCH_ONLY", "UNSUPPORTED", "UNKNOWN")

OTHER = [
    # area, capability, status, basis
    ("ETCS", "System versions 2.0 and 2.1", "OFFICIAL_VECTOR_VERIFIED", "SUBSET-026 v3.6.0; excerpt of SUBSET-076-6-3"),
    ("ETCS", "System versions 2.2 and later with X = 2", "PARTIALLY_IMPLEMENTED", "decoded as 2.1 with the warning VERSION_NEWER; no vectors and no later specification were used"),
    ("ETCS", "System versions 1.x", "UNSUPPORTED", "recognised and refused; several packets and variables differ"),
    ("ETCS", "System versions 0.x, 3.x and higher", "UNSUPPORTED", "recognised and refused"),
    ("ETCS", "Values of the national functions carried by packet 44", "UNSUPPORTED", "defined by the owner of each NID_XUSER; shown as undefined content"),
    ("ETCS", "National packets with other numbers", "UNSUPPORTED", "reported as UNKNOWN_PACKET; the known length is used to go on"),
    ("ETCS", "Eurobalise air-gap coding (scrambling, checksum)", "UNSUPPORTED", "input is the user telegram; SUBSET-036 was read only for the size of telegrams"),
    ("ETCS", "Meaning in the on-board equipment (braking curves, modes)", "UNSUPPORTED", "not a function of a decoder"),
    ("Security", "EuroRadio safety layer, keys and message authentication", "RESEARCH_ONLY", "outside the decoder; NID_C, T_TRAIN and all other values are not authenticated"),
    ("Transport", "GSM-R circuit data, packet data and radio blocks", "RESEARCH_ONLY", "outside the decoder; no reception is implemented"),
    ("Voice", "Structure of EIRENE numbers, short codes, function codes and group IDs", "SPECIFICATION_VERIFIED", "EIRENE SRS 16.1.0; no published vectors among the documents reviewed"),
    ("Voice", "Presentation of functional numbers (user-user element)", "PARTIALLY_IMPLEMENTED", "layout of the SRS; the unit of the inner length and the filler digit are assumptions"),
    ("Voice", "Priorities and pre-emption", "SPECIFICATION_VERIFIED", "EIRENE SRS 16.1.0, Table 10-1"),
    ("Voice", "Location dependent addressing by cell", "LAB_FIXTURE_VERIFIED", "routing principle of the SRS with invented cells and numbers"),
    ("Voice", "Call states and time line", "LAB_FIXTURE_VERIFIED", "a model of this project with synthetic scenarios, not the GSM protocol states"),
    ("Voice", "GSM full rate codec", "OFFICIAL_VECTOR_VERIFIED", "libgsm (Ubuntu package 1.0.22) with homing added here: all SEQ and HOMING sequences of TS 100 961 are bit exact; vectors are not redistributed"),
    ("Voice", "GSM half rate, enhanced full rate, AMR", "UNSUPPORTED", "recognised in fixture metadata only"),
    ("Voice", "Waveform, spectrogram, levels and segmental SNR", "LAB_FIXTURE_VERIFIED", "checked against signals with known results"),
    ("Voice", "Listening quality scores (PESQ, POLQA)", "UNSUPPORTED", "not implemented"),
    ("Voice", "Group and broadcast call signalling (GSM 04.68, 04.69)", "UNSUPPORTED", "no message is parsed"),
    ("Voice", "Codecs in use in existing railway networks", "UNKNOWN", "not investigated in this session"),
]  # fmt: skip


def title(where: str, unit: str) -> str:
    kind, _, number = unit.partition(" ")
    if kind == "Message":
        return schema.MESSAGES[int(number)].en
    if kind == "Packet":
        return schema.packets(schema.TO_TRAIN if where == "to train" else schema.TO_TRACK)[int(number)].en
    return ""


def collect() -> dict:
    seen: dict[str, set] = {"official": set(), "lab": set()}
    for name, key in (("subset-076-6-3-excerpt.json", "official"), ("lab-etcs.json", "lab")):
        for f in load_file(ROOT / "decoder/fixtures" / name):
            result = decode_fixture(f)
            usable = not differences(result, f.rows) if key == "official" else result.verdict == Verdict.ACCEPTED
            if usable and not result.unsupported:  # others do not count as evidence
                seen[key] |= observed_parts(result)
    definitions = []
    for (where, unit), parts in defined_parts().items():
        official, lab = len(parts & seen["official"]), len(parts & (seen["official"] | seen["lab"]))
        if unit == "Packet 44":
            status = "PARTIALLY_IMPLEMENTED"
        elif official == len(parts):
            status = "OFFICIAL_VECTOR_VERIFIED"
        elif lab == len(parts):
            status = "LAB_FIXTURE_VERIFIED"
        else:
            status = "PARTIALLY_IMPLEMENTED"
        definitions.append({"direction": where, "definition": unit, "title": title(where, unit), "variables": len(parts), "official": official, "with_lab": lab, "status": status})
    return {
        "schema": "railproto-capabilities/1",
        "statuses": list(STATUSES),
        "etcs": definitions,
        "other": [dict(zip(("area", "capability", "status", "basis"), row, strict=True)) for row in OTHER],
    }


def tables(data: dict) -> str:
    out = ["| Area | Capability | Status | Basis |", "|---|---|---|---|"]
    out += [f"| {x['area']} | {x['capability']} | {x['status']} | {x['basis']} |" for x in data["other"]]
    count = Counter(x["status"] for x in data["etcs"])
    out += ["", f"## ETCS definitions ({len(data['etcs'])})", "", *(f"- {s}: {count[s]}" for s in STATUSES if count[s]), "",
            "| Direction | Definition | Title | Variables | In official vectors | With laboratory fixtures | Status |", "|---|---|---|---:|---:|---:|---|"]  # fmt: skip
    out += [f"| {x['direction']} | {x['definition']} | {x['title']} | {x['variables']} | {x['official']} | {x['with_lab']} | {x['status']} |" for x in data["etcs"]]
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
    print(Counter(x["status"] for x in data["etcs"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
