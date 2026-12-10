"""Batched, exact Kalman filter / RTS smoother for Creamer et al.'s LDS (OUR code, not Creamer's).

This module is an engineering optimisation of the E-step of the
connectome-constrained LDS of Creamer, Leifer & Pillow (code: MIT licence,
pinned commit in ``src/data/celegans/creamer.py``). Creamer's own code is never
modified; this module re-implements the same computation and is accepted only
if it reproduces the unmodified code within the tolerance stated in
``notes/decisions.md`` (equivalence test: ``scripts/phase2/bench_estep.py``,
``tests/test_lgssm_fast.py``).

Scope (asserted at run time) -- the configuration of Creamer et al.'s fits:

- one dynamics lag (state dimension n = number of neurons);
- emissions weights C = I, emissions input weights D = 0;
- diagonal emissions covariance R.

Missing values are handled exactly as in Creamer's ``lgssm_filter``: a missing
entry is set to 0 and its observation-noise variance to ``epsilon`` (1e8). The
update is written in covariance form with one Cholesky factorisation of
``S_t = P_t + R_t`` per time step, which is algebraically identical to
Creamer's information-form update ``inv(inv(P_t) + C' R_t^-1 C)``.

Speed comes from (1) one factorisation instead of five inversions/solves per
step, (2) batching animals (padded to a common length, sorted by length) so
that each step is one batched linear-algebra call, on GPU when available, and
(3) in ``make_fast_class``: caching the input moments, which do not change
across EM iterations. A steady-state (converged-gain) filter is NOT used: in
the Randi/Creamer data the missing-value pattern changes at almost every time
step, so the gain never converges (see notes/decisions.md).

Species-agnostic: works on arrays only.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

try:  # optional dependency (Kaggle/Colab provide PyTorch); never pinned
    import torch
except ImportError:  # pragma: no cover - exercised only where torch is absent
    torch = None


def _require_torch() -> None:
    if torch is None:
        raise ImportError("lgssm_fast needs PyTorch (CPU or GPU build)")


@dataclass
class SmootherResult:
    """Per-animal output in the format of Creamer's ``Lgssm.lgssm_smoother``."""

    ll: float
    smoothed_means: np.ndarray  # (T, n)
    suff_stats: dict[str, np.ndarray]  # smoothed_covs_sum, smoothed_crosses_sum, first_cov, last_cov,
    # my_correction, mzy_correction
    filtered_means: np.ndarray  # (T, n)

    def as_tuple(self):
        return self.ll, self.smoothed_means, self.suff_stats, self.filtered_means


def plan_batches(lengths: Sequence[int], n: int, max_bytes: float, bytes_per: int = 8) -> list[list[int]]:
    """Group animals (sorted by length) into batches whose stored covariances fit in ``max_bytes``.

    Storage per batch ~ B * T_max * n^2 * bytes (filtered covariances) plus small
    terms; each batch holds at least one animal.
    """
    order = list(np.argsort(np.asarray(lengths), kind="stable"))
    batches: list[list[int]] = []
    cur: list[int] = []
    for i in order:
        t_max = max([lengths[j] for j in cur] + [lengths[i]])
        need = (len(cur) + 1) * t_max * (n * n + 4 * n) * bytes_per
        if cur and need > max_bytes:
            batches.append(cur)
            cur = [i]
        else:
            cur.append(i)
    if cur:
        batches.append(cur)
    return batches


def smooth_batch(
    A: np.ndarray,
    Q: np.ndarray,
    r_diag: np.ndarray,
    emissions: Sequence[np.ndarray],
    drives: Sequence[np.ndarray],
    offsets: Sequence[np.ndarray],
    init_means: Sequence[np.ndarray],
    init_covs: Sequence[np.ndarray],
    epsilon: float = 1e8,
    device: str = "cpu",
    max_bytes: float | None = None,
    symmetrize: bool = True,
) -> list[SmootherResult]:
    """Exact filter + RTS smoother for several animals at once.

    ``drives[i]`` is the dynamics input already multiplied by the input weights
    (row t = B @ lagged_u[t]); C = I and D = 0 are assumed. Arrays are (T_i, n).
    Returns one ``SmootherResult`` per animal, in input order.
    """
    _require_torch()
    n = A.shape[0]
    if max_bytes is None:
        max_bytes = default_max_bytes(device)
    lengths = [e.shape[0] for e in emissions]
    out: list[SmootherResult | None] = [None] * len(emissions)
    for batch in plan_batches(lengths, n, max_bytes):
        res = _smooth_one_batch(A, Q, r_diag, [emissions[i] for i in batch], [drives[i] for i in batch],
                                [offsets[i] for i in batch], [init_means[i] for i in batch],
                                [init_covs[i] for i in batch], epsilon, device, symmetrize)
        for i, r in zip(batch, res):
            out[i] = r
        del res
    return out  # type: ignore[return-value]


def _ram_available() -> float:
    """Available RAM in bytes, respecting a cgroup (container) limit where one is readable."""
    import os

    try:
        avail = float(os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE"))
    except (ValueError, OSError, AttributeError):  # pragma: no cover
        avail = 8e9
    for limit_f, usage_f in (("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory.current"),
                             ("/sys/fs/cgroup/memory/memory.limit_in_bytes",
                              "/sys/fs/cgroup/memory/memory.usage_in_bytes")):
        try:
            limit = open(limit_f).read().strip()
            usage = float(open(usage_f).read().strip())
        except (OSError, ValueError):
            continue
        if limit != "max" and float(limit) < 1e18:
            avail = min(avail, float(limit) - usage)
    return max(avail, 1e9)


def default_max_bytes(device: str) -> float:
    """Memory budget for the stored covariances of one batch.

    ``WORM_ESTEP_MAX_GB`` overrides it; otherwise 50% of free GPU memory, or 30% of
    available RAM (cgroup limit respected).
    """
    import os

    if os.environ.get("WORM_ESTEP_MAX_GB"):
        return float(os.environ["WORM_ESTEP_MAX_GB"]) * 1e9
    if device.startswith("cuda"):
        free, _total = torch.cuda.mem_get_info(torch.device(device))
        return 0.5 * free
    return 0.3 * _ram_available()


def _smooth_one_batch(A, Q, r_diag, emissions, drives, offsets, init_means, init_covs, epsilon, device,
                      symmetrize) -> list[SmootherResult]:
    dev = torch.device(device)
    f64 = torch.float64
    Bn = len(emissions)
    n = A.shape[0]
    lengths = torch.tensor([e.shape[0] for e in emissions], device=dev)
    t_max = int(lengths.max())

    def pad(arrs, fill):
        x = np.full((Bn, t_max, n), fill, dtype=np.float64)
        for b, a in enumerate(arrs):
            x[b, : a.shape[0]] = a
        return torch.from_numpy(x).to(dev)

    y_raw = pad(emissions, np.nan)
    nan = torch.isnan(y_raw)  # padded steps count as missing (their results are discarded)
    y = torch.where(nan, torch.zeros((), dtype=f64, device=dev), y_raw)
    drive = pad(drives, 0.0)
    off = torch.from_numpy(np.stack(offsets).astype(np.float64)).to(dev)  # (B, n)
    At = torch.from_numpy(np.ascontiguousarray(A, dtype=np.float64)).to(dev)
    Qt = torch.from_numpy(np.ascontiguousarray(Q, dtype=np.float64)).to(dev)
    r = torch.from_numpy(np.array(r_diag, dtype=np.float64)).to(dev)
    eps = torch.tensor(float(epsilon), dtype=f64, device=dev)
    log2pi_n = n * math.log(2 * math.pi)

    F_store = torch.empty((Bn, t_max, n, n), dtype=f64, device=dev)
    f_store = torch.empty((Bn, t_max, n), dtype=f64, device=dev)
    ll = torch.zeros(Bn, dtype=f64, device=dev)

    m = torch.from_numpy(np.stack(init_means).astype(np.float64)).to(dev)
    P = torch.from_numpy(np.stack(init_covs).astype(np.float64)).to(dev)
    f_prev = F_prev = None
    for t in range(t_max):
        if t > 0:
            m = f_prev @ At.T + drive[:, t]
            P = At @ F_prev @ At.T + Qt
        valid = (t < lengths)  # (B,)
        r_t = torch.where(nan[:, t], eps, r)  # (B, n)
        S = P + torch.diag_embed(r_t)
        L = torch.linalg.cholesky(S)
        diff = (y[:, t] - off) - m  # = y - (C m + D u + offset) with C = I, D = 0
        z = torch.linalg.solve_triangular(L, diff.unsqueeze(-1), upper=False).squeeze(-1)
        logdet = 2.0 * torch.log(torch.diagonal(L, dim1=-2, dim2=-1)).sum(-1)
        ll = ll + torch.where(valid, -0.5 * (log2pi_n + logdet + (z * z).sum(-1)), torch.zeros_like(ll))
        X = torch.cholesky_solve(P, L)  # S^-1 P ; K = P S^-1 = X^T
        f = m + (X.transpose(-1, -2) @ diff.unsqueeze(-1)).squeeze(-1)
        F = P - P @ X
        if symmetrize:
            F = 0.5 * (F + F.transpose(-1, -2))
        if t > 0:  # padded steps keep the last valid state (finite, positive definite)
            f = torch.where(valid[:, None], f, f_prev)
            F = torch.where(valid[:, None, None], F, F_prev)
        f_store[:, t] = f
        F_store[:, t] = F
        f_prev, F_prev = f, F

    # ---------------------------------------------------------------- RTS smoother
    zero_nn = torch.zeros((Bn, n, n), dtype=f64, device=dev)
    covs_sum = zero_nn.clone()
    cross_sum = zero_nn.clone()
    my_corr = zero_nn.clone()
    mzy_corr = zero_nn.clone()
    sm_means = f_store.clone()
    last_idx = lengths - 1
    ar = torch.arange(Bn, device=dev)
    S_next = F_store[ar, last_idx].clone()
    s_next = f_store[ar, last_idx].clone()
    first_cov = S_next.clone()  # replaced at t = 0 for animals with T > 1
    R_full = torch.diag(r)
    for t in range(t_max - 2, -1, -1):
        active = t <= (lengths - 2)  # (B,)
        if not bool(active.any()):
            continue
        F_t = F_store[:, t]
        f_t = f_store[:, t]
        AF = At @ F_t
        P1 = AF @ At.T + Qt
        m1 = f_t @ At.T + drive[:, t + 1]
        Lp = torch.linalg.cholesky(P1)
        G = torch.cholesky_solve(AF, Lp).transpose(-1, -2)  # (P^-1 A F)^T
        Sm = F_t + G @ (S_next - P1) @ G.transpose(-1, -2)
        sm = f_t + (G @ (s_next - m1).unsqueeze(-1)).squeeze(-1)
        a3 = active[:, None, None]
        cross_sum = cross_sum + torch.where(a3, G @ S_next, zero_nn)
        if t > 0:
            covs_sum = covs_sum + torch.where(a3, Sm, zero_nn)
        mk = nan[:, t].to(f64)  # (B, n); padded steps are never active
        add_my = (mk[:, :, None] * mk[:, None, :]) * (Sm + R_full)
        my_corr = my_corr + torch.where(a3, add_my, zero_nn)
        mzy_corr = mzy_corr + torch.where(a3, Sm * mk[:, None, :], zero_nn)
        S_next = torch.where(a3, Sm, S_next)
        s_next = torch.where(active[:, None], sm, s_next)
        sm_means[:, t] = torch.where(active[:, None], sm, sm_means[:, t])
        if t == 0:
            first_cov = torch.where(a3, Sm, first_cov)

    def host(x):  # independent host copy (a view would keep the whole batch storage alive)
        return x.detach().cpu().numpy().copy()

    out = []
    for b, e in enumerate(emissions):
        T = e.shape[0]
        out.append(SmootherResult(
            ll=float(ll[b]),
            smoothed_means=host(sm_means[b, :T]),
            suff_stats={
                "smoothed_covs_sum": host(covs_sum[b]),
                "smoothed_crosses_sum": host(cross_sum[b]),
                "first_cov": host(first_cov[b]),
                "last_cov": host(F_store[b, T - 1]),
                "my_correction": host(my_corr[b]),
                "mzy_correction": host(mzy_corr[b]),
            },
            filtered_means=host(f_store[b, :T]),
        ))
    return out


# --------------------------------------------------------------------------- EM wrapper around Creamer's class
def lagged_sparse(inputs: np.ndarray, lags: int):
    """Sparse version of Creamer's ``get_lagged_data(inputs, lags)`` (add_pad=True): (T, n*lags) CSR.

    Column block k (k = 0..lags-1) holds the inputs delayed by k samples, as in
    Creamer's ordering (the most recent block first).
    """
    from scipy import sparse

    T, n = inputs.shape
    blocks = []
    base = sparse.csr_matrix(inputs)
    for k in range(lags):
        if k == 0:
            blocks.append(base)
        else:
            shifted = sparse.vstack([sparse.csr_matrix((k, n)), base[: T - k]]) if T > k else sparse.csr_matrix((T, n))
            blocks.append(shifted)
    return sparse.hstack(blocks, format="csr")


def check_config(model: Any) -> None:
    """Raise unless the model is in the configuration this module reproduces."""
    n = model.dynamics_dim
    if model.dynamics_lags != 1:
        raise ValueError("lgssm_fast: only dynamics_lags = 1")
    if model.emissions_input_lags != 1:
        raise ValueError("lgssm_fast: only emissions_input_lags = 1")
    if not np.array_equal(model.emissions_weights, np.eye(n, model.dynamics_dim_full)):
        raise ValueError("lgssm_fast: emissions weights must be the identity")
    if np.any(model.emissions_input_weights != 0):
        raise ValueError("lgssm_fast: emissions input weights must be zero")
    R = model.emissions_cov
    if np.any(R[~np.eye(n, dtype=bool)] != 0):
        raise ValueError("lgssm_fast: emissions covariance must be diagonal")
    up = model.param_props["update"]
    if up["emissions_weights"] or up["emissions_input_weights"]:
        raise ValueError("lgssm_fast: emissions weights / input weights must not be updated")


_CLASS_CACHE: dict[type, type] = {}


def make_fast_class(base: type) -> type:
    """Subclass of Creamer's ``Lgssm`` whose E-step is batched (this module) and whose M-step is Creamer's own.

    ``em_step`` runs ``smooth_batch`` for all animals, then calls the unmodified
    ``Lgssm.em_step`` in a single process; that method calls ``get_suff_stats``
    per animal, which here reads the precomputed smoother output and cached
    input moments instead of recomputing them. Run in ONE process (no mpiexec).
    """
    if base in _CLASS_CACHE:
        return _CLASS_CACHE[base]

    class FastLgssm(base):  # type: ignore[misc, valid-type]
        fast_device: str = "cpu"
        fast_max_bytes: float | None = None

        # ---- E-step for all animals at once
        def em_step(self, emissions_list, inputs_list, emissions_offset_list, init_mean_list, init_cov_list,
                    cpu_id=0, num_cpus=1, memmap_cpu_id=None, max_eig_allowed=1.0):
            check_config(self)
            n = self.dynamics_dim
            A = self.dynamics_weights
            Bw = self.dynamics_input_weights
            lag = [self._fast_lagged(u) for u in inputs_list]
            drives = [np.asarray(lg @ Bw.T) for lg in lag]
            res = smooth_batch(A, self.dynamics_cov, np.diag(self.emissions_cov), emissions_list, drives,
                               emissions_offset_list, init_mean_list, init_cov_list, epsilon=self.epsilon,
                               device=self.fast_device, max_bytes=self.fast_max_bytes)
            self._fast_results = {id(e): r for e, r in zip(emissions_list, res)}
            self._fast_mu1_owner = id(emissions_list[0])
            self._fast_mu1_total = self._fast_mu1(inputs_list)
            try:
                return super().em_step(emissions_list, inputs_list, emissions_offset_list, init_mean_list,
                                       init_cov_list, cpu_id=0, num_cpus=1, memmap_cpu_id=None,
                                       max_eig_allowed=max_eig_allowed)
            finally:
                self._fast_results = {}
                assert n == self.dynamics_dim

        def lgssm_smoother(self, emissions, inputs, emissions_offset=None, init_mean=None, init_cov=None,
                           memmap_cpu_id=None):
            cached = getattr(self, "_fast_results", {}).get(id(emissions))
            if cached is not None:
                return cached.as_tuple()
            check_config(self)
            if emissions_offset is None:
                emissions_offset = self.estimate_emissions_offset([emissions])[0]
            if init_mean is None:
                init_mean = self.estimate_init_mean([emissions])[0]
            if init_cov is None:
                init_cov = self.estimate_init_cov([emissions])[0]
            drive = np.asarray(self._fast_lagged(inputs) @ self.dynamics_input_weights.T)
            return smooth_batch(self.dynamics_weights, self.dynamics_cov, np.diag(self.emissions_cov), [emissions],
                                [drive], [emissions_offset], [init_mean], [init_cov], epsilon=self.epsilon,
                                device=self.fast_device, max_bytes=self.fast_max_bytes)[0].as_tuple()

        # ---- input moments (constant across EM iterations)
        def _fast_lagged(self, inputs):
            cache = self.__dict__.setdefault("_fast_lag_cache", {})
            key = (id(inputs), inputs.shape, self.dynamics_input_lags)
            if key not in cache:
                cache[key] = (inputs, lagged_sparse(inputs, self.dynamics_input_lags))
            return cache[key][1]

        def _fast_mu1(self, inputs_list):
            cache = self.__dict__.setdefault("_fast_mu1_cache", {})
            key = tuple(id(u) for u in inputs_list)
            if key not in cache:
                cache.clear()
                total = None
                for u in inputs_list:
                    lg = self._fast_lagged(u)[1:]
                    part = (lg.T @ lg).toarray()
                    total = part if total is None else total + part
                cache[key] = (list(inputs_list), total)
            return cache[key][1]

        # ---- Creamer's get_suff_stats, same formulas; input moments from the caches above
        def get_suff_stats(self, emissions, inputs, emissions_offset, init_mean, init_cov, memmap_cpu_id=None):
            nt = emissions.shape[0]
            ll, smoothed_means, suff_stats = self.lgssm_smoother(emissions, inputs, emissions_offset, init_mean,
                                                                 init_cov)[:3]
            dyn_lag = self._fast_lagged(inputs)
            emissions_inputs = inputs  # get_lagged_data(inputs, 1) == inputs

            smoothed_covs_sum = suff_stats["smoothed_covs_sum"]
            smoothed_crosses_sum = suff_stats["smoothed_crosses_sum"]
            first_cov = suff_stats["first_cov"]
            last_cov = suff_stats["last_cov"]
            my_correction = suff_stats["my_correction"]
            mzy_correction = suff_stats["mzy_correction"]

            y_nan_loc = np.isnan(emissions)
            y = np.where(y_nan_loc, (self.emissions_weights @ smoothed_means.T).T + emissions_offset, emissions)

            Mz1 = smoothed_covs_sum + first_cov + smoothed_means[:-1, :].T @ smoothed_means[:-1, :]
            Mz2 = smoothed_covs_sum + last_cov + smoothed_means[1:, :].T @ smoothed_means[1:, :]
            Mz12 = smoothed_crosses_sum + smoothed_means[:-1, :].T @ smoothed_means[1:, :]

            # Mu1 = sum over animals of lagged[1:]' lagged[1:]: integer-valued for 0/1 inputs, so the
            # total (given to the first animal, 0 to the others) sums exactly as Creamer's per-animal sum.
            if id(emissions) == getattr(self, "_fast_mu1_owner", None):
                Mu1 = self._fast_mu1_total.copy()
            elif getattr(self, "_fast_results", {}):
                Mu1 = 0.0
            else:
                lg = dyn_lag[1:]
                Mu1 = (lg.T @ lg).toarray()
            Muz2 = np.asarray(dyn_lag[1:].T @ smoothed_means[1:, :])
            Muz21 = np.asarray(dyn_lag[1:].T @ smoothed_means[:-1, :])

            Mz_emis = last_cov + smoothed_means[-1, :, None] * smoothed_means[-1, None, :]
            Muy = emissions_inputs.T @ y
            My = y.T @ y + my_correction
            Mzy = smoothed_means.T @ y + mzy_correction
            Mz = Mz1 + Mz_emis
            Mu2 = emissions_inputs.T @ emissions_inputs
            Muz = emissions_inputs.T @ smoothed_means

            sy = np.sum(y, axis=0)[:, None] @ emissions_offset[:, None].T
            sm = np.sum(smoothed_means, axis=0)[:, None] @ emissions_offset[:, None].T
            su = np.sum(emissions_inputs, axis=0)[:, None] @ emissions_offset[:, None].T
            dd = nt * emissions_offset[:, None] @ emissions_offset[:, None].T

            out = {"Mz1": Mz1, "Mz2": Mz2, "Mz12": Mz12, "Mu1": Mu1, "Muz2": Muz2, "Muz21": Muz21,
                   "Mzy": Mzy, "Muy": Muy, "My": My, "Mz": Mz, "Mu2": Mu2, "Muz": Muz,
                   "sy": sy, "sm": sm, "su": su, "dd": dd, "nt": nt}
            return ll, out, smoothed_means, first_cov

    FastLgssm.__name__ = FastLgssm.__qualname__ = f"Fast{base.__name__}"
    _CLASS_CACHE[base] = FastLgssm
    return FastLgssm


def as_fast(model: Any, device: str = "cpu", max_bytes: float | None = None) -> Any:
    """A copy of a Creamer ``Lgssm`` that uses the batched E-step (parameters shared by copy)."""
    import copy

    fast = copy.deepcopy(model)
    fast.__class__ = make_fast_class(type(model))
    fast.fast_device = device
    fast.fast_max_bytes = max_bytes
    return fast


def as_plain(fast_model: Any) -> Any:
    """Back to the plain Creamer class (for pickling); drops the caches."""
    import copy

    plain = copy.copy(fast_model)
    plain.__class__ = type(fast_model).__mro__[1]
    for k in ("_fast_results", "_fast_lag_cache", "_fast_mu1_cache", "_fast_mu1_total", "_fast_mu1_owner",
              "fast_device", "fast_max_bytes"):
        plain.__dict__.pop(k, None)
    return plain
