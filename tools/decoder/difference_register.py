#!/usr/bin/env python3
"""Give every difference between the published rows and the decoder a cause, and keep the examples as fixtures.

    difference_register.py V233_FOLDER V320_FOLDER V400_FOLDER decoder/fixtures/official-differences.json

The folders come from ``official_vectors.py convert``. The causes for edition 3.2.0 were settled one by one from the step
descriptions of the sequences, the SRS and the reissued sequence of edition 4.0.0. The other editions follow rules that
look only at the published rows. A difference without a rule stops the program. Two experiments support the causes: with
the length fields recomputed from the rows, or with the layout of another version, the decoder must return every row.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "decoder"))

from railproto.etcs import decode  # noqa: E402
from railproto.etcs.languages import VERSIONS  # noqa: E402
from railproto.fixtures import FIXTURE_SCHEMA, Row, assemble, decode_fixture, differences, load_file  # noqa: E402

DELIBERATE, INCONSISTENT, UNRESOLVED = "DELIBERATE_INVALID_TEST", "PUBLISHED_SOURCE_INCONSISTENCY", "UNRESOLVED"
CLASSES = (DELIBERATE, INCONSISTENT, "UNSUPPORTED_FEATURE", "DECODER_DEFECT", "AMBIGUOUS_SPECIFICATION", UNRESOLVED)
P = "Subset-076-6-3_"
ZERO = "L_PACKET is 0 although the packet has content; the step expects a normal message"
AFTER = "rows stand after packet 255, where a receiver stops reading [SUBSET-026-V360, 7.4.2.39]"
UNKNOWN = "the step asks for an unknown or invalid packet (155)"
# id: class, cause, text of the step in the published sequence, message of the same test in edition 4.0.0, new in this phase
V320 = {
    "3050300_19_v320#56.1": (INCONSISTENT, "L_PACKET 110 is 16 bits too small for packet 11", "Validated train data", "SV21#61.7 consistent"),
    "3100200_01_v320#54.1": (INCONSISTENT, ZERO + "; L_MESSAGE leaves out packet 2", "Session Established including packet 2 is transmitted",
                             "SV21#54.6 has a correct L_PACKET, L_MESSAGE is still too small"),
    "3100200_01_v320#123.1": (INCONSISTENT, ZERO, "New MA with optional packets ... received and accepted from RBC", "SV21#116.18 consistent"),
    "3120400_01_v320#65.1": (INCONSISTENT, ZERO, "Complete message including Mode Profile is accepted", "not found"),
    "3120400_01_v320#70.1": (INCONSISTENT, ZERO, "One Balise Group message containing packet 12, packet 80 ... is received", "not found"),
    "3120400_01_v320#196.1": (INCONSISTENT, ZERO, "One Balise Group message containing packet 12, packet 80 ... is received", "not found"),
    "3131030_11_v320#39.1": (INCONSISTENT, AFTER, "containing packet 12, packet 21 and packet 27 is received", "SV21#39.0 without these rows"),
    "3131060_13_v320#39.2": (INCONSISTENT, AFTER, "containing packet 12, packet 21 and packet 27 is received", "SV21#39.1 without these rows"),
    "3131060_13_v320#63.2": (INCONSISTENT, AFTER, "containing packet 12 (MA), packet 21 (Gradient) and packet 27 (SSP) is received", "SV21#59.7 without these rows"),
    "3160200_08_v320#44.1": (DELIBERATE, UNKNOWN, "a balise telegram includes invalid value(s)", "SV21#44.2 uses other invalid values"),
    "3160200_19_v320#48.1": (UNRESOLVED, "L_PACKET 172 is 8 bits too small for packet 72; the step wants a telegram that cannot be decoded but does not say why",
                             "The telegram of a balise can not be decoded", "SV21#47.4 consistent"),
    "3160300_01_v320#197.1": (DELIBERATE, UNKNOWN, "The on-board equipment receives an inconsistent radio message", "SV21#148.31 the same"),
    "3170300_02_LOOP_v320#88.1": (DELIBERATE, "the step asks for a version that differs in Y and a dummy packet (155)", "a compatible M_VERSION only differing by Y",
                                  "SV21#65.8 the same with version 2.3"),
    "4070201_01_v320#60.1": (INCONSISTENT, ZERO, "containing packet 138, packet 139 is received", "SV21#58.2 consistent"),
    "4080406_01_v320#68.1": (DELIBERATE, UNKNOWN, "General message containing Unknown packet is received", "SV21#72.9 the same"),
    "4080406_02_RIU_v320#69.1": (DELIBERATE, UNKNOWN, "General message containing Unknown packet is received", "SV21#64.9 the same"),
    "4080440_02_LOOP_v320#56.1": (INCONSISTENT, AFTER + "; packet 255 is printed four times", "One Euroloop message containing packet 65 is received", "not found"),
    "5080300_01_v320#39.1": (INCONSISTENT, ZERO, "containing packet 12 (MA), packet 21 (Gradient) and packet 27 (SSP) is received", "not found"),
    "5080400_01_v320#99.1": (INCONSISTENT, ZERO, "The train passes a balise group containing 'Danger for SH' information (packet 132)", "not found"),
    "5080400_03_v320#56.1": (INCONSISTENT, ZERO + "; L_MESSAGE leaves out packet 2", "Session Established including packet 2 is transmitted",
                             "SV21#53.6 has a correct L_PACKET, L_MESSAGE is still too small"),
    "5080400_03_v320#78.1": (INCONSISTENT, "L_PACKET 53 is 85 bits too small for packet 63", "Message 2 ... including packet 63", "SV21#80.10 consistent"),
    "5080400_04_v320#140.1": (INCONSISTENT, ZERO, "containing packet 12, packet 21, packet 27, packet 49, packet 80 is received", "not found"),
    "7040200_03_v320#60.1": (DELIBERATE, UNKNOWN, "a radio message with an undefined packet identifier NID_PACKET", "SV21#62.9 the same"),
}  # fmt: skip
NEW_320 = {  # not decoded in the baseline, because the version was unsupported
    "3170300_01_LOOP_v320#48.1": (DELIBERATE, "the step asks for information that cannot be interpreted (packet 155)", "The Onboard is not able to interpret the information", ""),
    "3170300_01_LOOP_v320#78.2": (DELIBERATE, "the step asks for packet 0 in a telegram with X = 1, where it is not defined",
                                  "the system version number X equals to 1 and contains a packet with NID_PACKET = 0", "SV21 3170300_04#61.6 the same"),
    "3170300_02_LOOP_v320#48.1": (DELIBERATE, "the step asks for packet 0 in a telegram with X = 1, where it is not defined", "The BG system version is X = 1",
                                  "SV21 3170300_03#50.4 the same"),
    "4041400_01_v320#39.1": (DELIBERATE, "the step asks for a version above that of the train; packet 72 does not exist in version 3",
                             "M_VERSION in BGa message is greater than the highest M_VERSION supported", "SV21#39.0 uses version 6.0"),
}  # fmt: skip


def repaired(f):
    """The rows with L_PACKET and L_MESSAGE recomputed, decoded again. True if every row comes back."""
    rows, start = list(f.rows), None
    starts = [k for k, r in enumerate(rows) if r.name == "NID_PACKET"] + [len(rows)]
    for start, end in zip(starts, starts[1:], strict=False):
        for k in range(start, min(start + 3, end)):
            if rows[k].name == "L_PACKET":
                rows[k] = Row("L_PACKET", 13, sum(r.bits for r in rows[start:end]))
    if f.kind == "RADIO" and rows[1].name == "L_MESSAGE":
        rows[1] = Row("L_MESSAGE", 10, (sum(r.bits for r in rows) + 7) // 8)
    data, bits = assemble(rows)
    return not differences(decode(data, f.kind, bit_length=None if f.kind == "RADIO" else bits, system_version=f.system_version), rows)


def fits(f) -> list[str]:
    """Versions whose layout returns every row of a radio message."""
    return [v for v in VERSIONS if f.kind == "RADIO" and not differences(decode(f.data, f.kind, system_version=v), f.rows)]


def cause(f, version: str) -> tuple[str, str]:
    """Class and cause from the published rows alone."""
    packets = {r.raw for r in f.rows if r.name == "NID_PACKET"}
    if 155 in packets:
        return DELIBERATE, "unknown packet 155, a dummy packet according to the sequences"
    if f.kind != "RADIO" and version[0] == "1" and 0 in packets:
        return DELIBERATE, "packet 0 in a telegram with X = 1, where it is not defined"
    if f.kind != "RADIO" and version == "3.0" and 72 in packets:
        return DELIBERATE, "version above that of the train under test, content is to be ignored; packet 72 does not exist in version 3"
    if f.source.get("contradictions"):
        return INCONSISTENT, "a length field contradicts the rows"
    if other := fits(f):
        return INCONSISTENT, f"the rows have the layout of version {', '.join(other)}, the session has version {version}"
    names = [r.name for r in f.rows]
    if f.kind == "RADIO" and f.rows[0].raw == 157 and not {"Q_STATUS", "Q_STATUSLRBG"} & set(names):
        return INCONSISTENT, "message 157 is printed without its mandatory variable Q_STATUS"
    if f.kind == "LOOP" and version[0] == "2" and 207 in packets:
        return UNRESOLVED, "the step expects packet 207 to be used in version 2; no edition read defines it there"
    if any(r.name == "NID_PACKET" and r.bits != 8 for r in f.rows):
        return INCONSISTENT, "NID_PACKET is printed with a length other than 8 bits"
    if f.kind == "RADIO" and f.rows[0].raw > 127 and "M_ACK" in names:
        return INCONSISTENT, "a train message is printed with the header of a track message"
    if f.kind != "RADIO" and names[names.index("Q_LINK") + 1 if "Q_LINK" in names else 0] != "NID_PACKET":
        return INCONSISTENT, "the first packet is printed without its header"
    if f.kind != "RADIO" and 255 in [r.raw for r in f.rows[:-1] if r.name == "NID_PACKET"]:
        return INCONSISTENT, AFTER
    raise SystemExit(f"{f.id}: no rule fits, {differences(decode_fixture(f), f.rows)}")


def examine(path: Path) -> list[dict]:
    raw, out = None, []
    for f in load_file(path):
        r = decode_fixture(f)
        name = f.id.removeprefix(P)
        known = V320.get(name) or NEW_320.get(name)
        if not known and (r.unsupported or not differences(r, f.rows)):
            continue
        if raw is None:
            doc = json.loads(path.read_text(encoding="utf-8"))
            raw = {v["id"]: v for v in doc["vectors"]}
        if known:
            c = {"class": known[0], "cause": known[1], "step": known[2], "edition_4_0_0": known[3], "in_baseline": name in V320}
        else:
            c = dict(zip(("class", "cause"), cause(f, r.system_version), strict=True))
        c["equal_with_recomputed_lengths"] = repaired(f)
        v = raw[f.id]
        v["source"] = doc["defaults"]["source"] | v["source"]
        out.append(v | {"classification": c, "version": r.system_version, "expect": {"verdict": str(r.verdict), "issues": sorted({i.code for i in r.issues})}})
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__)
        return 2
    paths = [p for folder in argv[:3] for p in sorted(Path(folder).glob("*.json")) if not p.name.startswith("_")]
    with ProcessPoolExecutor() as pool:
        found = [v for part in pool.map(examine, paths, chunksize=16) for v in part]
    listed = {v["id"].removeprefix(P) for v in found}
    if missing := (V320.keys() | NEW_320.keys()) - listed:
        raise SystemExit(f"not found: {sorted(missing)}")
    register, chosen, groups = [], [], set()
    for v in found:
        c, version = v["classification"], v.pop("version")
        edition = v["source"]["edition"]
        register.append([v["id"], edition, version, c["class"], c["cause"], c["equal_with_recomputed_lengths"]])
        group = v["id"] if edition == "3.2.0" else (edition, version, c["cause"])
        if group not in groups:  # every difference of edition 3.2.0, one example of each kind from the others
            groups.add(group)
            chosen.append(v)
    head = {"schema": FIXTURE_SCHEMA, "acknowledgement": "Source: European Union Agency for Railways, ERTMS test sequences SUBSET-076-6-3 versions 2.3.3, 3.2.0 "
            "and 4.0.0. Reproduced in part under the general permission of the Agency (reproduction is authorised, provided the source is acknowledged). "
            "The rows are unchanged, also where they contradict each other; the octets are their concatenation.",
            "defaults": {"origin": "OFFICIAL_VECTOR", "plaintext": True, "authorisation": "published conformance test data, plaintext, used offline"}}  # fmt: skip
    lines = [",\n".join(json.dumps(x, separators=(",", ":"), ensure_ascii=False) for x in part) for part in (chosen, register)]
    Path(argv[3]).write_text(json.dumps(head, indent=1)[:-2] + ',\n "vectors": [\n' + lines[0] + '\n],\n "register": [\n' + lines[1] + "\n]}\n", encoding="utf-8")
    print(f"{len(register)} differences, {len(chosen)} kept as fixtures")
    for key, n in sorted(Counter((r[1], r[3]) for r in register).items()):
        print(*key, n)
    print("equal once the length fields are recomputed:", dict(Counter((r[1], r[5]) for r in register if r[4] == "a length field contradicts the rows")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
