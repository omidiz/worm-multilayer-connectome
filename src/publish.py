"""Commit result files and push them to GitHub (used by Kaggle runs).

Authentication: a GitHub token in the environment variable ``GITHUB_TOKEN``
(on Kaggle: a notebook Secret, see notebooks/kaggle_runner.ipynb). The token is
passed to git as an HTTP header for one command only; it is never written to
.git/config, never printed, and is redacted from any error message.

Without a token the push uses whatever credentials git already has (e.g. a local
remote in tests, or an SSH remote on a workstation).
"""

from __future__ import annotations

import base64
import os
import subprocess
import time
from pathlib import Path
from typing import Sequence

TOKEN_ENV = "GITHUB_TOKEN"


class PublishError(RuntimeError):
    pass


def _redact(text: str, token: str | None) -> str:
    if token:
        text = text.replace(token, "***")
        text = text.replace(base64.b64encode(f"x-access-token:{token}".encode()).decode(), "***")
    return text


def auth_args(token: str | None) -> list[str]:
    """git ``-c`` arguments that authenticate one command to github.com."""
    if not token:
        return []
    basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    return ["-c", f"http.https://github.com/.extraheader=AUTHORIZATION: basic {basic}"]


def git(repo: Path, *args: str, token: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    """Run a git command in ``repo``; output and errors are token-redacted."""
    cmd = ["git", *auth_args(token), "-C", str(repo), *args]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    proc.stdout = _redact(proc.stdout, token)
    proc.stderr = _redact(proc.stderr, token)
    if check and proc.returncode != 0:
        shown = " ".join(["git", "-C", str(repo), *args])
        raise PublishError(f"{shown} failed ({proc.returncode}):\n{proc.stderr.strip()}")
    return proc


def current_branch(repo: Path) -> str:
    return git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()


def commit_paths(repo: Path, paths: Sequence[Path | str], message: str) -> bool:
    """Stage ``paths`` (respecting .gitignore) and commit; False if nothing changed."""
    rel = [str(Path(p).resolve().relative_to(repo.resolve())) for p in paths]
    git(repo, "add", "--", *rel)
    if git(repo, "diff", "--cached", "--quiet", check=False).returncode == 0:
        return False
    git(repo, "commit", "-m", message)
    return True


def push(repo: Path, branch: str | None = None, remote: str = "origin", retries: int = 4) -> None:
    """Push HEAD to ``remote/branch``; on rejection, rebase on the remote and retry.

    Network errors and non-fast-forward rejections are retried with exponential
    backoff (2, 4, 8, 16 s). Each run writes its own directory, so rebases do not
    conflict.
    """
    token = os.environ.get(TOKEN_ENV) or None
    branch = branch or current_branch(repo)
    last = ""
    for attempt in range(retries + 1):
        proc = git(repo, "push", remote, f"HEAD:refs/heads/{branch}", token=token, check=False)
        if proc.returncode == 0:
            return
        last = proc.stderr.strip()
        if attempt == retries:
            break
        time.sleep(2 ** (attempt + 1))
        fetched = git(repo, "fetch", remote, branch, token=token, check=False)
        if fetched.returncode == 0:
            rebased = git(repo, "rebase", "FETCH_HEAD", check=False)
            if rebased.returncode != 0:
                git(repo, "rebase", "--abort", check=False)
                raise PublishError(f"rebase on {remote}/{branch} failed:\n{rebased.stderr.strip()}")
    raise PublishError(f"push to {remote}/{branch} failed after {retries + 1} attempts:\n{last}")


def publish(repo: Path, paths: Sequence[Path | str], message: str, branch: str | None = None) -> bool:
    """Commit ``paths`` and push; returns False if there was nothing to commit."""
    if not commit_paths(repo, paths, message):
        return False
    push(repo, branch)
    return True
