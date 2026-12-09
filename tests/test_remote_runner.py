import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import remote_runner  # noqa: E402


def test_jobs_file_parses_and_scripts_exist():
    cfg = remote_runner.load_config()
    assert cfg["jobs"], "kaggle/jobs.toml lists no job"
    assert all("--seed" in job for job in cfg["jobs"]), "every job needs a --seed"


def test_dry_run_prints_each_job():
    out = subprocess.run([sys.executable, "scripts/remote_runner.py", "--dry-run"],
                         cwd=REPO, capture_output=True, text=True, check=True).stdout
    for job in remote_runner.load_config()["jobs"]:
        assert job in out
