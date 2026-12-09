import json
import subprocess
import sys
from pathlib import Path

from src import publish

REPO = Path(__file__).resolve().parents[1]


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


def test_redact_hides_token():
    assert "s3cret" not in publish._redact("fatal: https://x:s3cret@github.com", "s3cret")


def test_publish_to_local_remote(tmp_path, monkeypatch):
    monkeypatch.delenv(publish.TOKEN_ENV, raising=False)
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    work = tmp_path / "work"
    subprocess.run(["git", "clone", "-q", str(remote), str(work)], check=True, capture_output=True)
    _git(work, "config", "user.name", "Test")
    _git(work, "config", "user.email", "test@example.com")
    _git(work, "checkout", "-q", "-b", "main")
    out = work / "results" / "runs" / "r1" / "a.json"
    out.parent.mkdir(parents=True)
    out.write_text("{}\n")
    assert publish.publish(work, [out.parent], "Run r1", branch="main")
    assert not publish.publish(work, [out.parent], "Run r1 again", branch="main")
    log = subprocess.run(["git", "-C", str(remote), "log", "--oneline", "main"], capture_output=True, text=True)
    assert "Run r1" in log.stdout


def test_run_job_records_run(tmp_path):
    script = tmp_path / "job.py"
    script.write_text(
        "import os, pathlib\n"
        "d = pathlib.Path(os.environ['WORM_RUN_DIR'])\n"
        "(d / 'out.txt').write_text(os.environ['OMP_NUM_THREADS'])\n"
        "print('hello from job')\n"
    )
    env = {"WORM_RESULTS_DIR": str(tmp_path / "results"), "PATH": "/usr/bin:/bin"}
    proc = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "run_job.py"), "--threads", "2", "--", str(script), "--seed", "7"],
        capture_output=True, text=True, env=env, cwd=REPO,
    )
    assert proc.returncode == 0, proc.stderr
    (run_dir,) = (tmp_path / "results" / "runs").iterdir()
    rec = json.loads((run_dir / "run.json").read_text())
    assert rec["status"] == "ok" and rec["blas_threads"] == 2
    assert "_seed7_" in rec["run_id"]
    assert rec["python_env"]["executable"] == sys.executable
    assert rec["python_env"]["in_venv"] == (sys.prefix != sys.base_prefix)
    assert (run_dir / "out.txt").read_text() == "2"
    assert "hello from job" in (run_dir / "log.txt").read_text()
    assert {o["path"] for o in rec["outputs"]} == {"out.txt", "log.txt"}
    assert (run_dir / "summary.md").exists()


def test_run_job_timeout(tmp_path):
    script = tmp_path / "slow.py"
    script.write_text("import time\ntime.sleep(60)\n")
    env = {"WORM_RESULTS_DIR": str(tmp_path / "results"), "PATH": "/usr/bin:/bin"}
    proc = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "run_job.py"), "--time-budget-h", "0.0005", "--", str(script)],
        capture_output=True, text=True, env=env, cwd=REPO, timeout=60,
    )
    (run_dir,) = (tmp_path / "results" / "runs").iterdir()
    assert json.loads((run_dir / "run.json").read_text())["status"] == "timeout"
    assert proc.returncode != 0
