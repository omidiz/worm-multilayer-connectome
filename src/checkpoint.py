"""Atomic checkpoints for long, resumable jobs (EM fits, shuffle loops).

Species-agnostic. A long job saves its state every iteration (or every few
minutes) and, when started again with the same arguments, resumes from the last
complete checkpoint. Writes are atomic (temporary file + rename), so a job killed
mid-write never leaves a corrupt checkpoint.

Checkpoint location: ``WORM_CHECKPOINT_DIR`` if set (e.g. a persistent disk on a
cluster, Google Drive on Colab, or an attached earlier Kaggle output), else
``results/checkpoints/`` (gitignored; stable across runs on the same machine). Fits write
their state with ``save`` and check ``src.compute.should_stop()`` once per
iteration; when time runs out they save and exit with code 75
(``EXIT_RESUMABLE``), so the runner can tell "stopped to be resumed" from "failed".
"""

from __future__ import annotations

import json
import os
import pickle
import tempfile
from pathlib import Path
from typing import Any

EXIT_RESUMABLE = 75  # EX_TEMPFAIL: stopped cleanly at the deadline; rerun to resume


def checkpoint_dir(job_key: str) -> Path:
    """Directory for the checkpoints of one job (``job_key`` names the job + seed)."""
    base = os.environ.get("WORM_CHECKPOINT_DIR")
    if base:
        root = Path(base)
    else:
        from src.config import RESULTS_DIR

        root = RESULTS_DIR / "checkpoints"
    path = root / job_key
    path.mkdir(parents=True, exist_ok=True)
    return path


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def save(directory: Path, state: Any, meta: dict | None = None) -> Path:
    """Atomically write ``state`` (any picklable object) and a JSON ``meta`` file.

    ``meta`` should include at least the iteration number and the arguments that
    define the job, so a resumed run can check it continues the same job.
    """
    path = Path(directory) / "state.pkl"
    _atomic_write(path, pickle.dumps(state, protocol=pickle.HIGHEST_PROTOCOL))
    _atomic_write(Path(directory) / "meta.json", (json.dumps(meta or {}, indent=2) + "\n").encode())
    return path


def load(directory: Path, expect: dict | None = None) -> tuple[Any, dict] | None:
    """Return ``(state, meta)`` of the last checkpoint, or None if there is none.

    If ``expect`` is given, every key in it must match the saved meta; otherwise a
    ValueError is raised (resuming a different job would silently mix results).
    Only load checkpoints this project wrote: pickle can execute code.
    """
    directory = Path(directory)
    state_path, meta_path = directory / "state.pkl", directory / "meta.json"
    if not state_path.exists() or not meta_path.exists():
        return None
    meta = json.loads(meta_path.read_text())
    for key, value in (expect or {}).items():
        if meta.get(key) != value:
            raise ValueError(f"checkpoint in {directory} has {key}={meta.get(key)!r}, expected {value!r}")
    with state_path.open("rb") as f:
        state = pickle.load(f)
    return state, meta
