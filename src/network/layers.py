"""Static multilayer network on a model's neuron set (species-agnostic).

Orientation everywhere: ``X[i, j]`` = effect of sending neuron ``j`` on receiving
neuron ``i`` (rows = receiver / postsynaptic, columns = sender / presynaptic), as
in the dynamics matrix of the LDS. Inputs are neuron-indexed arrays only; no
species-specific names appear here.

Preregistration Section 4:
- wired mask = chemical | gap | diagonal;
- sign constraint on chemical edges with a +/- prediction and no gap junction;
- wireless layer = one fixed binary matrix per ligand-receptor couple,
  ``M_c[b, a] = P[a, ligand(c)] * R[b, receptor(c)] * range[b, a]``, restricted
  to off-diagonal pairs outside the wired mask.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


# --------------------------------------------------------------------------- wired
def wired_mask(chem: np.ndarray, gap: np.ndarray) -> np.ndarray:
    """Creamer et al.'s M0 mask: chemical or gap or diagonal (bool, n x n)."""
    n = chem.shape[0]
    return (chem > 0) | (gap > 0) | np.eye(n, dtype=bool)


def wired_adjacency(chem: np.ndarray, gap: np.ndarray) -> np.ndarray:
    """Binary wired graph for path counting: chemical (directed) or gap (both directions), diagonal 0."""
    a = (chem > 0) | (gap > 0) | (gap.T > 0)
    np.fill_diagonal(a, False)
    return a


# --------------------------------------------------------------------------- signs
def sign_bounds(chem: np.ndarray, gap: np.ndarray, predicted: np.ndarray) -> np.ndarray:
    """Sign constraints for W (int8: +1 means W >= 0, -1 means W <= 0, 0 free).

    ``predicted`` (n x n, receiver x sender) holds +1 / -1 for excitatory /
    inhibitory predictions and 0 otherwise (complex, unpredicted, missing). An
    entry is constrained only if it is a chemical edge, off-diagonal, with a
    +/- prediction and no gap junction in either direction.
    """
    n = chem.shape[0]
    ok = (chem > 0) & ~((gap > 0) | (gap.T > 0)) & ~np.eye(n, dtype=bool) & (predicted != 0)
    out = np.zeros((n, n), np.int8)
    out[ok] = np.sign(predicted[ok]).astype(np.int8)
    return out


def shuffle_signs(bounds: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Permute the signs across the constrained entries (numbers of + and - kept)."""
    out = bounds.copy()
    idx = np.flatnonzero(bounds)
    out.flat[idx] = rng.permutation(bounds.flat[idx])
    return out


# --------------------------------------------------------------------------- wireless couples
@dataclass
class CoupleLayer:
    """Per-couple binary matrices of a wireless layer on a model's neuron set."""

    name: str
    couples: list[tuple[int, int]]  # (ligand column of sender_expr, receptor column of receiver_expr)
    matrices: np.ndarray  # (C, n, n) uint8, receiver x sender
    labels: list[str] = field(default_factory=list)

    @property
    def kept(self) -> np.ndarray:
        """Couples with at least one entry (only these get a free gain)."""
        return self.matrices.reshape(len(self.couples), -1).any(axis=1)

    @property
    def n_gains(self) -> int:
        return int(self.kept.sum())

    @property
    def union(self) -> np.ndarray:
        return self.matrices.any(axis=0)

    @property
    def nnz(self) -> int:
        """Non-zero entries of sum_c M_c (the count used by the density rule)."""
        return int(self.union.sum())


def couple_matrices(sender_expr: np.ndarray, receiver_expr: np.ndarray, couples: list[tuple[int, int]],
                    range_mask: np.ndarray | None, exclude: np.ndarray | None) -> np.ndarray:
    """Steps 2-4 of the preregistered construction (no density check).

    sender_expr: (n, G_lig) binary; receiver_expr: (n, G_rec) binary;
    range_mask: (n, n) bool or None (no restriction); exclude: (n, n) bool pairs
    set to 0 (wired mask incl. diagonal) or None.
    """
    p = (np.asarray(sender_expr) > 0).astype(np.uint8)
    r = (np.asarray(receiver_expr) > 0).astype(np.uint8)
    n = p.shape[0]
    keep = np.ones((n, n), bool)
    if range_mask is not None:
        keep &= np.asarray(range_mask, bool)
    if exclude is not None:
        keep &= ~np.asarray(exclude, bool)
    out = np.empty((len(couples), n, n), np.uint8)
    for k, (gl, gr) in enumerate(couples):
        out[k] = np.outer(r[:, gr], p[:, gl]) * keep
    return out


def degree_correlation(a: np.ndarray, b: np.ndarray) -> dict[str, float]:
    """Pearson correlation of in- and out-degrees of two binary graphs (receiver x sender)."""
    def c(x, y):
        if x.std() == 0 or y.std() == 0:
            return float("nan")
        return float(np.corrcoef(x, y)[0, 1])

    a, b = np.asarray(a, bool), np.asarray(b, bool)
    return {"in": c(a.sum(1), b.sum(1)), "out": c(a.sum(0), b.sum(0))}
