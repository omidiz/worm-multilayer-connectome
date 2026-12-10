"""Generic layer construction and shuffles (src/network), plus published-layer rebuild checks."""

from __future__ import annotations

import numpy as np
import pytest

from src.network import layers as L
from src.network import shuffles as S


def _toy(seed=0, n=30, gl=4, gr=5):
    rng = np.random.default_rng(seed)
    p = (rng.random((n, gl)) < 0.3).astype(np.uint8)
    r = (rng.random((n, gr)) < 0.4).astype(np.uint8)
    couples = [(0, 0), (0, 1), (1, 2), (2, 3), (3, 4), (1, 0)]
    chem = (rng.random((n, n)) < 0.08).astype(float)
    gap = (rng.random((n, n)) < 0.03).astype(float)
    gap = np.maximum(gap, gap.T)
    rmask = rng.random((n, n)) < 0.7
    rmask = rmask | rmask.T
    return p, r, couples, chem, gap, rmask


def test_couple_matrices_match_outer_products():
    p, r, couples, chem, gap, rmask = _toy()
    wired = L.wired_mask(chem, gap)
    m = L.couple_matrices(p, r, couples, rmask, wired)
    for k, (a, b) in enumerate(couples):
        expect = np.outer(r[:, b], p[:, a]) * rmask * ~wired
        assert np.array_equal(m[k], expect.astype(np.uint8))
    assert not m[:, wired].any()  # wired pairs and the diagonal are empty
    assert not np.einsum("cii->ci", m).any()


def test_shuffle_keeps_gene_counts_density_and_is_seeded():
    p, r, couples, chem, gap, rmask = _toy()
    wired = L.wired_mask(chem, gap)
    real = L.couple_matrices(p, r, couples, rmask, wired)
    target = int(real.any(0).sum())
    d1 = S.shuffle_layer(p, r, couples, rmask, wired, target, S.draw_rng(3, 1))
    d2 = S.shuffle_layer(p, r, couples, rmask, wired, target, S.draw_rng(3, 1))
    assert np.array_equal(d1.matrices, d2.matrices) and d1.attempts == d2.attempts
    assert abs(d1.nnz - target) <= 0.05 * target
    assert np.array_equal(p[d1.sender_perm].sum(0), p.sum(0))
    assert np.array_equal(r[d1.receiver_perm].sum(0), r.sum(0))
    # rows move whole: each neuron's co-expression set is some real neuron's set
    real_rows = {tuple(x) for x in p}
    assert all(tuple(x) in real_rows for x in p[d1.sender_perm])
    assert not d1.matrices[:, wired].any()
    # the accepted draw is exactly the construction applied to the permuted expression
    rebuilt = L.couple_matrices(p[d1.sender_perm], r[d1.receiver_perm], couples, rmask, wired)
    assert np.array_equal(rebuilt, d1.matrices)


def test_shuffle_streams_differ_by_layer_key():
    a = S.draw_rng(0, 1).permutation(50)
    b = S.draw_rng(0, 2).permutation(50)
    assert not np.array_equal(a, b)


def test_shuffle_raises_when_density_unreachable():
    p, r, couples, chem, gap, rmask = _toy()
    wired = L.wired_mask(chem, gap)
    with pytest.raises(RuntimeError):
        S.shuffle_layer(p, r, couples, rmask, wired, target_nnz=10**6, rng=S.draw_rng(0, 1), max_attempts=20)


def test_sign_bounds_and_shuffle():
    n = 6
    chem = np.zeros((n, n))
    chem[1, 0] = chem[2, 0] = chem[3, 1] = chem[4, 4] = chem[5, 2] = 1
    gap = np.zeros((n, n))
    gap[5, 2] = gap[2, 5] = 1  # chemical edge 2->5 also has a gap junction
    pred = np.zeros((n, n), np.int8)
    pred[1, 0], pred[2, 0], pred[3, 1], pred[4, 4], pred[5, 2] = 1, -1, 1, 1, -1
    pred[0, 3] = 1  # prediction without a chemical edge
    b = L.sign_bounds(chem, gap, pred)
    assert b[1, 0] == 1 and b[2, 0] == -1 and b[3, 1] == 1
    assert b[4, 4] == 0 and b[5, 2] == 0 and b[0, 3] == 0
    sh = L.shuffle_signs(b, np.random.default_rng(1))
    assert (sh > 0).sum() == (b > 0).sum() and (sh < 0).sum() == (b < 0).sum()
    assert np.array_equal(sh != 0, b != 0)


def test_wired_adjacency_gap_both_directions():
    chem = np.zeros((3, 3))
    chem[1, 0] = 1
    gap = np.zeros((3, 3))
    gap[2, 1] = 1
    a = L.wired_adjacency(chem, gap)
    assert a[1, 0] and not a[0, 1] and a[2, 1] and a[1, 2] and not a.diagonal().any()


# --------------------------------------------------------------------------- published data (skipped without data)
def _have_ripoll():
    from src.data.celegans import ripoll

    return (ripoll.COUPLES_DIR / "Individual_SR08062023_neuropeptide_network001_short_range_model.csv").exists() \
        and ripoll.MONOAMINE_CSV.exists()


@pytest.mark.skipif(not _have_ripoll(), reason="needs Ripoll-Sanchez data (scripts/download_data.py)")
def test_rebuilt_layers_equal_published():
    from src.data.celegans import names, ripoll
    from src.data.celegans.layers import monoamine_inputs, peptide_inputs
    from src.data.celegans import transmitters as tr

    idx = list(range(302))
    pep = peptide_inputs(idx)
    masks = ripoll.range_masks()
    for rng in ripoll.RANGES:
        m = L.couple_matrices(pep.sender_expr, pep.receiver_expr, pep.couples, masks[rng], None)
        assert np.array_equal(m, ripoll.peptide_couple_matrices(rng)), rng
        assert np.array_equal(m.sum(0), ripoll.peptide_aggregate(rng)), rng
    mo = monoamine_inputs(idx, tr.pereira_monoamine_release())
    m = L.couple_matrices(mo.sender_expr, mo.receiver_expr, mo.couples, None, None)
    assert np.array_equal(m.sum(0), ripoll.monoamine_aggregate())
    assert len(names.neurons_302()) == 302
