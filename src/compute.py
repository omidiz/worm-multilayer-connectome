"""Compute resources: CPU cores, BLAS threads, optional GPU, time budget, parallel map.

Species-agnostic. Entry-point scripts should import this module and call
``setup()`` **before** importing numpy / scipy, so that the BLAS thread pools are
created with the right size:

    from src import compute
    compute.setup()            # all available cores for BLAS in this process
    import numpy as np

Two ways to use the cores (never both at once, to avoid oversubscription):

1. One process, multithreaded BLAS (large matrix operations): ``setup()``.
2. Many independent tasks (shuffles, seeds, animals): ``parallel_map(fn, items)``,
   which starts one worker per core with 1 BLAS thread each.

GPU use is optional: ``torch_device()`` returns "cuda" only when PyTorch with a
working CUDA device is installed (as on Kaggle GPU sessions); otherwise "cpu".
No module may require a GPU.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

THREAD_ENV_VARS = (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "BLIS_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "NUMEXPR_NUM_THREADS",
)
DEADLINE_ENV = "WORM_DEADLINE_UNIX"  # absolute UNIX time set by scripts/run_job.py
NCPU_ENV = "WORM_N_CPUS"  # manual override of the detected core count


# --------------------------------------------------------------------------- CPU


def _cgroup_cpu_limit() -> float | None:
    """CPU quota imposed by the container (cgroup v2 or v1), in cores, or None."""
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()[:2]
        if quota != "max":
            return int(quota) / int(period)
    except (OSError, ValueError):
        pass
    try:
        quota = int(Path("/sys/fs/cgroup/cpu/cpu.cfs_quota_us").read_text())
        period = int(Path("/sys/fs/cgroup/cpu/cpu.cfs_period_us").read_text())
        if quota > 0 and period > 0:
            return quota / period
    except (OSError, ValueError):
        pass
    return None


def available_cpus() -> int:
    """Number of CPU cores this process may actually use.

    Order: ``WORM_N_CPUS`` override, then the minimum of the scheduler affinity
    mask and the container (cgroup) quota. ``os.cpu_count()`` alone can report the
    host's cores rather than the container's.
    """
    override = os.environ.get(NCPU_ENV)
    if override:
        return max(1, int(override))
    try:
        n = len(os.sched_getaffinity(0))
    except AttributeError:  # macOS / Windows
        n = os.cpu_count() or 1
    limit = _cgroup_cpu_limit()
    if limit is not None:
        n = min(n, max(1, int(limit)))
    return max(1, n)


def thread_env(n_threads: int) -> dict[str, str]:
    """Environment variables that size the BLAS / OpenMP thread pools."""
    return {var: str(int(n_threads)) for var in THREAD_ENV_VARS}


def configure_threads(n_threads: int | None = None) -> int:
    """Set BLAS / OpenMP threads for this process; returns the number used.

    Environment variables only take effect if set before numpy is imported. If
    numpy is already imported, threadpoolctl is used to resize the live pools.
    """
    n = int(n_threads) if n_threads else available_cpus()
    os.environ.update(thread_env(n))
    if "numpy" in sys.modules:
        try:
            from threadpoolctl import threadpool_limits

            threadpool_limits(limits=n)
        except ImportError:
            pass
    return n


def setup(n_threads: int | None = None) -> dict[str, Any]:
    """Configure threads for a single-process, multithreaded run; return a summary.

    If ``WORM_N_THREADS`` is set (scripts/run_job.py sets it, e.g. 1 per MPI rank),
    it is used unless ``n_threads`` is given explicitly.
    """
    if n_threads is None and os.environ.get("WORM_N_THREADS"):
        n_threads = int(os.environ["WORM_N_THREADS"])
    n = configure_threads(n_threads)
    return {"cpus": available_cpus(), "blas_threads": n, "device": torch_device()}


# --------------------------------------------------------------------------- GPU


def gpu_info() -> list[dict[str, str]]:
    """NVIDIA GPUs visible to this process (empty list if none or no driver)."""
    if shutil.which("nvidia-smi") is None:
        return []
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=20,
            check=True,
        ).stdout
    except (subprocess.SubprocessError, OSError):
        return []
    gpus = []
    for line in out.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) == 3:
            gpus.append({"name": parts[0], "memory": parts[1], "driver": parts[2]})
    return gpus


def torch_device(prefer_gpu: bool = True) -> str:
    """"cuda" if PyTorch can use a GPU (and prefer_gpu), else "cpu".

    Does not import torch unless a GPU driver is present, so CPU-only runs stay
    light. Set ``WORM_DISABLE_GPU=1`` to force the CPU.
    """
    if not prefer_gpu or os.environ.get("WORM_DISABLE_GPU") == "1" or not gpu_info():
        return "cpu"
    try:
        import torch
    except ImportError:
        return "cpu"
    return "cuda" if torch.cuda.is_available() else "cpu"


# ---------------------------------------------------------------- hardware info


def _blas_info() -> list[dict[str, Any]]:
    if "numpy" not in sys.modules:
        return []
    try:
        from threadpoolctl import threadpool_info
    except ImportError:
        return []
    keys = ("internal_api", "num_threads", "version", "threading_layer", "architecture")
    return [{k: p.get(k) for k in keys} for p in threadpool_info()]


def hardware_summary() -> dict[str, Any]:
    """CPU, memory, GPU, BLAS and platform facts for run manifests."""
    mem_gb = None
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                mem_gb = round(int(line.split()[1]) / 1024**2, 2)
                break
    except OSError:
        pass
    cpu_model = None
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return {
        "available_cpus": available_cpus(),
        "os_cpu_count": os.cpu_count(),
        "cgroup_cpu_limit": _cgroup_cpu_limit(),
        "cpu_model": cpu_model,
        "mem_total_gb": mem_gb,
        "gpus": gpu_info(),
        "blas": _blas_info(),
        "thread_env": {v: os.environ.get(v) for v in THREAD_ENV_VARS},
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "kaggle": bool(os.environ.get("KAGGLE_KERNEL_RUN_TYPE")),
    }


# ------------------------------------------------------------------ time budget


def deadline() -> float | None:
    """Absolute UNIX time by which the run must have stopped, or None."""
    value = os.environ.get(DEADLINE_ENV)
    return float(value) if value else None


def seconds_left() -> float:
    """Seconds until the deadline (inf if no deadline is set)."""
    d = deadline()
    return float("inf") if d is None else d - time.time()


def should_stop(margin_s: float = 600.0) -> bool:
    """True when less than ``margin_s`` seconds remain: save a checkpoint and exit.

    Long loops (EM iterations, shuffles) should call this once per iteration.
    """
    return seconds_left() < margin_s


# ----------------------------------------------------------------- parallel map


def _worker_init(n_threads: int) -> None:
    os.environ.update(thread_env(n_threads))
    os.environ["WORM_N_THREADS"] = str(n_threads)
    try:
        from threadpoolctl import threadpool_limits

        threadpool_limits(limits=n_threads)
    except ImportError:
        pass


def parallel_map(
    fn: Callable[[Any], Any],
    items: Iterable[Any],
    n_workers: int | None = None,
    threads_per_worker: int = 1,
) -> list[Any]:
    """Apply ``fn`` to each item in parallel processes; results keep input order.

    - ``fn`` must be a module-level function (picklable); scripts must use the
      ``if __name__ == "__main__":`` guard because workers are spawned.
    - Default: one worker per available core, each with ``threads_per_worker``
      (default 1) BLAS threads.
    - Every task runs with exactly ``threads_per_worker`` BLAS threads, also in
      serial mode (``n_workers=1``, in this process). BLAS results can differ in
      the last bits between thread counts (different summation order), so fixing
      the thread count per task makes results **bitwise identical whatever the
      number of workers** (on the same BLAS library).
    - For reproducibility, put the random seed inside each item (see
      ``spawn_seeds``); never rely on global RNG state in workers.
    """
    items = list(items)
    n_cpu = available_cpus()
    n_workers = min(n_workers or max(1, n_cpu // threads_per_worker), max(1, len(items)))
    if n_workers <= 1:
        try:
            from threadpoolctl import threadpool_limits
        except ImportError:
            return [fn(x) for x in items]
        with threadpool_limits(limits=threads_per_worker):
            return [fn(x) for x in items]
    ctx = get_context("spawn")
    with ProcessPoolExecutor(
        max_workers=n_workers,
        mp_context=ctx,
        initializer=_worker_init,
        initargs=(threads_per_worker,),
    ) as pool:
        return list(pool.map(fn, items))


def spawn_seeds(seed: int, n: int) -> list[int]:
    """``n`` independent, reproducible child seeds derived from ``seed``."""
    import numpy as np

    children = np.random.SeedSequence(seed).spawn(n)
    return [int(c.generate_state(1)[0]) for c in children]


def chunk(seq: Sequence[Any], n_chunks: int) -> list[list[Any]]:
    """Split ``seq`` into ``n_chunks`` contiguous, nearly equal parts."""
    n_chunks = max(1, min(n_chunks, len(seq)))
    k, r = divmod(len(seq), n_chunks)
    out, start = [], 0
    for i in range(n_chunks):
        end = start + k + (1 if i < r else 0)
        out.append(list(seq[start:end]))
        start = end
    return out
