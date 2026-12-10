"""Stimulus-triggered average maps (STAMs) and correlations (species-agnostic).

Reproduces Creamer et al.'s measured STAM (``lgssm_utilities.
get_impulse_response_functions`` + ``run_inference``): for every stimulation
event of neuron ``j`` whose window lies inside the recording, the clip
``[t - w0, t + w1)`` is baseline-subtracted (``nanmean`` of the ``w0`` samples
before stimulation), clips are averaged over events with ``nanmean`` at each
time point, and the STAM is the **sum** over the ``w1`` post-stimulation samples
(NaN if any post sample has no valid value; diagonal set to NaN).

To pool and resample animals cheaply, each animal is reduced to per-time sums
and counts of valid clip values (``AnimalSums``); pooling animals (with
bootstrap multiplicities) and dividing gives exactly Creamer's event-pooled
mean, because his average runs over all events of all animals.

Orientation: STAM[i, j] = response of neuron i to stimulation of neuron j.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np

WINDOW_S = (15, 30)  # seconds before / after stimulation (Creamer et al.)


def window_samples(sample_rate: float, window_s=WINDOW_S) -> tuple[int, int]:
    w = (np.array(window_s) * sample_rate).astype(int)
    return int(w[0]), int(w[1])


@dataclass
class AnimalSums:
    """Per-animal sums over events of baseline-subtracted post-stimulation clips."""

    sums: np.ndarray  # (w1, n, n) float64: sum over events of clip[t, i] for stimulated j
    counts: np.ndarray  # (w1, n, n) int32: number of valid (non-NaN) values
    events: np.ndarray  # (n,) int: valid stimulation events per stimulated neuron


def animal_sums(emissions: np.ndarray, inputs: np.ndarray, w0: int, w1: int) -> AnimalSums:
    """Event sums of one recording (time x neurons; inputs 1 at stimulation)."""
    T, n = emissions.shape
    sums = np.zeros((w1, n, n))
    counts = np.zeros((w1, n, n), np.int32)
    events = np.zeros(n, int)
    times, targets = np.where(inputs == 1)
    for t, j in zip(times, targets):
        if t - w0 >= 0 and w1 + t < T:  # Creamer's condition
            clip = emissions[t - w0:t + w1, :]
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", category=RuntimeWarning)  # all-NaN baselines -> NaN
                base = np.nanmean(clip[:w0], axis=0) if w0 > 0 else np.zeros(n)
            post = clip[w0:] - base
            ok = ~np.isnan(post)
            sums[:, :, j] += np.where(ok, post, 0.0)
            counts[:, :, j] += ok
            events[j] += 1
    return AnimalSums(sums, counts, events)


def pooled_stam(sums: np.ndarray, counts: np.ndarray) -> np.ndarray:
    """STAM from pooled sums and counts (any leading batch axes before (w1, n, n))."""
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = sums / counts
    mean = np.where(counts > 0, mean, np.nan)
    stam = mean.sum(axis=-3)  # NaN if any post sample has no valid value
    n = stam.shape[-1]
    stam[..., np.arange(n), np.arange(n)] = np.nan
    return stam


def stam_from_animals(animals: list[AnimalSums], weights=None) -> np.ndarray:
    w = np.ones(len(animals)) if weights is None else np.asarray(weights, float)
    s = sum(wi * a.sums for wi, a in zip(w, animals) if wi)
    c = sum(wi * a.counts for wi, a in zip(w, animals) if wi)
    return pooled_stam(s, c)


def nan_corr(y_true: np.ndarray, y_hat: np.ndarray) -> float:
    """Pearson correlation over entries where both are non-NaN (Creamer's ``metrics.nan_corr``)."""
    a = np.asarray(y_true, float).reshape(-1)
    b = np.asarray(y_hat, float).reshape(-1)
    m = ~np.isnan(a) & ~np.isnan(b)
    a, b = a[m] - a[m].mean(), b[m] - b[m].mean()
    return float(np.mean(a * b) / a.std() / b.std())


def masked_corr_rows(y: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Row-wise nan_corr between rows of y (B, P) and a fixed or row-wise x ((P,) or (B, P))."""
    x = np.broadcast_to(x, y.shape)
    m = ~np.isnan(y) & ~np.isnan(x)
    k = m.sum(axis=1)
    y0 = np.where(m, y, 0.0)
    x0 = np.where(m, x, 0.0)
    my = y0.sum(1) / k
    mx = x0.sum(1) / k
    yc = np.where(m, y - my[:, None], 0.0)
    xc = np.where(m, x - mx[:, None], 0.0)
    return (yc * xc).sum(1) / np.sqrt((yc**2).sum(1) * (xc**2).sum(1))
