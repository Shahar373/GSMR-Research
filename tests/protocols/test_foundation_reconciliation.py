"""The identifier map, and the arithmetic used when the foundation's conclusions are compared with newer texts."""

import json

import pytest
import source_id_map as sim

FOUNDATION, S3 = sim.load()
F_BY_ID = {e["id"]: e for e in FOUNDATION}
S_BY_ID = {s["id"]: s for s in S3}
MAP = json.loads(sim.MAP_JSON.read_text(encoding="utf-8"))


def test_map_uses_only_identifiers_that_exist():
    """Entries added to the foundation later are allowed; `source_id_map.py check` reports them."""
    assert {x["foundation_id"] for x in MAP["links"]} | set(MAP["foundation_only"]) <= set(F_BY_ID)
    assert {x["s3_id"] for x in MAP["links"]} <= set(S_BY_ID)


def test_every_s3_source_is_either_linked_or_listed_as_unmatched():
    linked = {x["s3_id"] for x in MAP["links"]}
    assert linked.isdisjoint(MAP["s3_only"])
    assert linked | set(MAP["s3_only"]) == set(S_BY_ID)


def test_no_pair_is_listed_twice():
    pairs = [(x["foundation_id"], x["s3_id"]) for x in MAP["links"]]
    assert len(pairs) == len(set(pairs))


def test_identical_files_also_agree_on_number_and_version():
    """A shared hash under two different labels would mean that one catalogue is wrong."""
    same = [x for x in MAP["links"] if x["relation"] == "SAME_FILE"]
    assert same
    for x in same:
        f, s = F_BY_ID[x["foundation_id"]], S_BY_ID[x["s3_id"]]
        assert f["sha256"] == s["pdf_sha256"]
        assert sim.edition(f["version"]) == sim.edition(s["version"]), x
        if x["foundation_id"] != "EIRENE-FRS":
            assert sim.document_number(f["identifier"]) == sim.document_number(s["number"]), x


def test_markdown_view_matches_the_data():
    assert sim.MAP_MD.read_text(encoding="utf-8") == sim.render(MAP)


@pytest.mark.parametrize(
    ("number", "equivalent", "expected"),
    [
        ("TS 100 911", "GSM 05.08", (5, 8)),
        ("ETSI TS 145 008", "3GPP TS 45.008", (5, 8)),
        ("TS 123 060", None, (3, 60)),
        ("TS 101 350", "GSM 03.64", (3, 64)),
        ("TS 143 064", None, (3, 64)),
        ("SUBSET-093", None, None),
        ("TS 103 368", None, None),
    ],
)
def test_specification_number_survives_renumbering(number, equivalent, expected):
    assert sim.specification(number, equivalent) == expected


@pytest.mark.parametrize(("a", "b"), [("V8.4.0", "8.4.0"), ("5.0", "5"), ("1.0.0", "1")])
def test_equal_editions(a, b):
    assert sim.edition(a) == sim.edition(b) is not None


def test_different_editions_are_never_called_the_same():
    f = {"id": "X", "identifier": "UNISIG SUBSET-093", "alternative_identifier": None, "version": "2.3.0", "sha256": None}
    s = {"id": "Y", "number": "SUBSET-093", "version": "4.0.0", "pdf_sha256": "0" * 64}
    assert sim.compare(f, s) == ("OTHER_EDITION", "2.3.0 and 4.0.0")


# --- arithmetic behind PDA-DAT-022 and PDA-DAT-027 -------------------------------------------------------------------


def test_two_octets_do_not_matter_for_the_transfer_delay():
    seconds = 2 * 10 / 4800  # ten line bits per octet at 4.8 kbit/s
    frame = 28 * 10 / 4800
    assert frame == pytest.approx(0.0583, abs=1e-4)  # the figure in O-2475 v4.0.0
    assert seconds == pytest.approx(0.0042, abs=1e-4)
    assert seconds / 0.5 < 0.01


def violation(spacing: float, interruption: float = 1.0, recovery: float = 7.0) -> bool:
    """O-2475 v4.0.0, 3.5 and 6.2, for equal interruptions at equal spacing only. Monitoring ends once 7 s without errors
    are found. With equal spacing every gap is the same, so either the first gap is long enough or none is."""
    return spacing - interruption < recovery


def test_handover_spacing_against_both_editions():
    spacing = 2000 / (350 / 3.6)
    assert spacing == pytest.approx(20.6, abs=0.05)
    assert spacing - 1.0 < 20  # v2.3.0: the 95 % figure for the error-free period is not reached
    assert not violation(spacing)  # v4.0.0 test method: no violation from handovers alone
    assert violation(7.9) and not violation(8.0)
