"""Run the jobs listed in kaggle/jobs.toml on a remote platform (Kaggle, Colab).

Started by notebooks/kaggle_runner.ipynb after it has cloned the repository, so
the logic always comes from the current repository, never from an old copy of
the notebook. Uses only the standard library (it runs in the platform's Python).

Steps: create a clean venv with requirements.txt (fallback: platform Python),
optionally install MPI and download data, then run each job through
scripts/run_job.py with the remaining session time as its budget, pushing each
run folder when the job ends (if push = true and GITHUB_TOKEN is set).

Usage:
    python scripts/remote_runner.py --session-start <unix time> [--dry-run]
"""

from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
import time
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG = REPO_ROOT / "kaggle" / "jobs.toml"
VENV = Path(os.environ.get("WORM_VENV", "/tmp/worm-venv"))


def load_config(path: Path = CONFIG) -> dict:
    cfg = tomllib.loads(path.read_text())
    cfg.setdefault("jobs", [])
    cfg.setdefault("download", [])
    cfg.setdefault("mpi_ranks", 0)
    cfg.setdefault("push", True)
    cfg.setdefault("session_limit_h", 12.0)
    cfg.setdefault("safety_margin_h", 0.5)
    for job in cfg["jobs"]:
        script = shlex.split(job)[0]
        if not (REPO_ROOT / script).is_file():
            raise SystemExit(f"[runner] job script not found: {script}")
    return cfg


def sh(*cmd: str, dry: bool = False, cwd: Path = REPO_ROOT) -> int:
    print("$", shlex.join(cmd), flush=True)
    if dry:
        return 0
    return subprocess.run(cmd, cwd=cwd).returncode


def setup_python(cfg: dict, dry: bool) -> str:
    """Python with exactly the pinned requirements (clean venv when possible)."""
    py = str(VENV / "bin" / "python")
    ok = True
    if not dry and not Path(py).exists():
        ok = sh(sys.executable, "-m", "venv", str(VENV)) == 0
    if ok:
        ok = sh(py, "-m", "pip", "install", "-q", "--upgrade", "pip", dry=dry) == 0
    if not ok:
        print("[runner] venv not available: using the platform Python", flush=True)
        py = sys.executable
    if sh(py, "-m", "pip", "install", "-q", "-r", "requirements.txt", dry=dry) != 0:
        raise SystemExit("[runner] pip install -r requirements.txt failed")
    if cfg["mpi_ranks"]:
        sh("bash", "-c", "command -v mpiexec || (apt-get -qq update && apt-get -qq install -y openmpi-bin libopenmpi-dev)", dry=dry)
        sh(py, "-m", "pip", "install", "-q", "mpi4py", dry=dry)  # version pinned in Phase 4
    return py


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session-start", type=float, default=time.time())
    ap.add_argument("--branch", default="main")
    ap.add_argument("--dry-run", action="store_true", help="print the commands only")
    args = ap.parse_args()

    cfg = load_config()
    print(f"[runner] run_note: {cfg.get('run_note', '')}", flush=True)
    if cfg["push"] and not os.environ.get("GITHUB_TOKEN") and not args.dry_run:
        raise SystemExit(
            "[runner] push = true but no GITHUB_TOKEN: attach the Kaggle Secret GITHUB_TOKEN "
            "to this notebook (Add-ons -> Secrets)"
        )
    git_cfg = cfg.get("git", {})
    if git_cfg:
        sh("git", "config", "user.name", git_cfg["name"], dry=args.dry_run)
        sh("git", "config", "user.email", git_cfg["email"], dry=args.dry_run)

    py = setup_python(cfg, args.dry_run)
    if cfg["download"]:
        if sh(py, "scripts/download_data.py", "--only", *cfg["download"], dry=args.dry_run) != 0:
            raise SystemExit("[runner] download failed (see the host named above); no job run")

    results = []
    for job in cfg["jobs"]:
        used_h = (time.time() - args.session_start) / 3600
        left_h = cfg["session_limit_h"] - cfg["safety_margin_h"] - used_h
        if left_h < 0.1:
            print(f"[runner] no time left for: {job}", flush=True)
            results.append((job, "not started"))
            continue
        cmd = [py, "scripts/run_job.py", "--time-budget-h", f"{left_h:.2f}"]
        if cfg["push"]:
            cmd += ["--push", "--branch", args.branch]
        if cfg["mpi_ranks"]:
            cmd += ["--mpi", str(cfg["mpi_ranks"])]
        cmd += ["--", *shlex.split(job)]
        results.append((job, sh(*cmd, dry=args.dry_run)))

    print("\n[runner] summary (exit codes: 0 ok, 75 stopped at time limit / resumable):", flush=True)
    for job, rc in results:
        print(f"  {rc!s:>12}  {job}", flush=True)
    return 0 if all(rc == 0 for _, rc in results) else 1


if __name__ == "__main__":
    sys.exit(main())
