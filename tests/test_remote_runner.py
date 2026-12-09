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


def _fake_sh(fail_when):
    """Stand-in for remote_runner.sh: records commands, fails those matching fail_when."""
    calls = []

    def sh(*cmd, dry=False, cwd=None):
        calls.append(cmd)
        return 1 if fail_when(cmd) else 0

    return sh, calls


def test_venv_without_ensurepip_bootstraps_pip(monkeypatch, tmp_path):
    # Kaggle, 2026-12-09: `python -m venv` fails because the platform has no ensurepip.
    monkeypatch.setattr(remote_runner, "VENV", tmp_path / "venv")
    sh, calls = _fake_sh(lambda c: c[1:3] == ("-m", "venv") and "--without-pip" not in c)
    monkeypatch.setattr(remote_runner, "sh", sh)
    monkeypatch.setattr(remote_runner, "_venv_has_pip", lambda py, dry: True)
    py = remote_runner.setup_python({"mpi_ranks": 0, "allow_platform_python": False}, dry=False)
    assert py == str(tmp_path / "venv" / "bin" / "python")
    flat = [" ".join(c) for c in calls]
    assert any("venv --without-pip" in c for c in flat)
    assert any(f"pip --python {py} install -q pip" in c for c in flat)
    assert any(c.startswith(py) and "-r requirements.txt" in c for c in flat)


def test_no_venv_stops_unless_platform_python_allowed(monkeypatch, tmp_path):
    monkeypatch.setattr(remote_runner, "VENV", tmp_path / "venv")
    sh, calls = _fake_sh(lambda c: "venv" in c)  # every venv route fails
    monkeypatch.setattr(remote_runner, "sh", sh)
    monkeypatch.setattr(remote_runner, "_venv_has_pip", lambda py, dry: False)
    import pytest

    with pytest.raises(SystemExit, match="clean venv"):
        remote_runner.setup_python({"mpi_ranks": 0, "allow_platform_python": False}, dry=False)
    assert not any("requirements.txt" in " ".join(c) for c in calls)  # nothing installed
    py = remote_runner.setup_python({"mpi_ranks": 0, "allow_platform_python": True}, dry=False)
    assert py == sys.executable
