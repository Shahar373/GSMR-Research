"""The proposed pure functions."""

import dataclasses
import math

import pytest

from s15ref import interface as api

approx = pytest.approx


def test_stationary_low_and_high_speed():
    still = api.mobility_estimate(0, 925e6)
    assert (still.doppler_max_hz, still.doppler_hz, still.coherence_time_s) == (0, 0, None)
    slow, fast = api.mobility_estimate(30, 925e6), api.mobility_estimate(500, 925e6)
    assert slow.wavelength_m == fast.wavelength_m == approx(0.324100, abs=1e-6)
    assert slow.doppler_max_hz == approx(25.7122, abs=1e-4) and fast.doppler_max_hz == approx(428.5373, abs=1e-4)
    assert slow.coherence_time_s / fast.coherence_time_s == approx(500 / 30)


def test_angle_in_degrees():
    assert api.mobility_estimate(250, 1e9, 180).doppler_hz == -api.mobility_estimate(250, 1e9).doppler_max_hz
    assert api.mobility_estimate(250, 1e9, 60).doppler_hz == approx(api.mobility_estimate(250, 1e9).doppler_max_hz / 2)


def test_result_is_immutable_and_repeatable():
    a = api.mobility_estimate(120, 876e6, 45)
    assert a == api.mobility_estimate(120, 876e6, 45)
    with pytest.raises(dataclasses.FrozenInstanceError):
        a.doppler_hz = 0


@pytest.mark.parametrize("args, code, field", [
    ((-1, 1e9), "OUT_OF_RANGE", "speed_kmh"), ((1001, 1e9), "OUT_OF_RANGE", "speed_kmh"), ((1, 0), "OUT_OF_RANGE", "freq_hz"),
    ((1, math.nan), "NOT_A_NUMBER", "freq_hz"), (("1", 1e9), "NOT_A_NUMBER", "speed_kmh"), ((1, 1e9, 361), "OUT_OF_RANGE", "angle_deg"),
    ((True, 1e9), "NOT_A_NUMBER", "speed_kmh"),
])
def test_errors_carry_a_code_and_a_field(args, code, field):
    with pytest.raises(api.InputError) as e:
        api.mobility_estimate(*args)
    assert (e.value.code, e.value.field) == (code, field)


def test_bin_offsets():
    assert [api.bin_offset_hz(k, 8, 800.0) for k in range(8)] == [-400, -300, -200, -100, 0, 100, 200, 300]
    assert api.bin_offset_hz(2, 5, 5.0) == 0
    with pytest.raises(api.InputError):
        api.bin_offset_hz(8, 8, 800.0)


def test_noise_floor_correction_shrinks_with_averaging():
    shifts = [api.noise_floor_db(-90.0, looks) + 90 for looks in (1, 4, 16, 64)]
    assert shifts == sorted(shifts, reverse=True)
    assert shifts[0] == approx(-10 * math.log10(-math.log(0.75)), abs=1e-9)  # exponential distribution
    for looks in (0, 1.5, True):
        with pytest.raises(api.InputError):
            api.noise_floor_db(-90.0, looks)


def test_choice_between_equal_candidates_ignores_rounding_noise():
    for noise in (0.0, 1e-16, -1e-16):
        assert api.choose_max([0.1, 0.7, 0.3, 0.7 + noise]) == 1
    assert api.choose_max([-3.0, -1.0, -1.0 + 1e-9]) == 2
    with pytest.raises(api.InputError):
        api.choose_max([])


def test_counts():
    assert api.counts_agree(9152, 176_000, 9158, 176_000)  # the two versions of the tied equaliser point
    assert not api.counts_agree(9152, 176_000, 10_000, 176_000)
    assert api.counts_agree(0, 100, 0, 100)
    with pytest.raises(api.InputError):
        api.counts_agree(3, 2, 0, 1)
