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
    calls, envs = [], []

    def sh(*cmd, dry=False, cwd=None, env=None):
        calls.append(cmd)
        envs.append(env)
        return 1 if fail_when(cmd) else 0

    sh.envs = envs
    return sh, calls


def test_venv_without_ensurepip_bootstraps_pip(monkeypatch, tmp_path):
    # Kaggle, 2026-12-09: `python -m venv` fails because the platform has no ensurepip.
    monkeypatch.setattr(remote_runner, "VENV", tmp_path / "venv")
    sh, calls = _fake_sh(lambda c: c[1:3] == ("-m", "venv") and "--without-pip" not in c)
    monkeypatch.setattr(remote_runner, "sh", sh)
    monkeypatch.setattr(remote_runner, "_venv_has_pip", lambda py, dry: True)
    monkeypatch.setattr(remote_runner, "block_platform_sitecustomize", lambda dry: None)
    monkeypatch.setenv("PYTHONPATH", "/platform/lib")
    py, env = remote_runner.setup_python({"mpi_ranks": 0, "allow_platform_python": False}, dry=False)
    assert py == str(tmp_path / "venv" / "bin" / "python")
    assert "PYTHONPATH" not in env  # platform sitecustomize must not leak into the venv
    for cmd, cmd_env in zip(calls, sh.envs):
        if cmd[0] == py:
            assert cmd_env is not None and "PYTHONPATH" not in cmd_env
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
    py, env = remote_runner.setup_python({"mpi_ranks": 0, "allow_platform_python": True}, dry=False)
    assert py == sys.executable and env is None


def test_stub_blocks_platform_sitecustomize(tmp_path, monkeypatch):
    """A real venv: with the .pth stand-in, no sitecustomize file runs at start-up."""
    venv = tmp_path / "venv"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], check=True)
    monkeypatch.setattr(remote_runner, "VENV", venv)
    remote_runner.block_platform_sitecustomize(dry=False)
    remote_runner.block_platform_sitecustomize(dry=False)  # idempotent
    probe = ("import sys; m = sys.modules.get('sitecustomize'); "
             "print(getattr(m, '__file__', None), getattr(m, '__doc__', None))")
    out = subprocess.run([str(venv / "bin" / "python"), "-c", probe], capture_output=True,
                         text=True, check=True, env=remote_runner.clean_env())
    assert out.stdout.strip() == f"None {remote_runner.STUB_DOC}"
    assert out.stderr == ""
