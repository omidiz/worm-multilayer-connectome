"""Target pair subsets defined from anatomy and stimulation metadata (species-agnostic).

Preregistration Section 2: ALL = measured ordered pairs (stimulated j ->
responding i, i != j); NOWIRE = pairs of ALL with no wired path of length <= 2
from j to i; NODIRECT (<= 1) and NOWIRE3 (<= 3) are exploratory sensitivities.
Pair masks use the orientation [i, j] = (responding, stimulated).
"""

from __future__ import annotations

import hashlib
import json

import numpy as np


def reachable_within(adj: np.ndarray, k: int) -> np.ndarray:
    """reach[i, j] = True iff a directed path j -> i of length 1..k exists in adj (adj[i, j]: j -> i)."""
    a = (np.asarray(adj) > 0).astype(np.int64)
    reach = np.zeros(a.shape, bool)
    power = np.eye(a.shape[0], dtype=np.int64)
    for _ in range(k):
        power = np.minimum(power @ a, 1)  # paths of exactly this length (binary)
        reach |= power > 0
    return reach


def no_wire_mask(adj: np.ndarray, k: int) -> np.ndarray:
    """Pairs (off-diagonal) with no wired path of length <= k."""
    m = ~reachable_within(adj, k)
    np.fill_diagonal(m, False)
    return m


def pair_list(mask: np.ndarray, neurons: list[str]) -> list[list[str]]:
    """[[stimulated, responding], ...] for every True entry of mask[i, j]."""
    i, j = np.where(mask)
    return [[neurons[b], neurons[a]] for a, b in zip(i, j)]


def checksum(obj) -> str:
    """SHA-256 of the canonical JSON of obj (sorted keys, no spaces)."""
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
