"""Itemised link budgets and shadowing-limited coverage probability."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.special import erfcx, erf
from scipy.stats import norm

from .receiver import noise_power_dbm
from .units import finite, non_negative, positive


@dataclass(frozen=True)
class LinkBudget:
    """All levels in dBm, gains in dBi, losses and margins in dB (>= 0)."""

    tx_power_dbm: float
    tx_gain_dbi: float
    rx_gain_dbi: float
    path_loss_db: float
    bandwidth_hz: float
    noise_figure_db: float
    required_snr_db: float
    tx_feeder_loss_db: float = 0.0
    rx_feeder_loss_db: float = 0.0
    penetration_loss_db: float = 0.0
    fading_margin_db: float = 0.0
    shadowing_margin_db: float = 0.0
    interference_margin_db: float = 0.0

    def __post_init__(self):
        for name, value in self.__dict__.items():
            finite(name, value)
            if name.endswith(("loss_db", "margin_db", "figure_db")):
                non_negative(name, value)
        positive("bandwidth_hz", self.bandwidth_hz)

    @property
    def eirp_dbm(self):
        return self.tx_power_dbm - self.tx_feeder_loss_db + self.tx_gain_dbi

    @property
    def rx_power_dbm(self):
        return (self.eirp_dbm - self.path_loss_db - self.penetration_loss_db
                + self.rx_gain_dbi - self.rx_feeder_loss_db)

    @property
    def noise_dbm(self):
        return float(noise_power_dbm(self.bandwidth_hz, self.noise_figure_db))

    @property
    def snr_db(self):
        return self.rx_power_dbm - self.noise_dbm

    @property
    def total_margin_db(self):
        return self.fading_margin_db + self.shadowing_margin_db + self.interference_margin_db

    @property
    def residual_db(self):
        """Margin left after the requirement and every planned margin."""
        return self.snr_db - self.required_snr_db - self.total_margin_db

    @property
    def max_path_loss_db(self):
        """Path loss at which ``residual_db`` is zero."""
        return self.path_loss_db + self.residual_db

    def items(self):
        """Signed contributions, in signal order, that sum to ``residual_db``."""
        return [
            ("Transmit power", self.tx_power_dbm), ("Transmit feeder", -self.tx_feeder_loss_db),
            ("Transmit antenna", self.tx_gain_dbi), ("Path loss", -self.path_loss_db),
            ("Penetration", -self.penetration_loss_db), ("Receive antenna", self.rx_gain_dbi),
            ("Receive feeder", -self.rx_feeder_loss_db), ("Noise floor", -self.noise_dbm),
            ("Required SNR", -self.required_snr_db), ("Fading margin", -self.fading_margin_db),
            ("Shadowing margin", -self.shadowing_margin_db),
            ("Interference margin", -self.interference_margin_db),
        ]


def shadowing_margin_db(probability, sigma_db):
    """Margin giving ``probability`` of adequate median level at one location."""
    if not 0 < probability < 1:
        raise ValueError("probability must lie in (0, 1)")
    return float(norm.ppf(probability) * non_negative("sigma_db", sigma_db))


def edge_probability(margin_db, sigma_db):
    return norm.cdf(np.asarray(margin_db, float) / positive("sigma_db", sigma_db))


def disc_coverage(margin_db, sigma_db, exponent):
    """Area probability in a circular cell (Jakes / Reudink)."""
    a = -float(margin_db) / (np.sqrt(2) * sigma_db)
    b = 10 * exponent * np.log10(np.e) / (np.sqrt(2) * sigma_db)
    # exp((1-2ab)/b^2)[1-erf((1-ab)/b)] written with erfcx to avoid overflow.
    z = (1 - a * b) / b
    return float(0.5 * (1 - erf(a) + np.exp((1 - 2 * a * b) / b**2 - z**2) * erfcx(z)))


def track_coverage(margin_db, sigma_db, exponent, near_fraction=0.02, n=20_001):
    """Covered fraction of a straight track from near_fraction*R to R.

    Uniform weighting along the line, which is the relevant average for a
    railway; the disc formula weights the cell edge more heavily.
    """
    x = np.linspace(near_fraction, 1.0, n)
    p = norm.cdf((float(margin_db) - 10 * exponent * np.log10(x)) / sigma_db)
    return float(np.trapezoid(p, x) / (1 - near_fraction))
