"""S15-D-01: the result that depends on the NumPy version, and the random streams that do not."""

import math

import pytest
from s15ref.fading import finite_sum_outage
from s15ref.multipath import equalised_error_rate, exact_fit, stable_argmax

np = pytest.importorskip("numpy")
import reproduce_tie as tie  # noqa: E402

STREAM = {"raw": [4656727957289179243, 8491419023140648008],
          "normal": [0.3414394334606786, 0.648907478448583, 1.488556841679134],
          "bits": [0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0]}
H = [v / math.sqrt(0.6**2 + 1 + 0.6**2) for v in (0.6, 1.0, 0.6)]


@pytest.mark.parametrize("db", tie.SNR_DB)
def test_tie_is_exact(db):
    fit = exact_fit(tie.CHANNEL, tie.TAPS, 10 ** (-db / 10))
    assert fit == fit[::-1]  # a symmetric channel makes delay k as good as delay 22 - k, in rational numbers
    assert tie.exact_best(db) == ([10, 12] if db in (0, 10, 12) else [11])


@pytest.mark.parametrize("db", tie.SNR_DB)
def test_plain_argmax_is_right_only_up_to_the_tie(db):
    scores = tie.numpy_scores(db)
    assert int(np.argmax(scores)) in tie.exact_best(db)
    assert stable_argmax(scores.tolist()) == tie.exact_best(db)[0]  # the same on every version and processor


def test_tied_delays_have_the_same_error_rate():
    a, b = (equalised_error_rate(H, 21, 10**1.2, delay=d) for d in (10, 12))
    assert a == pytest.approx(b, rel=1e-10) and a == pytest.approx(0.0529331, rel=1e-5)


def test_tie_rule_ignores_errors_of_the_size_of_rounding():
    rng = np.random.default_rng(15)
    exact = [float(v) for v in exact_fit(tie.CHANNEL, tie.TAPS, 0.1)]
    noisy = [[v * (1 + e) for v, e in zip(exact, row)] for row in rng.normal(0, 3e-16, (300, len(exact)))]
    assert {max(range(len(n)), key=n.__getitem__) for n in noisy} == {10, 12}
    assert {stable_argmax(n) for n in noisy} == {10}


def test_random_stream_is_the_one_behind_the_saved_results():
    """PCG64 and SeedSequence promise a fixed stream; the distributions do not (NEP 19), so a few values are pinned here."""
    g = np.random.default_rng(np.random.SeedSequence([15, 7]))
    assert g.bit_generator.random_raw(2).tolist() == STREAM["raw"]
    assert g.standard_normal(3) == pytest.approx(STREAM["normal"], rel=1e-14)
    assert g.integers(0, 2, 12).tolist() == STREAM["bits"]


def test_labels_of_the_laboratory_can_collide():
    """S15-D-05. The label words of rng_for are concatenated by SeedSequence, so their borders are lost."""
    def stream(*labels):
        words = [int.from_bytes(str(x).encode(), "little") for x in labels]
        return np.random.SeedSequence([1, *words]).generate_state(4).tolist()

    assert stream("abcd", "e") == stream("abcde")
    assert stream("ab") == stream("ab\0")
    assert stream("abc", "e") != stream("abce")  # only whole 32-bit words lose their border
    assert stream(0) != stream(0.0)  # equal numbers, different streams


def test_a_finite_sum_of_waves_fades_less_deeply():
    """S15-D-12, on eight waves, where the effect is large enough to count."""
    n = 1_000_000
    phases = np.random.default_rng(15).uniform(0, 2 * np.pi, (8, n))
    share = float((np.abs(np.exp(1j * phases).sum(axis=0)) ** 2 / 8 < 0.1).mean())
    rayleigh, predicted = -math.expm1(-0.1), finite_sum_outage(0.1, 8)
    sigma = math.sqrt(predicted * (1 - predicted) / n)
    assert abs(share - predicted) < 5 * sigma < 0.3 * (rayleigh - predicted)
    assert finite_sum_outage(0.1, 10**9) == pytest.approx(rayleigh)
