"""Shuffled wireless layers with the preregistered order of operations (species-agnostic).

Each draw (preregistration Section 4):
  (a) permute the neuron rows of the sender-expression matrix and, independently,
      of the receiver-expression matrix (whole rows move: per-gene counts and
      each neuron's co-expression set are kept);
  2.  build every couple of the real layer from the permuted expression;
  (b) multiply by the same (unpermuted) range mask;
  (c) set pairs inside the wired mask (incl. diagonal) to 0;
  (d) accept only if the number of non-zero entries of sum_c M_c is within
      +-tol (5%) of the real layer's count after the same steps; otherwise
      draw again from the same random stream.

Seeds. Draw ``s`` of a null layer uses
``np.random.SeedSequence(base_seed + s, spawn_key=(layer_key,))``: the
preregistered seed ``1000 + s`` combined with a fixed per-layer key, so that the
shuffled peptide and monoamine layers of the same draw do not share one
permutation stream.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from src.network.layers import couple_matrices

BASE_SEED = 1000
TOLERANCE = 0.05


def draw_rng(s: int, layer_key: int, base_seed: int = BASE_SEED) -> np.random.Generator:
    return np.random.default_rng(np.random.SeedSequence(base_seed + s, spawn_key=(layer_key,)))


@dataclass
class ShuffleDraw:
    matrices: np.ndarray  # (C, n, n) uint8
    attempts: int  # permutations drawn until acceptance (>= 1)
    nnz: int
    empty_couples: int  # couples (kept in the real layer) left with no entry
    sender_perm: np.ndarray
    receiver_perm: np.ndarray


def shuffle_layer(sender_expr: np.ndarray, receiver_expr: np.ndarray, couples: list[tuple[int, int]],
                  range_mask: np.ndarray | None, exclude: np.ndarray | None, target_nnz: int,
                  rng: np.random.Generator, tol: float = TOLERANCE, max_attempts: int = 100_000) -> ShuffleDraw:
    """One accepted shuffled draw of a couple layer (see module docstring)."""
    n = sender_expr.shape[0]
    lo, hi = (1 - tol) * target_nnz, (1 + tol) * target_nnz
    for attempt in range(1, max_attempts + 1):
        ps = rng.permutation(n)
        pr = rng.permutation(n)
        m = couple_matrices(sender_expr[ps], receiver_expr[pr], couples, range_mask, exclude)
        nnz = int(m.any(axis=0).sum())
        if lo <= nnz <= hi:
            empty = int((~m.reshape(len(couples), -1).any(axis=1)).sum())
            return ShuffleDraw(m, attempt, nnz, empty, ps, pr)
    raise RuntimeError(f"no shuffled draw within +-{tol:.0%} of {target_nnz} entries after {max_attempts} attempts")
