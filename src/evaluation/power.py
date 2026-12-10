"""Analytic minimum detectable effect (preregistration Section 6a; species-agnostic)."""

from __future__ import annotations

import numpy as np
from scipy.stats import norm

ALPHA_WORST_HOLM = 0.05 / 4  # one-sided, worst-case Holm level of the 4 primary tests
POWER = 0.80


def mde(sd_boot: float, sd_shuf: float, n_shuffles: int, alpha: float = ALPHA_WORST_HOLM, power: float = POWER) -> float:
    """MDE = (z_{1-alpha} + z_{power}) * sqrt(SD_boot^2 + SD_shuf^2 / S)."""
    return float((norm.ppf(1 - alpha) + norm.ppf(power)) * np.sqrt(sd_boot**2 + sd_shuf**2 / n_shuffles))


def rms(values) -> float:
    """Root mean square (pools standard deviations across splits)."""
    v = np.asarray(values, float)
    return float(np.sqrt(np.mean(v**2)))
