"""Stage exact reviewed source bytes, with no downloads, code execution, or live changes.

Inputs: a trusted local checkout/snapshot, a manifest whose SHA-256 was obtained
independently, and an unused directory under a trusted private parent. The caller
must ensure those roots are not writable by adversaries. No claim of sandboxing,
release approval or actual host identity is made by this installer.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat

MAX_FILE = 512 * 1024
MAX_TOTAL = 16 * 1024 * 1024
MAX_FILES = 128
HASH = re.compile(r"[0-9a-f]{64}\Z")
REF = re.compile(r"[0-9a-f]{40}\Z")
DEST = re.compile(r"(?:__init__\.py|(?:quality|tests)/[a-zA-Z0-9_]+\.py)\Z")
FIELDS = {"source", "destination", "sha256"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, "duplicate JSON field")
        out[key] = value
    return out


def plain_root(value):
    p = Path(value)
    require(p.is_absolute() and p.resolve(strict=True) == p and p.is_dir(),
            "expected existing absolute non-symlink directory")
    return p


def read_file(root, relative, limit):
    # Walk by directory descriptors so an intermediate symlink cannot change
    # the source resolution. Never follow a symlink or open a special file.
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
    parts = relative.split("/")
    fd = os.open(root, flags)
    try:
        for part in parts[:-1]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        f = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                    dir_fd=fd)
        with os.fdopen(f, "rb") as handle:
            before = os.fstat(handle.fileno())
            require(stat.S_ISREG(before.st_mode) and before.st_size <= limit,
                    "not a bounded regular file")
            data = handle.read(limit + 1)
            after = os.fstat(handle.fileno())
            require(len(data) <= limit and len(data) == before.st_size
                    and (before.st_size, before.st_mtime_ns, before.st_ctime_ns)
                    == (after.st_size, after.st_mtime_ns, after.st_ctime_ns),
                    "file changed or exceeded bounds")
            return data
    finally:
        os.close(fd)


def parse(raw, expected):
    require(isinstance(raw, bytes) and len(raw) <= MAX_FILE
            and isinstance(expected, str) and HASH.fullmatch(expected)
            and digest(raw) == expected, "manifest pin mismatch")
    m = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    require(isinstance(m, dict) and set(m) == {"version", "source_commit", "files"}
            and type(m["version"]) is int and m["version"] == 1
            and isinstance(m["source_commit"], str) and REF.fullmatch(m["source_commit"]),
            "manifest schema")
    rows = m["files"]
    require(isinstance(rows, list) and 0 < len(rows) <= MAX_FILES, "file count")
    src, dst = set(), set()
    for row in rows:
        require(isinstance(row, dict) and set(row) == FIELDS, "row shape")
        s, d, h = (row[k] for k in ("source", "destination", "sha256"))
        require(isinstance(d, str) and DEST.fullmatch(d)
                and isinstance(s, str) and s in (d, "factory/" + d)
                and isinstance(h, str) and HASH.fullmatch(h), "invalid path/hash")
        require(s not in src and d not in dst, "duplicate source/destination")
        src.add(s)
        dst.add(d)
    require("__init__.py" in dst and "tests/__init__.py" in dst, "package initializers missing")
    return m


def stage(source, destination, manifest_bytes, expected):
    m = parse(manifest_bytes, expected)
    source = plain_root(source)
    target = Path(destination)
    parent = plain_root(target.parent)
    require(target.is_absolute() and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", target.name)
            and parent not in (source,) and source not in parent.parents,
            "target must be fresh and separate from source")
    # Validate all source data before touching the target. Bounded memory.
    verified, total = [], 0
    for row in m["files"]:
        data = read_file(source, row["source"], MAX_FILE)
        total += len(data)
        require(total <= MAX_TOTAL and digest(data) == row["sha256"], "source bytes mismatch")
        verified.append((row, data))
    os.mkdir(target, mode=0o700)  # fails if even a symlink already exists
    # A failed write leaves an incomplete directory without a completion receipt.
    # Never replace or remove arbitrary paths; use a fresh candidate name on retry.
    package = target / "factory"
    package.mkdir(mode=0o700)
    for name in ("quality", "tests"):
        (package / name).mkdir(mode=0o700)
    for row, data in verified:
        file = package / row["destination"]
        fd = os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        require(digest(read_file(package, row["destination"], MAX_FILE))
                == row["sha256"], "destination readback mismatch")
    receipt = {"status": "STAGED_NOT_ACTIVATED", "manifest_sha256": expected,
               "source_commit": m["source_commit"], "files": len(verified),
               "bytes": total, "tests": "NOT CHECKED", "release_authorized": False}
    with (target / "stage-receipt.json").open("x", encoding="utf-8") as out:
        json.dump(receipt, out, indent=2)
        out.flush()
        os.fsync(out.fileno())
    return receipt


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("manifest_sha256")
    args = p.parse_args()
    try:
        base = plain_root(args.manifest.parent)
        raw = read_file(base, args.manifest.name, MAX_FILE)
        result = stage(args.source, args.destination, raw, args.manifest_sha256)
    except (ValueError, OSError, TypeError, RecursionError):
        print(json.dumps({"status":"BLOCK", "release_authorized":False,
                          "reason":"manifest, source, target or write check failed"}))
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
