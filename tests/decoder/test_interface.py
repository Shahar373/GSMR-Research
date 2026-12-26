"""Stable interfaces for the desktop application: JSON, selection in both directions, replay records and command line."""

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from railproto.__main__ import main
from railproto.fixtures import FixtureError, decode_fixture, load_file, load_fixture
from railproto.inspector import Inspection, wire_view
from railproto.records import Record, timeline
from railproto.render import bitdump, hexdump, tree

ROOT = Path(__file__).resolve().parents[2]
EXCERPT = ROOT / "decoder/fixtures/subset-076-6-3-excerpt.json"
LAB = ROOT / "decoder/fixtures/lab-etcs.json"
FIXTURES = load_file(EXCERPT) + load_file(LAB)


def one(ident):
    return next(f for f in FIXTURES if f.id == ident)


def test_json_carries_everything_the_inspector_shows():
    d = json.loads(decode_fixture(one("lab-p27-categories")).to_json())
    assert d["schema"] == "railproto-result/1" and d["verdict"] == "ACCEPTED" and d["system_version"] == "2.1"
    packet = d["fields"][1]
    v = next(c for c in packet["children"] if c["name"] == "V_STATIC")
    assert v == {
        "name": "V_STATIC", "kind": "variable", "bit_offset": 90, "bit_length": 7, "offset": 11, "length": 2, "index": [], "valid": True,
        "clause": "SUBSET-026-V360, 7.5.1.171", "label": v["label"], "label_he": v["label_he"], "raw": 32, "raw_bits": "0100000", "value": 160,
        "unit": "km/h", "meaning": "", "display": "160 km/h",
    }  # fmt: skip
    assert v["label"] and any("\u05d0" <= c <= "\u05ea" for c in v["label_he"])


def test_every_field_has_a_clause_and_both_languages():
    for f in FIXTURES:
        for x in decode_fixture(f).leaves():
            assert x.label and x.label_he
            assert x.kind != "variable" or re.match(r"SUBSET-026-V(230|360|400), (7\.5|6\.5|8\.\d)", x.clause)


def test_selection_in_both_directions():
    for f in FIXTURES[::6]:
        i = Inspection(decode_fixture(f))
        for n in i.nodes:
            start, end = i.bits_of(n.id)
            back = i.nodes[i.node_for_bits(start, end)].field
            assert (back.bit_offset, back.bit_end) == (start, end)  # a node or its only child
            if not n.field.children:
                assert i.node_for_bits(start, end) == n.id
                assert n.id in i.nodes_in_octets(*i.octets_of(n.id))
        assert i.node_for_bits(0, f.bit_length + 1) is None and i.node_for_bits(3, 3) is None


def test_issue_belongs_to_its_field():
    i = Inspection(decode_fixture(one("lab-spare-scale")))
    node = next(n for n in i.nodes if n.field.name == "Q_SCALE")
    assert not node.field.valid and [x.code for x in i.issues_of(node.id)] == ["INVALID_VALUE"]


def test_wire_view_has_the_attributes_the_analyser_reads():
    r = decode_fixture(one("lab-p27-categories"))
    v = wire_view(r)
    assert v.severity == "OK"
    for f in v.walk():
        assert isinstance(f.key, str) and isinstance(f.value, str) and isinstance(f.unit, str) and isinstance(f.valid, bool)
        assert 0 <= f.offset < f.end <= len(r.data) and f.end == f.offset + f.length
    speed = next(f for f in v.walk() if f.key == "V_STATIC")
    assert (speed.value, speed.unit) == ("160", "km/h")
    assert v.field_at(speed.offset) is not None and v.field_at(10**6) is None


def test_records_replay_the_octets():
    records = list(timeline(FIXTURES))
    lines = [r.to_json() for r in records]
    again = [Record.from_json(line) for line in lines]
    assert again == records and {r.direction for r in records} == {"DL", "UL", "SYS"}
    for f, r in zip(FIXTURES, again, strict=True):
        assert r.decoded().to_json() == decode_fixture(f).to_json()
    assert all("V_STATIC" not in line and "verdict" not in line for line in lines)  # no prepared results
    for bad in ("{}", "[]", lines[0].replace("OFFICIAL_VECTOR", "LIVE")):
        with pytest.raises(ValueError):
            Record.from_json(bad)


BASE = {"id": "x", "plaintext": True, "authorisation": "own data", "origin": "LAB_GENERATED", "source": {"document": "bench"}, "kind": "RADIO",
        "bit_length": 8, "hex": "03"}  # fmt: skip


@pytest.mark.parametrize("change", [{"plaintext": False}, {"plaintext": None}, {"authorisation": " "}, {"origin": "CAPTURE"}, {"source": {}},
                                    {"bit_length": 9}, {"hex": "zz"}, {"bit_length": True}])  # fmt: skip
def test_input_without_declared_origin_is_refused(change):
    load_fixture(BASE)
    with pytest.raises(FixtureError):
        load_fixture(BASE | change)


def test_text_views():
    f = one("lab-v11-p206")
    assert hexdump(f.data).startswith("0000  91 ")
    assert bitdump(b"\xa5\xf0", 12) == "    0  10100101 1111...."
    assert "INVALID" in tree(decode_fixture(one("lab-spare-scale")))
    assert "תוצאה: תקין" in tree(decode_fixture(one("lab-p27-categories")), "he")


def test_command_line(capsys):
    assert main(["decode", str(LAB), "--id", "lab-p27-categories", "--bits"]) == 0
    assert "160 km/h" in capsys.readouterr().out
    assert main(["decode", str(LAB), "--id", "lab-version-4", "--json"]) == 3
    assert json.loads(capsys.readouterr().out)["verdict"] == "UNSUPPORTED"
    assert main(["decode", str(LAB), "--id", "nothing"]) == 2
    assert main(["octets", "--container", "BALISE", "--origin", "LAB_GENERATED", "--source", "test", one("lab-p90-other-country").data.hex()]) == 0
    assert main(["octets", "--container", "BALISE", "--origin", "LAB_GENERATED", "--source", "test", one("lab-p90-other-country").data.hex(" ")]) == 0
    assert "Packet 90" in capsys.readouterr().out
    assert main(["replay", str(LAB)]) == 0
    assert len(capsys.readouterr().out.splitlines()) == len(load_file(LAB))


def test_core_uses_the_standard_library_only():
    """No user interface, network, serial, radio or audio device module can be reached from the decoder."""
    allowed = {"__future__", "argparse", "array", "collections", "dataclasses", "enum", "functools", "importlib", "json", "math", "pathlib", "re", "sys", "typing"}
    for p in (ROOT / "decoder/railproto").rglob("*.py"):
        if "voice" in p.parts:
            continue
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) and not node.level else []
            assert {n.split(".")[0] for n in names} <= allowed, (p.name, names)
    code = "import sys; import railproto.inspector, railproto.records, railproto.render; print([m for m in ('socket', 'numpy', 'PySide6', 'sqlite3') if m in sys.modules])"
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT / "decoder", capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]"
