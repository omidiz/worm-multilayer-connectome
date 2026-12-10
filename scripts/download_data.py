"""Download and verify all raw data into DATA_DIR (default ./data, override with WORM_DATA_DIR).

Usage:
    python scripts/download_data.py                       # every source
    python scripts/download_data.py --only creamer2025_data creamer2025_code
    python scripts/download_data.py --verify-only         # checksums of what is on disk
    python scripts/download_data.py --print-checksums     # report digests of files with no recorded SHA-256

Rules (CLAUDE.md): everything is fetched from its original host by this script
(never copied from temporary folders); never substitute synthetic data. If a
download fails or a host is blocked, the script names the host and exits non-zero.
Locked sources (unc-31) are downloaded and checksummed only: never extracted.
Writes DATA_DIR/celegans/download_manifest.json (path, bytes, SHA-256, source).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import requests  # noqa: E402

from src.config import DATA_DIR  # noqa: E402
from src.data.celegans import sources as reg  # noqa: E402

UA = {"User-Agent": "worm-multilayer-connectome-downloader/1.0 (research; python-requests)"}
MANIFEST_DIR = Path(reg.__file__).parent / "manifests"


class DownloadError(Exception):
    def __init__(self, host: str, msg: str):
        super().__init__(f"host {host}: {msg}")
        self.host = host


def sha256sum(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def md5sum(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str, dest: Path, retries: int = 4) -> None:
    """Stream url to dest atomically (dest.part, then rename)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    host = urlparse(url).hostname or "?"
    last = None
    for attempt in range(retries):
        try:
            with requests.get(url, stream=True, timeout=120, headers=UA, allow_redirects=True) as r:
                if r.status_code != 200:
                    raise DownloadError(host, f"HTTP {r.status_code} for {url}")
                ctype = r.headers.get("content-type", "")
                with tmp.open("wb") as f:
                    for chunk in r.iter_content(chunk_size=1 << 20):
                        f.write(chunk)
            if "text/html" in ctype and dest.suffix.lower() not in (".html", ".htm"):
                head = tmp.read_bytes()[:2000].lower()
                if b"<html" in head or b"<!doctype html" in head:
                    raise DownloadError(host, f"got an HTML page instead of {dest.name} (blocked or challenge page)")
            tmp.replace(dest)
            return
        except DownloadError:
            raise
        except requests.RequestException as e:
            last = e
            print(f"[retry {attempt + 1}/{retries}] {url}: {e}", file=sys.stderr, flush=True)
    raise DownloadError(host, str(last))


def check(path: Path, expected: str | None, failures: list, label: str) -> str:
    digest = sha256sum(path)
    if expected is None:
        print(f"[new ] {label}: sha256 {digest} (no recorded checksum yet)")
    elif digest != expected:
        failures.append((label, "checksum", f"expected {expected}, got {digest}"))
        print(f"[FAIL] {label}: checksum mismatch ({digest})", file=sys.stderr)
    else:
        print(f"[ok  ] {label}")
    return digest


def safe_extract(archive: Path, out: Path) -> None:
    """Unpack into out/ (refuses absolute paths and '..')."""
    out.mkdir(parents=True, exist_ok=True)
    root = out.resolve()
    if archive.name.endswith((".tar.gz", ".tgz", ".tar")):
        with tarfile.open(archive) as t:
            members = t.getmembers()
            for m in members:
                if not (out / m.name).resolve().is_relative_to(root) or m.issym() or m.islnk():
                    raise RuntimeError(f"unsafe member {m.name} in {archive.name}")
            t.extractall(out, members=members, filter="data")
    elif archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z:
            for n in z.namelist():
                if not (out / n).resolve().is_relative_to(root):
                    raise RuntimeError(f"unsafe member {n} in {archive.name}")
            z.extractall(out)
    else:
        raise RuntimeError(f"unknown archive type: {archive.name}")


def do_http_like(src: reg.Source, base: Path, args, failures: list, manifest: list) -> None:
    for rf in src.files:
        dest = base / rf.path
        label = f"{src.key}/{rf.path}"
        if not args.verify_only and (args.force or not dest.exists()):
            try:
                fetch(rf.url, dest)
            except DownloadError as e:
                failures.append((label, e.host, str(e)))
                print(f"[FAIL] {label}: {e}", file=sys.stderr)
                continue
        if not dest.exists():
            failures.append((label, "missing", "not downloaded"))
            continue
        if rf.dynamic:
            digest = sha256sum(dest)
            print(f"[dyn ] {label}: rebuilt by the server per request; its members are verified instead")
        else:
            digest = check(dest, rf.sha256, failures, label)
        manifest.append({"source": src.key, "path": f"{src.key}/{rf.path}", "bytes": dest.stat().st_size,
                         "sha256": digest, "url": rf.url, "locked": src.locked})
    if src.locked:
        print(f"[lock] {src.key}: locked test data, not extracted")
        return
    for a in src.extract:
        archive = base / a
        stamp = base / f".extracted_{Path(a).name}"
        if archive.exists() and (args.force or not stamp.exists() or stamp.read_text() != sha256sum(archive)):
            if not any(f[0].startswith(f"{src.key}/{a}") for f in failures):
                out = base / "extracted"
                if out.exists():
                    shutil.rmtree(out)
                safe_extract(archive, out)
                stamp.write_text(sha256sum(archive))
                print(f"[unpk] {src.key}/{a} -> extracted/")
    for member, expected in src.members:
        path = base / "extracted" / member
        if not path.exists():
            failures.append((f"{src.key}/extracted/{member}", "missing", "member not found after unpacking"))
            continue
        digest = check(path, expected, failures, f"{src.key}/extracted/{member}")
        manifest.append({"source": src.key, "path": f"{src.key}/extracted/{member}", "bytes": path.stat().st_size,
                         "sha256": digest, "url": "member of " + src.files[0].url, "locked": False})


def do_git(src: reg.Source, base: Path, args, failures: list, manifest: list) -> None:
    label = f"{src.key}@{src.commit[:12]}"
    if not args.verify_only and (args.force or not (base / ".git").exists()):
        if base.exists():
            shutil.rmtree(base)
        base.mkdir(parents=True)
        cmds = [["git", "init", "-q"], ["git", "remote", "add", "origin", src.repo],
                ["git", "fetch", "-q", "--depth", "1", "origin", src.commit],
                ["git", "-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"]]
        for c in cmds:
            r = subprocess.run(c, cwd=base, capture_output=True, text=True)
            if r.returncode != 0:
                host = urlparse(src.repo).hostname or "?"
                failures.append((label, host, r.stderr.strip()))
                print(f"[FAIL] {label}: host {host}: {r.stderr.strip()}", file=sys.stderr)
                return
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=base, capture_output=True, text=True)
    head = r.stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=base, capture_output=True, text=True).stdout.strip()
    if head != src.commit or dirty:
        failures.append((label, "commit", f"checked-out {head}, dirty={bool(dirty)}"))
        print(f"[FAIL] {label}: HEAD {head} dirty={bool(dirty)}", file=sys.stderr)
    else:
        print(f"[ok  ] {label} (clean checkout of the pinned commit)")
    manifest.append({"source": src.key, "path": src.key, "git_commit": head, "url": src.repo, "locked": False})


def do_figshare(src: reg.Source, base: Path, args, failures: list, manifest: list) -> None:
    mpath = MANIFEST_DIR / f"figshare_{src.figshare_id}_v{src.figshare_version}.json"
    recorded = json.loads(mpath.read_text()) if mpath.exists() else {}
    api = f"https://api.figshare.com/v2/articles/{src.figshare_id}/versions/{src.figshare_version}"
    files = None
    if not args.verify_only:
        try:
            r = requests.get(api, timeout=60, headers=UA)
            r.raise_for_status()
            files = r.json()["files"]
        except requests.RequestException as e:
            failures.append((src.key, "api.figshare.com", str(e)))
            print(f"[FAIL] {src.key}: host api.figshare.com: {e}", file=sys.stderr)
            return
    names = [f["name"] for f in files] if files else sorted(recorded)
    if recorded and files and sorted(names) != sorted(recorded):
        failures.append((src.key, "figshare", "file list differs from the recorded manifest"))
    new_record = {}
    for i, name in enumerate(names):
        dest = base / name
        label = f"{src.key}/{name}"
        if files and (args.force or not dest.exists()):
            try:
                fetch(files[i]["download_url"], dest)
            except DownloadError as e:
                failures.append((label, e.host, str(e)))
                print(f"[FAIL] {label}: {e}", file=sys.stderr)
                continue
            if md5sum(dest) != files[i]["computed_md5"]:
                failures.append((label, "md5", "differs from figshare API"))
                print(f"[FAIL] {label}: MD5 differs from the figshare API", file=sys.stderr)
        if not dest.exists():
            failures.append((label, "missing", "not downloaded"))
            continue
        digest = sha256sum(dest)
        if name in recorded and recorded[name] != digest:
            failures.append((label, "checksum", f"expected {recorded[name]}, got {digest}"))
            print(f"[FAIL] {label}: checksum mismatch", file=sys.stderr)
        new_record[name] = digest
        manifest.append({"source": src.key, "path": f"{src.key}/{name}", "bytes": dest.stat().st_size,
                         "sha256": digest, "url": api, "locked": False})
    if recorded:
        print(f"[ok  ] {src.key}: {len(new_record)} files checked against {mpath.name}")
    elif new_record and not args.verify_only:
        MANIFEST_DIR.mkdir(exist_ok=True)
        mpath.write_text(json.dumps(dict(sorted(new_record.items())), indent=1) + "\n")
        print(f"[new ] {src.key}: {len(new_record)} files (MD5 checked against the API); wrote {mpath.name}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*", default=None, help="source keys")
    ap.add_argument("--force", action="store_true", help="re-download existing files")
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--seed", type=int, default=0, help="unused; accepted for run_job.py uniformity")
    args = ap.parse_args()

    unknown = set(args.only or []) - set(reg.BY_KEY)
    if unknown:
        raise SystemExit(f"unknown source keys: {sorted(unknown)}")
    failures: list[tuple[str, str, str]] = []
    manifest: list[dict] = []
    for src in reg.SOURCES:
        if args.only and src.key not in args.only:
            continue
        base = DATA_DIR / "celegans" / src.key
        {"http": do_http_like, "github_files": do_http_like, "git": do_git, "figshare": do_figshare}[src.kind](
            src, base, args, failures, manifest)

    out = DATA_DIR / "celegans" / "download_manifest.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    old = {m["path"]: m for m in json.loads(out.read_text())} if out.exists() else {}
    old.update({m["path"]: m for m in manifest})
    out.write_text(json.dumps(sorted(old.values(), key=lambda m: m["path"]), indent=1) + "\n")

    if failures:
        print("\nFAILURES (nothing substituted):", file=sys.stderr)
        for what, host, msg in failures:
            print(f"  {what}: [{host}] {msg}", file=sys.stderr)
        return 1
    print(f"\nall {len(manifest)} entries verified; manifest: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
