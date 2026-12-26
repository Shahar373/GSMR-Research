"""The contract with the desktop application: positions in bits, both directions of the selection, texts, provenance.

The positions in the first tests were counted by hand from the rows of the fixtures, not taken from the decoder.
"""

import json
import re
from pathlib import Path

import pytest
from railproto.fixtures import decode_fixture, load_file
from railproto.inspector import INSPECTION_SCHEMA, NOTICE, PARSERS, STATES, Inspection, document
from railproto.voice import uuie

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "decoder/fixtures"
FIXTURES = [f for name in sorted(FOLDER.glob("*.json")) for f in load_file(name)]
SAMPLE = FIXTURES[::7] + load_file(FOLDER / "lab-etcs.json")
CATALOGUE = {x["id"]: x for x in json.loads((ROOT / "standards/catalog.json").read_text(encoding="utf-8"))["entries"]}


def open_lab(ident):
    return Inspection(decode_fixture(next(f for f in FIXTURES if f.id == ident)))


def nodes(view, name):
    return [n for n in view.nodes if n.field.name == name]


def both_ways(view, node, start, length):
    """Tree to bits, bits to tree, and the marks in the octets."""
    assert view.bits_of(node.id) == (start, start + length)
    assert view.node_for_bits(start, start + length) == node.id
    for bit in range(start, start + length):  # a click on any single bit
        assert view.node_for_bits(bit, bit + 1) == node.id
    marked = [8 * octet + k for octet, mask in view.marks_of(node.id) for k in range(8) if mask >> (7 - k) & 1]
    assert marked == list(range(start, start + length))


# ---- the layouts named in the contract
def test_fields_that_share_one_octet():
    """Q_UPDOWN and M_VERSION fill octet 0; Q_MEDIA, N_PIG, N_TOTAL and one bit of M_DUP fill octet 1."""
    view = open_lab("lab-p27-categories")
    for name, start, length in (("Q_UPDOWN", 0, 1), ("M_VERSION", 1, 7), ("Q_MEDIA", 8, 1), ("N_PIG", 9, 3), ("N_TOTAL", 12, 3), ("M_DUP", 15, 2)):
        both_ways(view, nodes(view, name)[0], start, length)
    assert [view.nodes[n].field.name for n in view.nodes_in_octets(1, 2)] == ["Q_MEDIA", "N_PIG", "N_TOTAL", "M_DUP"]
    assert view.marks_of(nodes(view, "N_PIG")[0].id) == [(1, 0b01110000)]


def test_fields_that_cross_octets():
    """M_MCOUNT has 8 bits from bit 17, NID_C 10 bits from bit 25, NID_BG 14 bits from bit 35."""
    view = open_lab("lab-p27-categories")
    for name, start, length, octets in (("M_MCOUNT", 17, 8, (2, 4)), ("NID_C", 25, 10, (3, 5)), ("NID_BG", 35, 14, (4, 7))):
        node = nodes(view, name)[0]
        both_ways(view, node, start, length)
        assert view.octets_of(node.id) == octets
    assert view.marks_of(nodes(view, "NID_C")[0].id) == [(3, 0b01111111), (4, 0b11100000)]


def test_packets_that_do_not_start_at_an_octet():
    """The header has 50 bits. A field inside the packet keeps its own first bit, and the end of the data is not aligned."""
    view = open_lab("lab-p27-categories")
    packet = nodes(view, "Packet 27")[0]
    assert view.bits_of(packet.id)[0] == 50 and view.result.bit_length % 8
    both_ways(view, nodes(view, "L_PACKET")[0], 60, 13)
    assert view.node_for_bits(view.result.bit_length - 1, view.result.bit_length + 1) is None
    element = Inspection(uuie.decode(bytes.fromhex("7e09000500" + "09048d05090c")))
    character = nodes(element, "Character")
    both_ways(element, character[0], 62, 8)  # header 3, tag 5 without number 2, tag and length 2 octets; then 6 bits of flag and length


def test_conditional_fields():
    """NC_CDDIFF exists only for Q_DIFF = 0 and NC_DIFF only for the other values."""
    view = open_lab("lab-p27-categories")
    kinds = [n.field.raw for n in nodes(view, "Q_DIFF")]
    assert kinds == [0, 1] and len(nodes(view, "NC_CDDIFF")) == 1 and len(nodes(view, "NC_DIFF")) == 1
    for q, name in zip(nodes(view, "Q_DIFF"), ("NC_CDDIFF", "NC_DIFF"), strict=True):
        assert view.nodes[view.node_for_bits(q.field.bit_end, q.field.bit_end + 1)].field.name == name


def test_repeated_and_nested_fields():
    """Packet 27: section 1 has two entries. Selecting one entry must not select the other, and the index says which it is."""
    view = open_lab("lab-p27-categories")
    speeds = nodes(view, "V_DIFF")
    assert [n.field.index for n in speeds] == [(1, 1), (1, 2)] and [n.field.value for n in speeds] == [120, 80]
    for n in speeds:
        both_ways(view, n, n.field.bit_offset, 7)
        chain, k = [], n.id
        while k is not None:
            chain.append(view.nodes[k].field.name)
            k = view.nodes[k].parent
        assert chain[1:] == [f"[{n.field.index[1]}]", "[1]", "Packet 27"]
    first, second = (view.nodes[n.parent] for n in speeds)
    assert first.field.bit_end == second.field.bit_offset
    whole = view.node_for_bits(first.field.bit_offset, second.field.bit_end)  # both entries: the section that holds them
    assert view.nodes[whole].field.name == "[1]" and view.nodes[whole].level == first.level - 1


def test_selection_over_all_kinds_of_fixtures():
    for f in SAMPLE:
        view = Inspection(decode_fixture(f))
        position = 0
        for n in view.nodes:
            field, back = n.field, view.nodes[view.node_for_bits(*view.bits_of(n.id))].field
            assert (back.bit_offset, back.bit_end) == (field.bit_offset, field.bit_end)
            marks = view.marks_of(n.id)
            assert sum(m.bit_count() for _, m in marks) == field.bit_length and (marks[0][0], marks[-1][0] + 1) == view.octets_of(n.id)
            if not field.children:
                assert field.bit_offset == position and view.node_for_bits(position, position + 1) == n.id
                position = field.bit_end
        assert position == view.result.bit_length  # no gap and no overlap


# ---- the document
TOP = {"schema", "notice", "provenance", "protocol", "container", "title", "version", "verdict", "severity", "hex", "bit_length", "nodes", "issues"}
NODE = {"id", "parent", "level", "name", "kind", "state", "index", "bit_offset", "bit_length", "clause", "en", "he"}
LEAF = {"raw_bits", "value", "unit", "meaning", "display"}
ISSUE = {"code", "severity", "bit_offset", "bit_length", "detail", "clause", "node"}


def test_document_has_exactly_the_agreed_keys():
    for f in SAMPLE:
        d = json.loads(json.dumps(document(f)))
        assert set(d) == TOP and d["schema"] == INSPECTION_SCHEMA and d["notice"] == NOTICE
        assert set(d["provenance"]) == {"id", "origin", "authorisation", "source", "adapted", "note", "classification"}
        assert d["provenance"]["origin"] in ("OFFICIAL_VECTOR", "PUBLISHED_EXAMPLE", "LAB_GENERATED") and d["provenance"]["source"]["document"]
        assert set(d["version"]) == {"system", "specification", "supported"} and d["version"]["supported"] == (d["verdict"] != "UNSUPPORTED")
        stream = "".join(f"{b:08b}" for b in bytes.fromhex(d["hex"]))
        for k, n in enumerate(d["nodes"]):
            assert n["id"] == k and set(n) in (NODE, NODE | LEAF) and n["state"] in STATES
            assert n["parent"] is None or n["parent"] < k and n["level"] == d["nodes"][n["parent"]]["level"] + 1
            if "raw_bits" in n:
                assert n["raw_bits"] == stream[n["bit_offset"] : n["bit_offset"] + n["bit_length"]]
                assert n["en"] and re.search("[\u05d0-\u05ea]", n["he"])
                assert n["clause"].split(",")[0] in CATALOGUE
        for i in d["issues"]:
            assert set(i) == ISSUE and i["severity"] in ("ERROR", "WARNING", "INFO") and (i["node"] is None or i["node"] < len(d["nodes"]))


def test_unsupported_and_unread_parts_have_their_own_state():
    def states(ident):
        d = document(next(f for f in FIXTURES if f.id == ident))
        return d, {n["name"]: n["state"] for n in d["nodes"]}

    d, s = states("lab-version-4")
    assert d["verdict"] == "UNSUPPORTED" and not d["version"]["supported"] and s["(undefined content)"] == "UNSUPPORTED"
    d, s = states("lab-p44-to-train")  # accepted, but one part has no public definition
    assert d["verdict"] == "ACCEPTED" and s["(undefined content)"] == "UNSUPPORTED" and s["NID_XUSER"] == "OK"
    d, s = states("lab-spare-scale")
    assert d["verdict"] == "REJECTED" and s["Q_SCALE"] == "INVALID" and d["nodes"][d["issues"][0]["node"]]["name"] == "Q_SCALE"


def test_large_values_survive_json():
    d = document(next(f for f in FIXTURES if f.id == "lab-m159-version-2-0"))
    n = next(n for n in d["nodes"] if n["name"] == "NID_RADIO")
    assert int(n["raw_bits"], 2) == 11065344362832461823 > 2**53


@pytest.mark.parametrize("f", [f for f in SAMPLE if f.kind != "RADIO" or f"ETCS-RADIO-{f.system_version}" in PARSERS][::3], ids=lambda f: f.id)
def test_parsers_need_nothing_but_the_octets(f):
    """The registry of the desktop application passes octets only. Unused bits of the last octet then follow the telegram."""
    name = f"ETCS-{f.kind}" + (f"-{f.system_version}" if f.kind == "RADIO" else "")
    view, result = PARSERS[name].parse(f.data), decode_fixture(f)
    direct = [(x.name, x.bit_offset, x.bit_length) for x in result.walk() if not x.children and x.valid and x.kind == "variable"]
    assert [(x.key, x.source.bit_offset, x.source.bit_length) for x in view.walk() if not x.children and x.valid and x.source.kind == "variable"][: len(direct)] == direct
    assert set(PARSERS[name].__class__.__dataclass_fields__) >= {"container", "basis"}
