"""Project-wide paths and seed handling."""

from __future__ import annotations

import os
import random
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("WORM_DATA_DIR", REPO_ROOT / "data"))
RESULTS_DIR = Path(os.environ.get("WORM_RESULTS_DIR", REPO_ROOT / "results"))
FIGURES_DIR = RESULTS_DIR / "figures"
RUNS_DIR = RESULTS_DIR / "runs"

DEFAULT_SEED = 0


def set_seed(seed: int = DEFAULT_SEED) -> np.random.Generator:
    """Seed Python's and NumPy's global RNGs and return a fresh Generator.

    Prefer passing the returned Generator explicitly instead of using global state.
    """
    random.seed(seed)
    np.random.seed(seed)
    return np.random.default_rng(seed)


def run_dir() -> Path:
    """Output directory of the current run.

    scripts/run_job.py sets WORM_RUN_DIR to results/runs/<run_id>/; when a script is
    started directly, outputs go to results/runs/local/.
    """
    path = Path(os.environ.get("WORM_RUN_DIR", RUNS_DIR / "local"))
    path.mkdir(parents=True, exist_ok=True)
    return path
