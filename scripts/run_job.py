"""Run one analysis script as a recorded job, optionally pushing its outputs to GitHub.

Works the same on Kaggle, Colab, a workstation or a cluster node. For every job it:

1. creates ``results/runs/<run_id>/`` and passes it to the script as ``WORM_RUN_DIR``;
2. sizes the BLAS thread pools to the available cores (or 1 thread per MPI rank);
3. sets a deadline (``WORM_DEADLINE_UNIX``) so long scripts can checkpoint and exit
   cleanly before the platform kills the session (Kaggle: 12 h);
4. streams stdout/stderr to the console and to ``log.txt``;
5. writes ``run.json`` (exact command, seed, git commit, hardware, package versions,
   timings, exit status, output files with SHA-256) and a readable ``summary.md``;
6. moves files above ``--max-file-mb`` to ``<run_dir>/large/`` (gitignored);
7. with ``--push``: commits the run directory and pushes it (token from
   ``GITHUB_TOKEN``; see src/publish.py).

Usage:
    python scripts/run_job.py -- scripts/check_env.py --seed 0
    python scripts/run_job.py --push --branch main --time-budget-h 11 -- scripts/x.py --seed 0
    python scripts/run_job.py --mpi 4 -- scripts/fit_model.py --seed 0   # MPI ranks

The job's exit code is returned. A run is always recorded and (with --push)
pushed, also when the script fails or times out, so failures are visible on GitHub.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import compute  # noqa: E402  (no numpy import here on purpose)

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = Path(os.environ.get("WORM_RESULTS_DIR", REPO_ROOT / "results"))
GRACE_S = 120  # after the deadline, SIGTERM; after GRACE_S more seconds, SIGKILL


def _git(*args: str) -> str:
    proc = subprocess.run(["git", "-C", str(REPO_ROOT), *args], capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else ""


def git_state() -> dict:
    status = _git("status", "--porcelain", "--untracked-files=no")
    return {
        "commit": _git("rev-parse", "HEAD") or None,
        "branch": _git("rev-parse", "--abbrev-ref", "HEAD") or None,
        "dirty": bool(status),
        "dirty_files": status.splitlines()[:50],
    }


def package_versions() -> dict:
    """Installed versions of every package pinned in requirements.txt (+ a few)."""
    names = []
    req = REPO_ROOT / "requirements.txt"
    if req.exists():
        for line in req.read_text().splitlines():
            line = line.split("#")[0].strip()
            if line:
                names.append(re.split(r"[=<>!~\[ ]", line, maxsplit=1)[0])
    names += ["torch", "mpi4py"]
    out = {}
    for name in dict.fromkeys(names):
        try:
            out[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            out[name] = None
    return out


def python_env() -> dict:
    """Which Python ran the job: a clean venv or the platform's own Python."""
    import importlib.machinery

    try:  # the file Python would find, whether or not it was run
        spec = importlib.machinery.PathFinder.find_spec("sitecustomize")
        found = spec.origin if spec else None
    except (ImportError, ValueError):
        found = "unknown"
    loaded = sys.modules.get("sitecustomize")
    if loaded is None:
        status = "none found" if found is None else "found but not loaded (failed at start-up)"
    elif getattr(loaded, "__file__", None) is None:
        status = "blocked by an empty stand-in"
    else:
        status = f"ran: {loaded.__file__}"
    return {
        "executable": sys.executable,
        "prefix": sys.prefix,
        "base_prefix": sys.base_prefix,
        "in_venv": sys.prefix != sys.base_prefix,
        "version": sys.version.split()[0],
        # platform import paths leaking into the job (should be null in a venv)
        # platform start-up code: which file exists, and whether it ran in this job
        "sitecustomize": {"found": found, "status": status},
        "import_path_env": {k: os.environ.get(k) for k in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP")},
    }


def sha256sum(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def is_gitignored(path: Path) -> bool:
    proc = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "check-ignore", "-q", str(path)], capture_output=True
    )
    return proc.returncode == 0


def collect_outputs(run_dir: Path, max_bytes: int) -> list[dict]:
    """List output files; move those above ``max_bytes`` into run_dir/large/."""
    large_dir = run_dir / "large"
    entries = []
    for path in sorted(p for p in run_dir.rglob("*") if p.is_file()):
        if path.name in {"run.json", "summary.md"}:
            continue
        rel = path.relative_to(run_dir)
        size = path.stat().st_size
        if size > max_bytes and large_dir not in path.parents:
            dest = large_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(path), dest)
            path, rel = dest, dest.relative_to(run_dir)
        entries.append(
            {
                "path": str(rel),
                "bytes": size,
                "sha256": sha256sum(path),
                "committed": not is_gitignored(path),
            }
        )
    return entries


def make_run_id(script: str, args: list[str], commit: str | None) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    stem = Path(script).stem
    seed = ""
    if "--seed" in args and args.index("--seed") + 1 < len(args):
        seed = f"_seed{args[args.index('--seed') + 1]}"
    return f"{stamp}_{stem}{seed}_{(commit or 'nogit')[:7]}"


def write_summary(run_dir: Path, rec: dict, log_tail: list[str]) -> None:
    hw = rec["hardware"]
    gpus = ", ".join(g["name"] for g in hw["gpus"]) or "none"
    lines = [
        f"# Run {rec['run_id']}",
        "",
        f"- **Status:** {rec['status']} (exit code {rec['exit_code']})",
        f"- **Command:** `{rec['command']}`",
        f"- **Code:** commit `{rec['git']['commit']}` on `{rec['git']['branch']}`"
        + (" (**uncommitted changes**)" if rec["git"]["dirty"] else ""),
        f"- **Started / finished (UTC):** {rec['started_utc']} / {rec['finished_utc']}"
        f" ({rec['wall_seconds']:.1f} s)",
        f"- **Hardware:** {hw['available_cpus']} CPU cores ({hw['cpu_model']}), "
        f"{hw['mem_total_gb']} GB RAM, GPU: {gpus}; platform: "
        + ("Kaggle" if hw["kaggle"] else hw["platform"]),
        f"- **Parallelism:** {rec['parallelism']}",
        f"- **Python:** {rec['python_env']['executable']} ("
        + ("clean venv" if rec["python_env"]["in_venv"] else "**platform Python, not a venv**") + ")",
        "",
        "## Outputs",
        "",
        "| File | Bytes | SHA-256 | In git |",
        "|---|---:|---|---|",
    ]
    for o in rec["outputs"]:
        lines.append(f"| `{o['path']}` | {o['bytes']} | `{o['sha256'][:16]}…` | {'yes' if o['committed'] else 'no'} |")
    lines += ["", "## Last lines of log.txt", "", "```", *log_tail, "```", ""]
    (run_dir / "summary.md").write_text("\n".join(lines))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", help="run name (default: script stem)")
    ap.add_argument("--threads", type=int, help="BLAS threads (default: all cores, or cores/ranks with --mpi)")
    ap.add_argument("--mpi", type=int, default=0, help="launch with mpiexec -n N (1 BLAS thread per rank)")
    ap.add_argument("--time-budget-h", type=float, default=None, help="hard wall-clock limit for the job")
    ap.add_argument("--max-file-mb", type=float, default=50.0, help="larger outputs go to large/ (not committed)")
    ap.add_argument("--push", action="store_true", help="commit and push the run directory")
    ap.add_argument("--branch", default=None, help="branch to push to (default: current branch)")
    ap.add_argument("cmd", nargs=argparse.REMAINDER, help="-- script.py [script args]")
    args = ap.parse_args()

    cmd = args.cmd[1:] if args.cmd[:1] == ["--"] else args.cmd
    if not cmd:
        ap.error("give the script to run after --")
    script, script_args = cmd[0], cmd[1:]

    git_info = git_state()
    run_id = make_run_id(args.name or script, script_args, git_info["commit"])
    run_dir = RESULTS_DIR / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=False)

    n_cpu = compute.available_cpus()
    if args.mpi:
        n_threads = args.threads or max(1, n_cpu // args.mpi)
        launcher = ["mpiexec", "-n", str(args.mpi)]
        parallelism = f"MPI {args.mpi} ranks x {n_threads} BLAS threads ({n_cpu} cores)"
    else:
        n_threads = args.threads or n_cpu
        launcher = []
        parallelism = f"1 process x {n_threads} BLAS threads ({n_cpu} cores); parallel_map uses {n_cpu} workers"

    env = os.environ.copy()
    env.update(compute.thread_env(n_threads))
    env.update(
        {
            "WORM_RUN_DIR": str(run_dir),
            "WORM_RUN_ID": run_id,
            "WORM_N_THREADS": str(n_threads),
            "PYTHONUNBUFFERED": "1",
            "PYTHONHASHSEED": "0",
            "MPLBACKEND": "Agg",
        }
    )
    if args.mpi:  # Kaggle and Colab run as root; Open MPI refuses that unless told
        env.setdefault("OMPI_ALLOW_RUN_AS_ROOT", "1")
        env.setdefault("OMPI_ALLOW_RUN_AS_ROOT_CONFIRM", "1")
    deadline = None
    if args.time_budget_h:
        deadline = time.time() + args.time_budget_h * 3600
        env[compute.DEADLINE_ENV] = f"{deadline:.0f}"

    full_cmd = [*launcher, sys.executable, script, *script_args]
    shown_cmd = shlex.join(["python", script, *script_args]) if not args.mpi else shlex.join(
        [*launcher, "python", script, *script_args]
    )
    print(f"[run_job] {run_id}\n[run_job] {parallelism}\n[run_job] $ {shown_cmd}", flush=True)

    started = datetime.now(timezone.utc)
    t0 = time.time()
    status = "ok"
    log_lines: list[str] = []
    with (run_dir / "log.txt").open("w") as log:
        proc = subprocess.Popen(
            full_cmd,
            cwd=REPO_ROOT,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            start_new_session=True,
        )

        def pump() -> None:  # copy the job's output to console + log.txt
            assert proc.stdout is not None
            for line in proc.stdout:
                sys.stdout.write(line)
                sys.stdout.flush()
                log.write(line)
                log.flush()
                log_lines.append(line.rstrip("\n"))
                del log_lines[:-40]

        reader = threading.Thread(target=pump, daemon=True)
        reader.start()
        killed_at = None
        while proc.poll() is None:
            now = time.time()
            if deadline and now > deadline and killed_at is None:
                status = "timeout"
                print(f"[run_job] time budget reached: SIGTERM", flush=True)
                os.killpg(proc.pid, signal.SIGTERM)
                killed_at = now
            elif killed_at and now > killed_at + GRACE_S:
                os.killpg(proc.pid, signal.SIGKILL)
            time.sleep(0.5)
        reader.join(timeout=30)
    exit_code = proc.returncode
    if status == "ok" and exit_code == 75:  # src.checkpoint.EXIT_RESUMABLE
        status = "stopped_resumable"
    elif status == "ok" and exit_code != 0:
        status = "failed"
    finished = datetime.now(timezone.utc)

    import importlib  # hardware info after the job: BLAS details need numpy loaded

    try:
        importlib.import_module("numpy")
    except ImportError:
        pass
    rec = {
        "run_id": run_id,
        "status": status,
        "exit_code": exit_code,
        "command": shown_cmd,
        "script": script,
        "script_args": script_args,
        "started_utc": started.isoformat(timespec="seconds"),
        "finished_utc": finished.isoformat(timespec="seconds"),
        "wall_seconds": round(time.time() - t0, 3),
        "time_budget_h": args.time_budget_h,
        "parallelism": parallelism,
        "blas_threads": n_threads,
        "mpi_ranks": args.mpi or None,
        "git": git_info,
        "hardware": compute.hardware_summary(),
        "python_env": python_env(),
        "packages": package_versions(),
        "outputs": collect_outputs(run_dir, int(args.max_file_mb * 1024**2)),
    }
    (run_dir / "run.json").write_text(json.dumps(rec, indent=2) + "\n")
    write_summary(run_dir, rec, log_lines[-40:])
    print(f"[run_job] {status} (exit {exit_code}) in {rec['wall_seconds']:.1f} s -> {run_dir}", flush=True)

    if args.push:
        from src import publish

        msg = f"Run {run_id}: {status}\n\nCommand: {shown_cmd}\nCode commit: {git_info['commit']}"
        try:
            pushed = publish.publish(REPO_ROOT, [run_dir], msg, branch=args.branch)
            print(f"[run_job] {'pushed' if pushed else 'nothing to push'}", flush=True)
        except publish.PublishError as e:
            print(f"[run_job] PUSH FAILED: {e}", file=sys.stderr, flush=True)
            return exit_code or 3
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
