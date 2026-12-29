"""Candidate-only self-hosted Git pre-receive hook; no GitHub or deployment changes.

Install the reviewed script outside candidate control. A distinct trusted principal
must own the authority file and its parent; the receiving service must not permit
builders to edit hooks, config, refs, or the authority. This code cannot establish
that operational separation. No signatures or CI receipts are authenticated here.
"""
import json
import os
import re
import stat
import subprocess
import sys
import time

PROTECTED = frozenset(("refs/heads/main", "refs/heads/release"))
MAX = 65536
OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def authority(path):
    if not os.path.isabs(path) or not hasattr(os, "O_NOFOLLOW"):
        raise ValueError("absolute non-symlink authority required")
    if os.path.realpath(path) != path:
        raise ValueError("symlink authority path")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o022:
            raise ValueError("unsafe authority file")
        data = file.read(MAX + 1)
    if len(data) > MAX:
        raise ValueError("authority too large")
    record = json.loads(data, object_pairs_hook=unique)
    if not isinstance(record, dict) or set(record) != {"version", "approvals"} or type(record["version"]) is not int or record["version"] != 1:
        raise ValueError("unknown authority schema")
    if not isinstance(record["approvals"], list):
        raise ValueError("invalid approvals")
    seen = set()
    for item in record["approvals"]:
        if not isinstance(item, dict) or set(item) != {"ref", "old", "new", "expires", "review", "checks"}:
            raise ValueError("invalid approval schema")
        if item["ref"] not in PROTECTED or not all(isinstance(item[k], str) and OID.fullmatch(item[k]) for k in ("old", "new")):
            raise ValueError("invalid approved target")
        if type(item["expires"]) is not int or not isinstance(item["review"], str) or not item["review"].strip() or item["checks"] != "PASS":
            raise ValueError("invalid approval")
        key = (item["ref"], item["old"], item["new"])
        if key in seen:
            raise ValueError("duplicate approval")
        seen.add(key)
    return record["approvals"]


def evaluate(raw, path, now=None):
    if len(raw) > MAX or not raw.strip():
        raise ValueError("invalid receive transaction")
    now = int(time.time()) if now is None else now
    updates = []
    seen = set()
    for line in raw.splitlines():
        old, new, ref = line.decode("ascii").split(" ")
        if not OID.fullmatch(old) or not OID.fullmatch(new) or len(old) != len(new) or ref in seen:
            raise ValueError("malformed receive transaction")
        seen.add(ref)
        # Protect aliases and tag-based deployment by requiring deployments to
        # consume only main/release, never arbitrary ref names.
        if ref in PROTECTED:
            updates.append((old, new, ref))
    if not updates:
        return
    tickets = authority(path)
    for old, new, ref in updates:
        if old == "0" * len(old) or new == "0" * len(new):
            raise ValueError("protected ref creation/deletion denied; bootstrap separately")
        if not any((t["ref"], t["old"], t["new"]) == (ref, old, new) and now < t["expires"] <= now + 86400 for t in tickets):
            raise ValueError("no current exact-transition approval")
        proc = subprocess.run(["git", "merge-base", "--is-ancestor", old, new], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        if proc.returncode:
            raise ValueError("non-fast-forward or ancestry check failure")


def main():
    try:
        if len(sys.argv) != 2:
            raise ValueError("missing trusted authority path")
        evaluate(sys.stdin.buffer.read(MAX + 1), sys.argv[1])
        return 0
    except (ValueError, OSError, TypeError, subprocess.SubprocessError):
        print("RELEASE BLOCKED: independent exact-transition gate rejected update", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
