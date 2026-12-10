"""Observed-entry predictive log-likelihood vs a naive per-step numpy reference (tiny synthetic problem)."""

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from src.evaluation.predictive_ll import filter_predictive_ll  # noqa: E402

EPS = 1e8


def _naive(A, Q, r, y, drive, off, m0, P0, burn_in):
    n = A.shape[0]
    ll, n_obs = 0.0, 0
    m, P = m0.copy(), P0.copy()
    f = F = None
    for t in range(y.shape[0]):
        if t > 0:
            m = A @ f + drive[t]
            P = A @ F @ A.T + Q
        o = ~np.isnan(y[t])
        if t >= burn_in and o.any():
            S = (P + np.diag(r))[np.ix_(o, o)]
            d = y[t, o] - off[o] - m[o]
            ll += -0.5 * (o.sum() * np.log(2 * np.pi) + np.linalg.slogdet(S)[1] + d @ np.linalg.solve(S, d))
            n_obs += int(o.sum())
        rt = np.where(o, r, EPS)
        yt = np.where(o, y[t], 0.0)
        S = P + np.diag(rt)
        K = P @ np.linalg.inv(S)
        f = m + K @ (yt - off - m)
        F = P - K @ P
        F = 0.5 * (F + F.T)
    return ll, n_obs


def test_matches_naive():
    rng = np.random.default_rng(0)
    n = 5
    A = 0.5 * np.eye(n) + 0.05 * rng.standard_normal((n, n))
    Q = np.diag(rng.uniform(0.1, 0.3, n))
    r = rng.uniform(0.05, 0.2, n)
    ems, drs, offs = [], [], []
    for T in (17, 30, 23):
        y = rng.standard_normal((T, n))
        y[rng.random((T, n)) < 0.3] = np.nan
        y[:, 4] = np.nan if T == 30 else y[:, 4]  # one neuron never recorded in one animal
        y[5] = np.nan  # a step with nothing recorded
        ems.append(y)
        drs.append(0.1 * rng.standard_normal((T, n)))
        offs.append(rng.standard_normal(n))
    m0 = [np.zeros(n)] * 3
    P0 = [np.eye(n)] * 3
    for burn_in in (0, 4):
        got = filter_predictive_ll(A, Q, r, ems, drs, offs, m0, P0, burn_in=burn_in, batch_size=2)
        for i in range(3):
            ll, k = _naive(A, Q, r, ems[i], drs[i], offs[i], m0[i], P0[i], burn_in)
            assert got[i].n_obs == k
            assert got[i].ll == pytest.approx(ll, rel=1e-10)
            assert got[i].n_steps == ems[i].shape[0] - burn_in
