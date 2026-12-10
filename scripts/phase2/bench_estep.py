"""Job (a): E-step equivalence test and EM timing (original Creamer code vs our batched E-step).

Engineering benchmark (preregistration Section 8; decisions.md "Job (a)"). Uses
TRAINING animals only. Stages, each saved to a checkpoint when done (a rerun
skips finished stages; exit 75 if the time limit is reached between stages or
iterations):

1. ``equivalence``: on 3 real training animals, 3 EM iterations from Creamer's
   initialisation with (i) the unmodified Creamer code (single process) and (ii)
   ``src/models/lgssm_fast.py`` on CPU and, if present, GPU. Pass if every
   log-likelihood agrees within relative 1e-8 and every parameter (A, B, Q, R,
   emission offsets, initial means and covariances) within 1e-6 x max(1, max|theta|).
   An implementation that fails is not used (and not timed further).
2. ``original``: Creamer's ``fit_em`` (unmodified), MPI over animals with
   ``mpiexec -n 4`` (1 BLAS thread per rank), on 8 training animals spread over
   the length distribution, ``--iters`` iterations. Seconds per iteration for 80
   animals are extrapolated by total time points (the E-step is linear in T).
   80 animals are not run: Creamer's ``em_step`` keeps one 6930 x 6930 input
   moment per animal in memory (80 x 0.38 GB), more than a Kaggle session has.
3. ``original_single``: the same 8 animals and iterations with the unmodified
   ``em_step`` in one process using all BLAS threads (no MPI), extrapolated the same way.
4. ``fast_cpu`` / ``fast_gpu``: our E-step (+ Creamer's M-step) on all 80
   training animals, ``--iters`` iterations. The first iteration also builds the
   input-moment cache and is reported separately.

Then: estimated hours for the preregistered fit plan (Section 8) for a grid of K,
S and R, from the fastest implementation that passed the equivalence test.

    python scripts/run_job.py -- scripts/phase2/bench_estep.py --seed 0

Outputs (WORM_RUN_DIR): bench_estep.json, bench_estep.md.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import pickle
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src import compute  # noqa: E402

if "--worker-original" not in sys.argv:
    compute.setup()

import numpy as np  # noqa: E402

from src import checkpoint  # noqa: E402
from src.config import run_dir, set_seed  # noqa: E402
from src.data.celegans import creamer  # noqa: E402

LL_RTOL = 1e-8
PARAM_RTOL = 1e-6
N_EQ_ANIMALS = 3
N_EQ_ITERS = 3
N_ORIG_ANIMALS = 8
ORIG_RANKS = 4
PARAMS = ("dynamics_weights", "dynamics_input_weights", "dynamics_cov", "emissions_cov")

# Creamer et al.'s fit settings (read from their released models; decisions.md)
PARAM_PROPS = {
    "update": {"dynamics_weights": True, "dynamics_input_weights": True, "dynamics_cov": True,
               "emissions_weights": False, "emissions_input_weights": False, "emissions_cov": True},
    "shape": {"dynamics_weights": "synaptic", "dynamics_input_weights": "diag", "dynamics_cov": "diag",
              "emissions_cov": "diag"},
}
DYNAMICS_INPUT_LAGS = 45


def initial_model(cell_ids):
    """M0 at Creamer's initialisation (as in run_inference.fit_experimental)."""
    cm = creamer.creamer_modules()
    n = len(cell_ids)
    with creamer.in_code_dir():
        m = cm.ssm.Lgssm(n, n, n, dynamics_lags=1, dynamics_input_lags=DYNAMICS_INPUT_LAGS, emissions_input_lags=1,
                         verbose=False, param_props=copy.deepcopy(PARAM_PROPS), ridge_lambda=None,
                         cell_ids=list(cell_ids), anatomy_combine_style="or")
    m.emissions_input_weights = np.zeros(m.emissions_input_weights.shape)
    return m


def run_em(model, emissions, inputs, iters, on_iter=None):
    """fit_em's loop (iu.fit_em) without MPI broadcast or saving; returns lls, times, final state."""
    n = model.dynamics_dim
    off = model.estimate_emissions_offset(emissions)
    im = model.estimate_init_mean(emissions)
    ic = model.estimate_init_cov(emissions)
    lls, times = [], []
    for it in range(iters):
        t0 = time.perf_counter()
        ll, sm, off, new_ic = model.em_step(emissions, inputs, off, im, ic, cpu_id=0, num_cpus=1)
        for i in range(len(sm)):
            im[i] = sm[i][0, :]
            ic[i] = new_ic[i] / 2 + new_ic[i].T / 2
        times.append(time.perf_counter() - t0)
        lls.append(float(ll))
        if on_iter:
            on_iter(it, times[-1])
    assert all(x.shape == (n,) for x in im)
    return {"lls": lls, "times": times, "model": model, "offsets": off, "init_means": im, "init_covs": ic}


def compare(ref, got) -> dict:
    ll_rel = [abs(a - b) / abs(b) for a, b in zip(got["lls"], ref["lls"])]
    out = {"ll_ref": ref["lls"], "ll_got": got["lls"], "ll_max_rel_diff": max(ll_rel)}
    ok = max(ll_rel) <= LL_RTOL
    for name in PARAMS:
        a, b = getattr(got["model"], name), getattr(ref["model"], name)
        d = float(np.max(np.abs(a - b)) / max(1.0, np.max(np.abs(b))))
        out[f"{name}_max_scaled_diff"] = d
        ok &= d <= PARAM_RTOL
    for key in ("offsets", "init_means", "init_covs"):
        d = max(float(np.max(np.abs(a - b)) / max(1.0, np.max(np.abs(b)))) for a, b in zip(got[key], ref[key]))
        out[f"{key}_max_scaled_diff"] = d
        ok &= d <= PARAM_RTOL
    out["pass"] = bool(ok)
    return out


def spread_subset(lengths, k):
    """k animals at evenly spaced quantiles of the length distribution (deterministic)."""
    order = np.argsort(lengths, kind="stable")
    pos = [int((j + 0.5) * len(order) / k) for j in range(k)]
    return sorted(int(order[p]) for p in pos)


# ------------------------------------------------------------------ stages
def stage_equivalence(data, devices):
    lengths = [e.shape[0] for e in data["emissions"]]
    idx = sorted(spread_subset(lengths, N_ORIG_ANIMALS), key=lambda i: lengths[i])[:N_EQ_ANIMALS]
    em = [data["emissions"][i] for i in idx]
    inp = [data["inputs"][i] for i in idx]
    m0 = initial_model(data["cell_ids"])
    t0 = time.perf_counter()
    ref = run_em(copy.deepcopy(m0), em, inp, N_EQ_ITERS)
    res = {"animals": [data["names"][i] for i in idx], "T": [int(e.shape[0]) for e in em],
           "iters": N_EQ_ITERS, "original_seconds": time.perf_counter() - t0, "devices": {}}
    from src.models import lgssm_fast as lf

    for dev in devices:
        got = run_em(lf.as_fast(m0, device=dev), em, inp, N_EQ_ITERS)
        res["devices"][dev] = compare(ref, got)
        print(f"[equivalence] {dev}: {res['devices'][dev]}", flush=True)
    return res


def stage_original(data, iters, tmp: Path):
    lengths = [e.shape[0] for e in data["emissions"]]
    idx = spread_subset(lengths, N_ORIG_ANIMALS)
    sub = {"emissions": [data["emissions"][i] for i in idx], "inputs": [data["inputs"][i] for i in idx]}
    pin = tmp / "orig_in.pkl"
    pout = tmp / "orig_out.json"
    with open(pin, "wb") as fh:
        pickle.dump({"model": initial_model(data["cell_ids"]), "data": sub}, fh, protocol=pickle.HIGHEST_PROTOCOL)
    if shutil.which("mpiexec") is None:
        return {"skipped": "mpiexec not found (set install_mpi = true in kaggle/jobs.toml)"}
    try:
        import mpi4py  # noqa: F401
    except ImportError:
        return {"skipped": "mpi4py not installed"}
    env = os.environ.copy()
    env.update(compute.thread_env(1))
    env.setdefault("OMPI_ALLOW_RUN_AS_ROOT", "1")
    env.setdefault("OMPI_ALLOW_RUN_AS_ROOT_CONFIRM", "1")
    cmd = ["mpiexec", "-n", str(ORIG_RANKS), "--oversubscribe", sys.executable, str(Path(__file__).resolve()),
           "--worker-original", str(pin), str(pout), str(iters)]
    print("[original] $ " + " ".join(cmd), flush=True)
    rc = subprocess.run(cmd, env=env).returncode
    if rc != 0:
        return {"failed": f"mpiexec exit code {rc}"}
    out = json.loads(pout.read_text())
    sum_sub = int(sum(lengths[i] for i in idx))
    sum_all = int(sum(lengths))
    per_iter = out["times"]
    steady = float(np.mean(per_iter[1:])) if len(per_iter) > 1 else float(per_iter[0])
    return {"animals": [data["names"][i] for i in idx], "T_subset": sum_sub, "T_all": sum_all, "ranks": ORIG_RANKS,
            "iter_seconds_subset": per_iter, "lls": out["lls"],
            "iter_seconds_80_extrapolated": steady * sum_all / sum_sub}


def stage_original_single(data, iters):
    """Unmodified Creamer em_step in ONE process (all BLAS threads) on the same 8 animals, extrapolated."""
    lengths = [e.shape[0] for e in data["emissions"]]
    idx = spread_subset(lengths, N_ORIG_ANIMALS)
    res = run_em(initial_model(data["cell_ids"]), [data["emissions"][i] for i in idx],
                 [data["inputs"][i] for i in idx], iters,
                 on_iter=lambda it, s: print(f"[original single process] iteration {it + 1}: {s:.1f} s", flush=True))
    sum_sub, sum_all = int(sum(lengths[i] for i in idx)), int(sum(lengths))
    steady = float(np.mean(res["times"][1:])) if iters > 1 else float(res["times"][0])
    return {"animals": [data["names"][i] for i in idx], "T_subset": sum_sub, "T_all": sum_all,
            "blas_threads": compute.available_cpus(), "iter_seconds_subset": res["times"], "lls": res["lls"],
            "iter_seconds_80_extrapolated": steady * sum_all / sum_sub}


def worker_original(pin: str, pout: str, iters: int) -> int:
    cm = creamer.creamer_modules()
    import inference_utilities as iu  # noqa: E402  (Creamer's, unmodified)
    from mpi4py import MPI

    rank = MPI.COMM_WORLD.Get_rank()
    model = data = None
    if rank == 0:
        with open(pin, "rb") as fh:
            obj = pickle.load(fh)
        model, data = obj["model"], obj["data"]
    with tempfile.TemporaryDirectory() as td:
        res = iu.fit_em(model, data, num_steps=iters, save_folder=td, save_every=10**9)
    if rank == 0:
        model = res[1]
        cum = list(model.train_time)
        times = [cum[0]] + [b - a for a, b in zip(cum[:-1], cum[1:])]
        Path(pout).write_text(json.dumps({"times": times, "lls": [float(x) for x in model.log_likelihood]}))
    assert cm is not None
    return 0


def stage_fast(data, device, iters):
    import torch

    from src.models import lgssm_fast as lf

    torch.set_num_threads(compute.available_cpus())
    m = lf.as_fast(initial_model(data["cell_ids"]), device=device)
    info = {"device": device, "torch": torch.__version__}
    if device.startswith("cuda"):
        info["gpu"] = torch.cuda.get_device_name(0)
    res = run_em(m, data["emissions"], data["inputs"], iters,
                 on_iter=lambda it, s: print(f"[fast {device}] iteration {it + 1}: {s:.1f} s", flush=True))
    info.update({"iter_seconds": res["times"], "lls": res["lls"],
                 "first_iter_includes_cache_build": True,
                 "iter_seconds_steady": float(np.mean(res["times"][1:])) if iters > 1 else res["times"][0]})
    if device.startswith("cuda"):
        info["max_memory_allocated_gb"] = torch.cuda.max_memory_allocated() / 1e9
    import resource

    info["peak_rss_gb_process"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6
    return info


# ------------------------------------------------------------------ estimates
def iteration_plan(K, S, R_total, S_sim=20):
    """EM iterations in the preregistered plan (Section 8): M0, real + null fits, simulated controls."""
    m0 = 200
    real = 7 * K
    null = 8 * S * K
    sim = R_total * (3 + S_sim) * K  # per replicate: simulated-M0 warm-up + M1 + M2s + S_sim shuffles
    return {"M0": m0, "real": real, "null": null, "simulations": sim, "total": m0 + real + null + sim}


def estimates(sec_per_iter, session_h=11.5):
    rows = []
    for K in (25, 50, 100, 200):
        for S in (20, 50):
            for R in (40, 100):
                plan = iteration_plan(K, S, R)
                hours = {k: v * sec_per_iter / 3600 for k, v in plan.items()}
                rows.append({"K": K, "S": S, "R_total": R, "iterations": plan, "hours": hours,
                             "sessions_12h": math.ceil(hours["total"] / session_h)})
    return rows


def main() -> int:
    if "--worker-original" in sys.argv:
        i = sys.argv.index("--worker-original")
        return worker_original(sys.argv[i + 1], sys.argv[i + 2], int(sys.argv[i + 3]))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--iters", type=int, default=2, help="timed EM iterations per implementation")
    ap.add_argument("--stages", default="equivalence,original,original_single,fast_cpu,fast_gpu")
    args = ap.parse_args()
    set_seed(args.seed)  # nothing here is random; recorded for the run record
    stages = args.stages.split(",")
    out_dir = run_dir()
    ck_dir = checkpoint.checkpoint_dir(f"bench_estep_seed{args.seed}")
    state = (checkpoint.load(ck_dir) or ({}, {}))[0]

    try:
        import torch

        have_torch = True
        gpu = torch.cuda.is_available()
    except ImportError:
        have_torch, gpu = False, False
    devices = (["cpu"] + (["cuda"] if gpu else [])) if have_torch else []

    data = creamer.training_data_cached()
    print(f"[bench] {len(data['emissions'])} training animals, {len(data['cell_ids'])} neurons, "
          f"{sum(e.shape[0] for e in data['emissions'])} time points; torch={have_torch} gpu={gpu}", flush=True)

    def done(name, value):
        state[name] = value
        checkpoint.save(ck_dir, state)
        if compute.should_stop():
            print("[bench] time limit reached; rerun to resume", flush=True)
            raise SystemExit(checkpoint.EXIT_RESUMABLE)

    if "equivalence" in stages and "equivalence" not in state:
        done("equivalence", stage_equivalence(data, devices) if devices else {"skipped": "torch not installed"})
    passed = {d for d, r in state.get("equivalence", {}).get("devices", {}).items() if r["pass"]}
    if "original" in stages and "original" not in state:
        with tempfile.TemporaryDirectory() as td:
            done("original", stage_original(data, args.iters, Path(td)))
    if "original_single" in stages and "original_single" not in state:
        done("original_single", stage_original_single(data, args.iters))
    for name, dev in (("fast_cpu", "cpu"), ("fast_gpu", "cuda")):
        if name in stages and name not in state:
            if dev not in devices:
                done(name, {"skipped": "device not available"})
            elif dev not in passed:
                done(name, {"skipped": "failed or missing equivalence test: not used"})
            else:
                done(name, stage_fast(data, dev, args.iters + (1 if dev == "cuda" else 0)))

    timings = {}
    if "iter_seconds_80_extrapolated" in state.get("original", {}):
        timings["original_mpi4"] = state["original"]["iter_seconds_80_extrapolated"]
    if "iter_seconds_80_extrapolated" in state.get("original_single", {}):
        timings["original_single_process"] = state["original_single"]["iter_seconds_80_extrapolated"]
    for name in ("fast_cpu", "fast_gpu"):
        if "iter_seconds_steady" in state.get(name, {}):
            timings[name] = state[name]["iter_seconds_steady"]
    best = min(timings, key=timings.get) if timings else None
    result = {
        "tolerances": {"ll_rtol": LL_RTOL, "param_rtol": PARAM_RTOL},
        "stages": state,
        "seconds_per_em_iteration_80_animals": timings,
        "used_for_estimates": best,
        "estimates": {k: estimates(v) for k, v in timings.items()},
        "hardware": compute.hardware_summary(),
    }
    (out_dir / "bench_estep.json").write_text(json.dumps(result, indent=1))
    lines = ["# Job (a): E-step equivalence and EM timing", "",
             f"Tolerances: log-likelihood relative {LL_RTOL}; parameters {PARAM_RTOL} x max(1, max|theta|).", ""]
    for dev, r in state.get("equivalence", {}).get("devices", {}).items():
        lines.append(f"- equivalence {dev}: pass = {r['pass']}, max rel LL diff = {r['ll_max_rel_diff']:.2e}")
    lines += ["", "| implementation | s per EM iteration (80 animals) |", "|---|---|"]
    lines += [f"| {k} | {v:.1f} |" for k, v in timings.items()]
    if best:
        lines += ["", f"Estimates from `{best}` (hours; sessions of 11.5 h):", "",
                  "| K | S | R | M0 h | total h | sessions |", "|---|---|---|---|---|---|"]
        for row in result["estimates"][best]:
            lines.append(f"| {row['K']} | {row['S']} | {row['R_total']} | {row['hours']['M0']:.1f} | "
                         f"{row['hours']['total']:.1f} | {row['sessions_12h']} |")
    (out_dir / "bench_estep.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
