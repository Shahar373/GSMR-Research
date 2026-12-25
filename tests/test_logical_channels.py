"""Layout of logical channels, compared with values typed in from the standards.

The expected numbers are copied from TS-100908 (05.02) clause 7 and TS-101503 (04.18) clause 10.5.2.32,
or counted by hand from the list of combinations in 6.4.1. They are not taken from the model.
"""
import pytest

from gsmr_lab import logical_channels as lc

# idle frames per 52, 51, 26 ... frames, counted by hand: (downlink idle, downlink period, uplink idle, uplink period)
HAND_COUNT = {
    "i": (1, 26, 1, 26), "ii": (0, 26, 0, 26), "iii": (0, 26, 0, 26), "iv": (1, 51, 0, 51), "v": (1, 51, 0, 51),
    "vi": (11, 51, 0, 51), "vii": (3, 51, 3, 51), "viii": (1, 26, 1, 26), "ix": (1, 26, 1, 26), "x": (1, 26, 1, 1),
    "xi": (2, 52, 2, 52), "xii": (2, 52, 2, 52), "xiii": (2, 52, 2, 52), "xiv": (38, 52, 38, 52), "xv": (40, 52, 38, 52),
    "xvi": (50, 52, 1, 1), "xvii": (0, 52, 2, 52), "xviii": (1, 26, 1, 26), "xix": (1, 26, 1, 26), "xx": (1, 26, 1, 26),
    "xxi": (1, 26, 2, 26), "xxii": (0, 52, 2, 52), "xxiii": (2, 52, 2, 52), "xxiv": (1, 26, 1, 26),
}


def test_all_permitted_combinations_are_modelled():
    assert list(lc.COMBINATIONS) == list(HAND_COUNT)
    assert len(lc.COMBINATIONS) == 24


@pytest.mark.parametrize("name", HAND_COUNT)
def test_combination_has_no_collision_and_the_expected_idle_frames(name):
    want = HAND_COUNT[name]
    for tn in lc.COMBINATIONS[name][1]:
        for direction, idle, per in ((lc.DOWN, *want[:2]), (lc.UP, *want[2:])):
            period, use = lc.layout(name, direction, tn)
            assert max(len(v) for v in use.values()) <= 1, (name, direction, tn)
            got, period = lc.idle_share(name, direction, tn)
            assert got * per == idle * period


def test_combinations_iv_and_v_live_on_time_slot_0_only():
    for name in ("iv", "v"):
        with pytest.raises(ValueError):
            lc.layout(name, lc.DOWN, 2)


@pytest.mark.parametrize("channel, sub, direction, tn, first_and_last", [
    ("SDCCH/4", 0, "D", 0, (22, 25)), ("SDCCH/4", 3, "U", 0, (0, 3)), ("SDCCH/4", 2, "U", 0, (47, 50)),
    ("SACCH/C4", 2, "D", 0, (93, 96)), ("SACCH/C4", 0, "U", 0, (57, 60)), ("SACCH/C4", 3, "U", 0, (10, 13)),
    ("SDCCH/8", 7, "D", 1, (28, 31)), ("SDCCH/8", 0, "U", 1, (15, 18)), ("SDCCH/8", 7, "U", 1, (43, 46)),
    ("SACCH/C8", 4, "D", 1, (83, 86)), ("SACCH/C8", 4, "U", 1, (98, 101)), ("SACCH/C8", 5, "U", 1, (0, 3)),
])
def test_dedicated_channel_blocks(channel, sub, direction, tn, first_and_last):
    (block,) = lc.mapping(channel, sub, direction, tn)[1]
    assert (block[0], block[-1]) == first_and_last


def test_sacch_rotates_with_the_time_slot():
    assert [lc.sacch_frames(tn)[0] for tn in range(8)] == [12, 25, 38, 51, 64, 77, 90, 103]
    assert lc.sacch_frames(2) == (38, 64, 90, 12)
    assert lc.sacch_frames(7, sub=0) == (90, 12, 38, 64)
    assert lc.sacch_frames(3, sub=1) == (51, 77, 103, 25)


def test_cell_broadcast_replaces_sdcch_number_2():
    assert lc.mapping("CBCH", None, "D", 0, combined=True)[1] == lc.mapping("SDCCH/4", 2, "D", 0)[1]
    assert lc.mapping("CBCH", None, "D", 0)[1] == lc.mapping("SDCCH/8", 2, "D", 0)[1]
    assert [tn for tn in range(8) if lc.mapping("CBCH", None, "D", tn)] == [0, 1, 2, 3]  # Table 3


def test_notification_channel_shares_blocks_0_to_6_of_time_slot_0():
    paging = lc.mapping("PCH", None, "D", 0)[1]
    nch = lc.mapping("NCH", None, "D", 0)[1]
    assert nch == paging[:7] and (nch[0][0], nch[-1][-1]) == (6, 39)
    assert all(lc.mapping("NCH", None, "D", tn) is None for tn in range(1, 8))
    assert len(lc.mapping("NCH", None, "D", 0, combined=True)[1]) == 3


def test_nch_position_code():
    table = {0: (1, 0), 6: (1, 6), 7: (2, 0), 12: (2, 5), 13: (3, 0), 17: (3, 4), 18: (4, 0), 21: (4, 3), 22: (5, 0), 24: (5, 2),
             25: (6, 0), 26: (6, 1), 27: (7, 0)}
    assert {v: lc.nch_position(v) for v in table} == table
    assert all(lc.nch_position(v) is None for v in (None, 28, 29, 30, 31))
    assert [v for v in range(32) if lc.nch_position(v, combined=True)] == [0, 1, 7]


def test_every_nch_position_fits_into_the_blocks_that_can_be_reserved():
    # 6.5.1 vii: contiguous blocks reserved for access grants. BS_AG_BLKS_RES is at most 7, or 2 when combined
    assert max(map(lc.reserved_blocks_for, lc.NCH_POSITIONS)) == 7
    runs = [(n, first) for n in range(1, 4) for first in range(3) if n + first <= 2]
    assert sorted(runs) == sorted(p for v in range(32) if (p := lc.nch_position(v, combined=True)))


def test_paging_blocks_left():
    assert [lc.paging_blocks(n) for n in range(8)] == [9, 8, 7, 6, 5, 4, 3, 2]
    assert [lc.paging_blocks(n, combined=True) for n in range(3)] == [3, 2, 1]
    with pytest.raises(ValueError):
        lc.paging_blocks(3, combined=True)


def test_calls_in_one_notification():
    # 160 bits: 4 x 38 = 152, 2 x 63 = 126, 1 x 128
    assert [lc.calls_per_notification(d) for d in ("none", "not hopping", "frequency short list")] == [4, 2, 1]
