"""Download all raw data into DATA_DIR (default ./data, override with WORM_DATA_DIR).

Usage:
    python scripts/download_data.py                  # all species, all sources
    python scripts/download_data.py --species celegans --only cook2019 cengen

Rules (see CLAUDE.md): never substitute synthetic data. If a download fails or
a host is blocked, the script reports the host and exits with a non-zero code.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import DATA_DIR  # noqa: E402

SPECIES = ["celegans"]


def sha256sum(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0)) or None
        with tmp.open("wb") as f, tqdm(total=total, unit="B", unit_scale=True, desc=dest.name) as bar:
            for chunk in r.iter_content(chunk_size=1 << 16):
                f.write(chunk)
                bar.update(len(chunk))
    tmp.replace(dest)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--species", nargs="*", default=SPECIES, choices=SPECIES)
    ap.add_argument("--only", nargs="*", default=None, help="source keys to download")
    ap.add_argument("--force", action="store_true", help="re-download existing files")
    args = ap.parse_args()

    failures: list[tuple[str, str, str]] = []
    for species in args.species:
        sources = importlib.import_module(f"src.data.{species}.sources").SOURCES
        for src in sources:
            if args.only and src.key not in args.only:
                continue
            if src.url is None or src.filename is None:
                print(f"[skip] {species}/{src.key}: source not yet verified (no URL in registry)")
                continue
            dest = DATA_DIR / species / src.key / src.filename
            if dest.exists() and not args.force:
                print(f"[have] {dest}")
            else:
                try:
                    download(src.url, dest)
                except requests.RequestException as e:
                    host = urlparse(src.url).hostname
                    failures.append((f"{species}/{src.key}", host or "?", str(e)))
                    print(f"[FAIL] {species}/{src.key}: host {host}: {e}", file=sys.stderr)
                    continue
            digest = sha256sum(dest)
            if src.sha256 and digest != src.sha256:
                failures.append((f"{species}/{src.key}", "checksum", f"expected {src.sha256}, got {digest}"))
                print(f"[FAIL] {dest}: checksum mismatch ({digest})", file=sys.stderr)
            else:
                print(f"[ok]   {dest} sha256={digest}")

    if failures:
        print("\nDownloads failed. Do NOT substitute synthetic data. Blocked/failed:", file=sys.stderr)
        for key, host, msg in failures:
            print(f"  - {key}: {host}: {msg}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
