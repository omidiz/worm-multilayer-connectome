"""Equivalence of the batched E-step (src/models/lgssm_fast.py) with Creamer's unmodified code, on tiny inputs."""

from __future__ import annotations

import copy

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from src.data.celegans import creamer as cr  # noqa: E402
from src.models import lgssm_fast as lf  # noqa: E402

pytestmark = pytest.mark.skipif(not (cr.CODE_DIR / "ssm_classes.py").exists(), reason="Creamer code not downloaded")

# Tolerances stated in notes/decisions.md before the real-data equivalence run.
LL_RTOL = 1e-8
PARAM_RTOL = 1e-6


def _tiny_problem(seed=0, n=6, lags=3, lengths=(40, 55, 70)):
    cm = cr.creamer_modules()
    rng = np.random.default_rng(seed)
    props = {"update": {"dynamics_weights": True, "dynamics_input_weights": True, "dynamics_cov": True,
                        "emissions_weights": False, "emissions_input_weights": False, "emissions_cov": True},
             "shape": {"dynamics_weights": "full", "dynamics_input_weights": "diag", "dynamics_cov": "diag",
                       "emissions_cov": "diag"}}
    m = cm.ssm.Lgssm(n, n, n, dynamics_lags=1, dynamics_input_lags=lags, emissions_input_lags=1,
                     param_props=props, ridge_lambda=None, verbose=False)
    m.emissions_input_weights = np.zeros(m.emissions_input_weights.shape)
    A = rng.standard_normal((n, n)) * 0.3 + np.eye(n) * 0.5
    A *= 0.9 / np.max(np.abs(np.linalg.eigvals(A)))
    m.dynamics_weights = A
    m.dynamics_input_weights = m.dynamics_input_weights_init.copy()
    for k in range(lags):
        m.dynamics_input_weights[:, k * n:(k + 1) * n] = np.diag(rng.uniform(0.1, 1.0, n))
    m.dynamics_cov = np.diag(rng.uniform(0.1, 0.5, n))
    m.emissions_cov = np.diag(rng.uniform(0.05, 0.2, n))
    em, inp = [], []
    for T in lengths:
        y = rng.standard_normal((T, n)) + rng.standard_normal(n)
        y[:, 0] = np.nan  # neuron never recorded in this animal
        flick = rng.random((T, n)) < 0.15
        flick[:, 0] = False
        y[flick] = np.nan
        u = np.zeros((T, n))
        ev = rng.choice(T, size=4, replace=False)
        u[ev, rng.integers(0, n, size=4)] = 1.0
        em.append(y)
        inp.append(u)
    return m, em, inp


def test_lagged_sparse_matches_creamer():
    m, _em, inp = _tiny_problem()
    for u in inp:
        np.testing.assert_array_equal(lf.lagged_sparse(u, 3).toarray(), m.get_lagged_data(u, 3))


def test_smoother_matches_creamer():
    m, em, inp = _tiny_problem()
    fast = lf.as_fast(m, device="cpu")
    offs = m.estimate_emissions_offset(em)
    n = m.dynamics_dim
    for e, u, o in zip(em, inp, offs):
        ref = m.lgssm_smoother(e, u, o, np.zeros(n), np.eye(n))
        got = fast.lgssm_smoother(e, u, o, np.zeros(n), np.eye(n))
        assert abs(got[0] - ref[0]) <= LL_RTOL * abs(ref[0])
        np.testing.assert_allclose(got[1], ref[1], rtol=1e-9, atol=1e-10)
        for k in ref[2]:
            np.testing.assert_allclose(got[2][k], ref[2][k], rtol=1e-9, atol=1e-10, err_msg=k)
        np.testing.assert_allclose(got[3], ref[3], rtol=1e-9, atol=1e-10)


def test_batched_equals_single():
    m, em, inp = _tiny_problem()
    fast = lf.as_fast(m, device="cpu")
    n = m.dynamics_dim
    offs = m.estimate_emissions_offset(em)
    drives = [np.asarray(lf.lagged_sparse(u, 3) @ m.dynamics_input_weights.T) for u in inp]
    args = (m.dynamics_weights, m.dynamics_cov, np.diag(m.emissions_cov))
    together = lf.smooth_batch(*args, em, drives, offs, [np.zeros(n)] * 3, [np.eye(n)] * 3, max_bytes=1e12)
    for i in range(3):
        alone = lf.smooth_batch(*args, [em[i]], [drives[i]], [offs[i]], [np.zeros(n)], [np.eye(n)])[0]
        np.testing.assert_allclose(together[i].smoothed_means, alone.smoothed_means, rtol=1e-12, atol=1e-13)
        assert abs(together[i].ll - alone.ll) <= 1e-12 * abs(alone.ll)
    assert fast is not None
    # results own their memory (a view would keep the whole batch's covariance storage alive)
    r = together[0]
    assert r.smoothed_means.flags["OWNDATA"] and r.filtered_means.flags["OWNDATA"]
    assert all(v.flags["OWNDATA"] for v in r.suff_stats.values())


def _run_em(model, em, inp, steps):
    n = model.dynamics_dim
    off = model.estimate_emissions_offset(em)
    im = [np.zeros(n) for _ in em]
    ic = [np.eye(n) for _ in em]
    lls = []
    for _ in range(steps):
        ll, sm, off, new_ic = model.em_step(em, inp, off, im, ic, cpu_id=0, num_cpus=1)
        for i in range(len(sm)):
            im[i] = sm[i][0, :]
            ic[i] = new_ic[i] / 2 + new_ic[i].T / 2
        lls.append(ll)
    return lls, model, off, im, ic


def test_em_steps_match_creamer():
    m, em, inp = _tiny_problem()
    ref_lls, ref, ref_off, ref_im, ref_ic = _run_em(copy.deepcopy(m), em, inp, 3)
    got_lls, got, got_off, got_im, got_ic = _run_em(lf.as_fast(m), em, inp, 3)
    for a, b in zip(got_lls, ref_lls):
        assert abs(a - b) <= LL_RTOL * abs(b)
    for name in ("dynamics_weights", "dynamics_input_weights", "dynamics_cov", "emissions_cov"):
        a, b = getattr(got, name), getattr(ref, name)
        assert np.max(np.abs(a - b)) <= PARAM_RTOL * max(1.0, np.max(np.abs(b))), name
    for a, b in zip(got_off + got_im, ref_off + ref_im):
        assert np.max(np.abs(a - b)) <= PARAM_RTOL * max(1.0, np.max(np.abs(b)))


def test_config_guard():
    m, _em, _inp = _tiny_problem()
    m.emissions_cov = m.emissions_cov + 0.01
    with pytest.raises(ValueError):
        lf.check_config(m)
