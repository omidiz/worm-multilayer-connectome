"""Engineering check of a compute platform (not a research result).

Records the hardware, confirms that BLAS uses all cores, that ``parallel_map``
gives identical results serially and in parallel, and (if present) that the GPU
works. Run it once per platform (Kaggle CPU, Kaggle GPU, Colab, cluster):

    python scripts/run_job.py --push -- scripts/check_env.py --seed 0

Outputs (in WORM_RUN_DIR): check_env.json.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import compute  # noqa: E402

compute.setup()  # before numpy: BLAS sized to all available cores

import numpy as np  # noqa: E402
from threadpoolctl import threadpool_limits  # noqa: E402

from src.config import run_dir, set_seed  # noqa: E402


def _matmul_seconds(a: np.ndarray, reps: int = 5) -> float:
    a @ a  # warm-up
    t0 = time.perf_counter()
    for _ in range(reps):
        a @ a
    return (time.perf_counter() - t0) / reps


def _task(item: tuple[int, int]) -> float:
    """A small, seeded linear-algebra task for the parallel_map check."""
    seed, n = item
    rng = np.random.default_rng(seed)
    m = rng.normal(size=(n, n))
    return float(np.linalg.slogdet(m @ m.T + n * np.eye(n))[1])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n", type=int, default=2000, help="matrix size for the BLAS benchmark")
    args = ap.parse_args()

    rng = set_seed(args.seed)
    a = rng.normal(size=(args.n, args.n))
    with threadpool_limits(limits=1):
        t1 = _matmul_seconds(a)
    tn = _matmul_seconds(a)
    n_cpu = compute.available_cpus()

    # parallel_map: same tasks serially (1 BLAS thread) and on all cores (one
    # worker per core, 1 BLAS thread each); results must be bitwise identical.
    items = [(s, 800) for s in compute.spawn_seeds(args.seed, 8 * n_cpu)]
    compute.parallel_map(_task, items[:n_cpu])  # warm-up: spawn cost not timed below
    t0 = time.perf_counter()
    serial = compute.parallel_map(_task, items, n_workers=1)
    t_serial = time.perf_counter() - t0
    t0 = time.perf_counter()
    parallel = compute.parallel_map(_task, items)
    t_parallel = time.perf_counter() - t0
    rel = np.abs(np.array(serial) - np.array(parallel)) / np.maximum(np.abs(np.array(serial)), 1e-300)

    gpu = {"device": compute.torch_device(), "gpus": compute.gpu_info()}
    if gpu["device"] == "cuda":
        import torch

        x = torch.randn(args.n, args.n, device="cuda", dtype=torch.float64)
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        for _ in range(5):
            x @ x
        torch.cuda.synchronize()
        gpu["matmul_float64_seconds"] = (time.perf_counter() - t0) / 5
        gpu["torch"] = torch.__version__

    out = {
        "seed": args.seed,
        "hardware": compute.hardware_summary(),
        "blas_matmul": {
            "n": args.n,
            "seconds_1_thread": t1,
            f"seconds_{n_cpu}_threads": tn,
            "speedup": t1 / tn,
        },
        "parallel_map": {
            "tasks": len(items),
            "seconds_serial": t_serial,
            "seconds_parallel": t_parallel,
            "speedup": t_serial / t_parallel,
            "identical_results": serial == parallel,
            "max_relative_difference": float(rel.max()),
            "note": "parallel includes process start-up; serial runs in the already started process",
        },
        "gpu": gpu,
    }
    path = run_dir() / "check_env.json"
    path.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({k: out[k] for k in ("blas_matmul", "parallel_map", "gpu")}, indent=2))
    return 0 if out["parallel_map"]["identical_results"] else 1


if __name__ == "__main__":
    sys.exit(main())
