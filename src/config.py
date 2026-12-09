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

DEFAULT_SEED = 0


def set_seed(seed: int = DEFAULT_SEED) -> np.random.Generator:
    """Seed Python's and NumPy's global RNGs and return a fresh Generator.

    Prefer passing the returned Generator explicitly instead of using global state.
    """
    random.seed(seed)
    np.random.seed(seed)
    return np.random.default_rng(seed)
