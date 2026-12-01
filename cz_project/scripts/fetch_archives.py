#!/usr/bin/env python3
"""Stream the Stooq zip archives from Google Drive to a local cache directory.

Nothing is extracted and nothing is written back to Drive. Each archive's
SHA-256 is recorded in <cache>/archives.json; that set of hashes is the
project's data hash. Requires the Drive files to be shared "anyone with the
link" (the session has no Drive OAuth token).

Usage: fetch_archives.py <cache_dir> [name ...]
"""
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ARCHIVES = {
    # name: (drive file id, size in bytes as reported by Drive on 2026-12-01)
    "data-3.zip": ("1w6yBPUFtw7oENG8g2VY0QB4O1rcJGV5_", 194120773),
    "data-4.zip": ("1KYIZSyioBkDvqHEAgK0_JLQLIkt3mMuP", 281858658),
    "data-5.zip": ("1VXmKQEBpNOeVvbytfPNNRhwSsg6pNghA", 548266840),
    "h_us_txt.zip": ("1sV03ukqkJSuUzA68VZkKFFrzcQBY-tGy", 654698041),
    # Present in /stooq_raw but not named in the brief (see open_issues.md OI-02).
    "data-6.zip": ("1FNqv9UTzKDFJ6sAk2iv0dfBL6-JVH4qI", 635005377),
    "data.zip": ("1rvsr5X6_0JWJEBghbgslFSc0coE4gWmH", 789169622),
}
URL = "https://drive.usercontent.google.com/download?id={id}&export=download&confirm=t"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    cache = Path(sys.argv[1])
    names = sys.argv[2:] or list(ARCHIVES)
    cache.mkdir(parents=True, exist_ok=True)
    manifest_path = cache / "archives.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    failed = []
    for name in names:
        fid, size = ARCHIVES[name]
        dest = cache / name
        if not (dest.exists() and dest.stat().st_size == size):
            rc = subprocess.run(
                ["curl", "-sS", "-L", "--fail", "--retry", "4", "--retry-delay", "4",
                 "-o", str(dest), URL.format(id=fid)]).returncode
            if rc != 0 or not dest.exists():
                failed.append((name, f"curl exit {rc}"))
                continue
        got = dest.stat().st_size
        if got != size or not zipfile.is_zipfile(dest):
            failed.append((name, f"size {got} != {size} or not a zip (private file returns a sign-in page)"))
            dest.unlink(missing_ok=True)
            continue
        manifest[name] = {"drive_id": fid, "bytes": got, "sha256": sha256(dest)}
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True))
        print(f"OK   {name} {got} {manifest[name]['sha256'][:16]}")
    for name, why in failed:
        print(f"FAIL {name}: {why}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
