"""System versions, the recorded differences and the few octets that were published as octets."""

import json
import random
from collections import Counter
from pathlib import Path

import pytest
from railproto.bits import BitReader
from railproto.etcs import decode
from railproto.etcs.coverage import defined_outcomes
from railproto.etcs.languages import VERSIONS, language
from railproto.etcs.schema import BALISE_HEADER, OPAQUE, TEXT, TO_TRACK, TO_TRAIN, Repeat, When
from railproto.fixtures import Row, assemble, decode_fixture, differences, load_file
from railproto.model import Verdict

ROOT = Path(__file__).resolve().parents[2]
REGISTER = ROOT / "decoder/fixtures/official-differences.json"


# ---- every definition of every version, written by a second, separate walk over the tables
class Writer:
    """Fills a definition with random values. This tests the walk of the decoder, not the definition itself."""

    def __init__(self, version: str, unit: str, seed: str):
        self.variables, self.unit, self.random = language(version).variables, unit, random.Random(seed)
        self.rows, self.outcomes = [], set()

    def put(self, name: str, value: int | None = None) -> int:
        bits = self.variables[name].bits
        self.rows.append(Row(name, bits, self.random.getrandbits(bits) if value is None else value))
        return self.rows[-1].raw

    def write(self, body: tuple, env: dict, place: str = "", fixed: dict | None = None) -> None:
        for k, item in enumerate(body):
            here = f"{place}{k}"
            if isinstance(item, str):
                following = next((x for x in body[k + 1 :] if isinstance(x, When) and x.name == item), None)
                value = (fixed or {}).get(item)
                if following:  # half of the time the condition holds
                    allowed = sorted(following.values)
                    others = [v for v in range(1 << self.variables[item].bits) if v not in allowed]
                    value = self.random.choice(self.random.choice((allowed, others)))
                if item == "L_TEXT":
                    value = self.random.randrange(4)
                env[item] = self.put(item, value)
            elif isinstance(item, When):
                holds = env[item.name] in item.values
                self.outcomes.add((f"{here} {item.name}", "holds" if holds else "fails"))
                if holds:
                    self.write(item.body, env, f"{here}.")
            elif isinstance(item, Repeat):
                count = self.put("N_ITER", self.random.choice((0, 1, 2)))
                self.outcomes.add((f"{here} N_ITER", ("none", "one", "several")[count]))
                for _ in range(count):
                    self.write(item.body, dict(env), f"{here}.")
            elif item is TEXT:
                for _ in range(env["L_TEXT"]):
                    self.put("X_TEXT")
            elif item is OPAQUE:
                self.rows.append(Row("(undefined content)", 13, self.random.getrandbits(13)))


def set_length(rows: list[Row], name: str, value: int) -> list[Row]:
    return [Row(r.name, r.bits, value) if r.name == name else r for r in rows]


def packet(version, definition, seed):
    w = Writer(version, f"Packet {definition.number}", seed)
    w.write(definition.header + definition.body, {}, fixed={"NID_PACKET": definition.number, "Q_DIR": 1})
    return set_length(w.rows, "L_PACKET", sum(r.bits for r in w.rows)), w.outcomes


def head(version, body, fixed):
    w = Writer(version, "", version)
    w.write(body, {}, fixed=fixed)
    return w.rows


def names(result):
    return [(x.name, x.bit_length, x.raw) for x in result.leaves() if x.kind in ("variable", "opaque")]


def expected(rows):
    return [(r.name, r.bits, None if r.name.startswith("(") else r.raw) for r in rows]


@pytest.mark.parametrize("version", VERSIONS)
def test_every_definition_and_branch_reads_back(version):
    lang, (x, y) = language(version), map(int, version.split("."))
    outcomes = defined_outcomes(lang)
    telegram = head(version, BALISE_HEADER, {"Q_UPDOWN": 1, "M_VERSION": x << 4 | y, "Q_MEDIA": 0, "N_PIG": 0, "N_TOTAL": 0})
    for direction in (TO_TRAIN, TO_TRACK):
        for p in lang.packets(direction).values():
            missing = {o[2:] for o in outcomes["to train" if direction == TO_TRAIN else "to track", f"Packet {p.number}"]}
            for seed in range(400):
                rows, seen = packet(version, p, f"{version} {direction} {p.number} {seed}")
                missing -= seen
                if direction == TO_TRAIN:
                    rows = telegram + rows + ([Row("NID_PACKET", 8, 255)] if p.number != 255 else [])
                    data, bits = assemble(rows)
                    r = decode(data, "BALISE", bit_length=bits)
                else:
                    rows = head(version, lang.messages[136].header, {"NID_MESSAGE": 136}) + rows
                    size = (sum(r.bits for r in rows) + 7) // 8
                    r = decode(assemble(set_length(rows, "L_MESSAGE", size))[0], "RADIO", system_version=version)
                    rows = set_length(rows, "L_MESSAGE", size)
                assert names(r) == expected(rows), (version, p.number, seed)
                assert sum(f.bit_length for f in r.leaves()) == r.bit_length
                if not missing and seed >= 2:
                    break
            assert not missing, (version, p.number)


@pytest.mark.parametrize("version", VERSIONS)
def test_every_message_header_reads_back(version):
    for m in language(version).messages.values():
        rows = head(version, m.header + m.body, {"NID_MESSAGE": m.number})
        rows = set_length(rows, "L_MESSAGE", (sum(r.bits for r in rows) + 7) // 8)
        r = decode(assemble(rows)[0], "RADIO", system_version=version)
        assert names(r) == expected(rows), (version, m.number)
        assert r.title.startswith(f"Message {m.number}:")


# ---- the choice of the version
def balise(raw: int):
    rows = [Row("Q_UPDOWN", 1, 1), Row("M_VERSION", 7, raw), Row("*", 42, 0), Row("NID_PACKET", 8, 255)]
    data, bits = assemble(rows)
    return decode(data, "BALISE", bit_length=bits)


@pytest.mark.parametrize("raw", range(128))
def test_each_value_of_the_version(raw):
    """[SUBSET-026-V400, 7.5.1.79]: versions without a definition are refused, and only 3.1 and later 3.Y are read as newer."""
    version, r = f"{raw >> 4}.{raw & 15}", balise(raw)
    codes = {i.code for i in r.issues}
    if version in VERSIONS:
        assert r.verdict == Verdict.ACCEPTED and not codes & {"VERSION_NEWER", "VERSION_UNSUPPORTED"}
        assert r.specification == ("SUBSET-026-V400" if version in ("2.2", "2.3", "3.0") else "SUBSET-026-V360")
    elif raw >> 4 == 3:
        assert r.verdict == Verdict.ACCEPTED and "VERSION_NEWER" in codes
    else:
        assert r.verdict == Verdict.UNSUPPORTED and "VERSION_UNSUPPORTED" in codes
    assert r.system_version == version


def test_the_same_octets_have_another_meaning_in_another_version():
    """The version is part of the input of a radio message. M_MODE has 4 bits up to 2.1 and 5 bits from 2.2."""
    assert (language("2.1").variables["M_MODE"].bits, language("2.2").variables["M_MODE"].bits) == (4, 5)
    f = next(f for f in load_file(ROOT / "decoder/fixtures/subset-076-6-3-v400-excerpt.json")
             if f.kind == "RADIO" and f.system_version == "3.0" and f.rows[0].raw == 136 and decode_fixture(f).verdict == Verdict.ACCEPTED)  # fmt: skip
    assert not differences(decode(f.data, "RADIO", system_version="3.0"), f.rows)
    assert differences(decode(f.data, "RADIO", system_version="2.1"), f.rows)


# ---- differences between published rows and the decoder
RECORDED = load_file(REGISTER)
DOCUMENT = json.loads(REGISTER.read_text(encoding="utf-8"))
CLASSES = {"DELIBERATE_INVALID_TEST", "PUBLISHED_SOURCE_INCONSISTENCY", "UNSUPPORTED_FEATURE", "DECODER_DEFECT", "AMBIGUOUS_SPECIFICATION", "UNRESOLVED"}


@pytest.mark.parametrize("f", RECORDED, ids=lambda f: f.id)
def test_recorded_difference(f):
    """The published rows stay as printed, the octets are their concatenation, and the decoder reacts as recorded."""
    data, bits = assemble(f.rows)
    assert (data, len(data) * 8 if f.kind == "RADIO" else bits) == (f.data, f.bit_length)
    r = decode_fixture(f)
    assert {"verdict": str(r.verdict), "issues": sorted({i.code for i in r.issues})} == f.expect
    assert f.classification["class"] in CLASSES and f.classification["cause"]
    assert r.unsupported or differences(r, f.rows)
    if r.verdict == Verdict.ACCEPTED and not r.issues:  # accepted in silence only if the rows go on after packet 255
        assert "after packet 255" in f.classification["cause"]


def test_register_of_differences():
    baseline = [v for v in DOCUMENT["vectors"] if v["classification"].get("in_baseline")]
    assert Counter(v["classification"]["class"] for v in baseline) == {"PUBLISHED_SOURCE_INCONSISTENCY": 16, "DELIBERATE_INVALID_TEST": 6, "UNRESOLVED": 1}
    assert len(DOCUMENT["register"]) == len({r[0] for r in DOCUMENT["register"]}) == 222
    assert {r[3] for r in DOCUMENT["register"]} <= CLASSES
    assert {v["id"] for v in DOCUMENT["vectors"]} <= {r[0] for r in DOCUMENT["register"]}


# ---- published as octets, not assembled from rows
def test_packing_of_a_published_datagram():
    """[SUBSET-094-V400, 8.3.4.2.4 and Table 15]. A message of the test facility, not of the ETCS language: it shows that
    values follow each other without gaps, most significant bit first. The two unused bits are ones there."""
    r = BitReader(bytes.fromhex("0100700000001B"))
    assert [r.read(n) for n in (8, 12, 32, 2)] == [1, 7, 1, 2]


def test_published_balise_telegram_of_an_early_layout():
    """[SUBSET-085-V400, Table 23], telegram 1: user data as octets. Its M_VERSION is 0.0, which no SRS that was read defines."""
    data = bytes.fromhex("8010011CD80000 4291D308594D179DD5881A3FFFFFFFFFFFFFFFC0")
    r = decode(data, "BALISE", bit_length=210)
    assert (r.system_version, r.verdict, [i.code for i in r.issues]) == ("0.0", Verdict.UNSUPPORTED, ["VERSION_UNSUPPORTED"])
    assert [f.name for f in r.leaves()] == ["Q_UPDOWN", "M_VERSION", "(undefined content)"]


def test_every_kept_difference_of_the_first_edition_is_in_the_document():
    text = (ROOT / "docs/protocol-decoder/difference-register.md").read_text(encoding="utf-8")
    kept = [v for v in json.loads((ROOT / "decoder/fixtures/official-differences.json").read_text(encoding="utf-8"))["vectors"] if v["id"].split("#")[0].endswith("_v320")]
    assert len(kept) == 27
    for v in kept:
        row = next(line for line in text.splitlines() if v["id"].removeprefix("Subset-076-6-3_").replace("_v320", "") + "`" in line)
        assert v["classification"]["class"] in row
