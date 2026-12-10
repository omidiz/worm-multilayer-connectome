"""Held-out one-step-ahead predictive log-likelihood of a linear-Gaussian state-space model (OUR code).

Estimand of the preregistration v2 draft (``notes/prereg_v2_draft.md``; not
frozen): for each animal, the Kalman-filter predictive log-likelihood of the
recorded activity, summed over the OBSERVED entries only,

    ll_a = sum_{t >= burn_in} log N(y_t[o_t]; m_t[o_t] + d[o_t], S_t[o_t, o_t]),

with ``m_t``, ``P_t`` the one-step-ahead predicted state mean and covariance,
``S_t = P_t + R`` and ``o_t`` the neurons recorded at step t. Missing entries do
not contribute (Creamer's own filter log-likelihood includes them with variance
``epsilon`` = 1e8, which adds a large, nearly model-independent term).

The filter recursion itself is Creamer's (missing entries get observation
variance ``epsilon``), as in ``src/models/lgssm_fast.py``; only the reported
log-likelihood is restricted to observed entries. It is computed exactly by
replacing, per step, the missing rows/columns of ``S_t`` by the identity and
the missing residuals by 0: the determinant and quadratic form are then those
of the observed block, and ``0.5 * k_missing * log(2 pi)`` is added back.

Model configuration as in ``lgssm_fast`` (one dynamics lag, C = I, D = 0,
diagonal R). Species-agnostic: arrays only.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import numpy as np

try:  # optional dependency (never pinned; see CLAUDE.md)
    import torch
except ImportError:  # pragma: no cover
    torch = None


@dataclass
class PredictiveLL:
    ll: float  # sum over steps t >= burn_in of the observed-entry log-likelihood (nats)
    n_obs: int  # number of observed values in those steps
    n_steps: int  # number of steps t >= burn_in

    @property
    def per_value(self) -> float:
        return self.ll / self.n_obs if self.n_obs else float("nan")


def filter_predictive_ll(
    A: np.ndarray,
    Q: np.ndarray,
    r_diag: np.ndarray,
    emissions: Sequence[np.ndarray],
    drives: Sequence[np.ndarray],
    offsets: Sequence[np.ndarray],
    init_means: Sequence[np.ndarray],
    init_covs: Sequence[np.ndarray],
    burn_in: int = 0,
    epsilon: float = 1e8,
    device: str = "cpu",
    batch_size: int = 16,
) -> list[PredictiveLL]:
    """Predictive log-likelihood (observed entries only) for several animals; arrays (T_i, n).

    ``drives[i]`` = dynamics input already multiplied by the input weights (row
    t = B @ lagged_u[t]). Animals are batched (sorted by length) for speed.
    """
    if torch is None:
        raise ImportError("predictive_ll needs PyTorch (CPU or GPU build)")
    order = list(np.argsort([e.shape[0] for e in emissions], kind="stable"))
    out: list[PredictiveLL | None] = [None] * len(emissions)
    for k in range(0, len(order), batch_size):
        idx = order[k:k + batch_size]
        res = _one_batch(A, Q, r_diag, [emissions[i] for i in idx], [drives[i] for i in idx],
                         [offsets[i] for i in idx], [init_means[i] for i in idx], [init_covs[i] for i in idx],
                         burn_in, epsilon, device)
        for i, r in zip(idx, res):
            out[i] = r
    return out  # type: ignore[return-value]


def _one_batch(A, Q, r_diag, emissions, drives, offsets, init_means, init_covs, burn_in, epsilon, device):
    dev = torch.device(device)
    f64 = torch.float64
    Bn, n = len(emissions), A.shape[0]
    lengths = torch.tensor([e.shape[0] for e in emissions], device=dev)
    t_max = int(lengths.max())

    def pad(arrs, fill):
        x = np.full((Bn, t_max, n), fill, dtype=np.float64)
        for b, a in enumerate(arrs):
            x[b, : a.shape[0]] = a
        return torch.from_numpy(x).to(dev)

    y_raw = pad(emissions, np.nan)
    nan = torch.isnan(y_raw)
    y = torch.where(nan, torch.zeros((), dtype=f64, device=dev), y_raw)
    drive = pad(drives, 0.0)
    off = torch.from_numpy(np.stack(offsets).astype(np.float64)).to(dev)
    At = torch.from_numpy(np.ascontiguousarray(A, dtype=np.float64)).to(dev)
    Qt = torch.from_numpy(np.ascontiguousarray(Q, dtype=np.float64)).to(dev)
    r = torch.from_numpy(np.array(r_diag, dtype=np.float64)).to(dev)
    eps = torch.tensor(float(epsilon), dtype=f64, device=dev)
    log2pi = math.log(2 * math.pi)

    ll = torch.zeros(Bn, dtype=f64, device=dev)
    n_obs = torch.zeros(Bn, dtype=torch.int64, device=dev)
    m = torch.from_numpy(np.stack(init_means).astype(np.float64)).to(dev)
    P = torch.from_numpy(np.stack(init_covs).astype(np.float64)).to(dev)
    f_prev = F_prev = None
    for t in range(t_max):
        if t > 0:
            m = f_prev @ At.T + drive[:, t]
            P = At @ F_prev @ At.T + Qt
        valid = t < lengths
        obs = ~nan[:, t]  # (B, n)
        diff = (y[:, t] - off) - m
        # ---- reported log-likelihood: observed block only
        if t >= burn_in:
            of = obs.to(f64)
            S_obs = (P + torch.diag_embed(r.expand(Bn, n))) * (of[:, :, None] * of[:, None, :]) \
                + torch.diag_embed(1.0 - of)
            d_obs = diff * of
            Lo = torch.linalg.cholesky(S_obs)
            zo = torch.linalg.solve_triangular(Lo, d_obs.unsqueeze(-1), upper=False).squeeze(-1)
            k_obs = obs.sum(-1)
            logdet = 2.0 * torch.log(torch.diagonal(Lo, dim1=-2, dim2=-1)).sum(-1)
            step_ll = -0.5 * (k_obs.to(f64) * log2pi + logdet + (zo * zo).sum(-1))
            use = valid & (k_obs > 0)
            ll = ll + torch.where(use, step_ll, torch.zeros_like(ll))
            n_obs = n_obs + torch.where(use, k_obs, torch.zeros_like(k_obs))
        # ---- filter update: Creamer's (missing entries with variance epsilon)
        r_t = torch.where(nan[:, t], eps, r)
        S = P + torch.diag_embed(r_t)
        L = torch.linalg.cholesky(S)
        X = torch.cholesky_solve(P, L)
        f = m + (X.transpose(-1, -2) @ diff.unsqueeze(-1)).squeeze(-1)
        F = P - P @ X
        F = 0.5 * (F + F.transpose(-1, -2))
        if t > 0:
            f = torch.where(valid[:, None], f, f_prev)
            F = torch.where(valid[:, None, None], F, F_prev)
        f_prev, F_prev = f, F

    out = []
    for b, e in enumerate(emissions):
        T = e.shape[0]
        out.append(PredictiveLL(ll=float(ll[b]), n_obs=int(n_obs[b]), n_steps=max(0, T - burn_in)))
    return out
