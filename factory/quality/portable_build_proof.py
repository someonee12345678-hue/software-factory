"""Offline candidate assessment. Does not execute candidate code, authorize a release,
write approvals, or publish. Caller must independently authenticate the policy,
runner receipts and repository; local JSON is not proof of runner identity.
"""
import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import time

OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,95}\Z")
REFS = {"refs/heads/main", "refs/heads/release"}
MAX_JSON = 65536
MAX_ARTIFACT = 64 * 1024 * 1024
MAX_AGE = 3600
REQUIRED = {"unit", "integration", "negative", "security"}
POLICY_KEYS = {"version", "project", "ref", "base", "candidate", "tree", "recipe_sha256", "checks", "runners"}
RECEIPT_KEYS = {"version", "policy_sha256", "runner", "adapter", "run", "started", "finished", "exit_code", "checks", "artifact_sha256", "artifact_bytes"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def match(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def strict_pairs(pairs):
    obj = {}
    for k, v in pairs:
        require(k not in obj, "duplicate JSON key")
        obj[k] = v
    return obj


def bounded_file(path, limit, collect=False):
    # Refuse special files and symlinks. Parent paths and writer ownership
    # remain a trusted-host deployment responsibility.
    require(hasattr(os, "O_NOFOLLOW"), "non-symlink file open unavailable")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        before = os.fstat(f.fileno())
        require(stat.S_ISREG(before.st_mode), "not a regular file")
        require(0 < before.st_size <= limit, "empty or oversized file")
        digest, total, chunks = hashlib.sha256(), 0, []
        while True:
            chunk = f.read(min(65536, limit + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            require(total <= limit, "oversized file")
            digest.update(chunk)
            if collect:
                chunks.append(chunk)
        after = os.fstat(f.fileno())
        require((before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
                (after.st_size, after.st_mtime_ns, after.st_ctime_ns) and total == before.st_size,
                "file changed while reading")
        return digest.hexdigest(), total, (before.st_dev, before.st_ino), b"".join(chunks)


def load_json(path):
    _, _, _, data = bounded_file(path, MAX_JSON, True)
    return json.loads(data.decode("utf-8"), object_pairs_hook=strict_pairs,
                      parse_constant=lambda _: require(False, "nonfinite JSON"))


def policy_digest(policy):
    return hashlib.sha256(json.dumps(policy, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=True, allow_nan=False).encode("ascii")).hexdigest()


def verify_policy(p):
    require(isinstance(p, dict) and set(p) == POLICY_KEYS, "invalid policy fields")
    require(type(p["version"]) is int and p["version"] == 1, "unknown policy version")
    require(match(NAME, p["project"]) and p["ref"] in REFS, "invalid project or release ref")
    require(all(match(OID, p[k]) for k in ("base", "candidate", "tree")), "invalid Git identity")
    require(len({len(p[k]) for k in ("base", "candidate", "tree")}) == 1 and
            p["base"] != p["candidate"], "invalid candidate transition")
    require(match(SHA, p["recipe_sha256"]), "missing frozen recipe digest")
    checks = p["checks"]
    require(isinstance(checks, list) and all(match(NAME, c) for c in checks) and
            len(checks) == len(set(checks)) and REQUIRED <= set(checks), "invalid required check set")
    runners = p["runners"]
    require(isinstance(runners, dict) and len(runners) == 2 and
            all(match(NAME, k) and match(NAME, v) for k, v in runners.items()),
            "exactly two authorized runner identities required")
    # Distinct adapters are required for this first diverse-runner policy.
    require(len(set(runners.values())) == 2, "runner adapters must differ")


def git(repo, *args):
    # The repository and installed executable must be chosen by trusted authority.
    # Never run hooks or build commands here. Disable replacement object overlays.
    env = {"PATH": os.defpath, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_NO_REPLACE_OBJECTS": "1",
           "GIT_OPTIONAL_LOCKS": "0"}
    return subprocess.run(["git", "-C", os.fspath(repo), *args], env=env, check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          text=True, timeout=15).stdout.strip()


def verify_git(repo, p):
    require(git(repo, "rev-parse", "--verify", p["ref"]) == p["base"], "stale release base")
    require(git(repo, "cat-file", "-t", p["candidate"]) == "commit", "candidate not a commit")
    require(git(repo, "rev-parse", p["candidate"] + "^{tree}") == p["tree"], "wrong integration tree")
    # First parent binds the speculative integration result to the current base;
    # multi-commit branches must be prepared as a merge or squash candidate.
    require(git(repo, "rev-parse", p["candidate"] + "^1") == p["base"],
            "candidate not prepared against exact current base")


def verify_receipt(r, p, now):
    require(isinstance(r, dict) and set(r) == RECEIPT_KEYS, "invalid receipt fields")
    require(type(r["version"]) is int and r["version"] == 1, "unknown receipt version")
    require(r["policy_sha256"] == policy_digest(p), "receipt policy mismatch")
    require(match(NAME, r["runner"]) and p["runners"].get(r["runner"]) == r["adapter"],
            "runner not in trusted policy")
    require(match(NAME, r["run"]), "invalid run identity")
    require(type(r["started"]) is int and type(r["finished"]) is int and
            now - MAX_AGE <= r["started"] <= r["finished"] <= now, "stale or future receipt")
    require(type(r["exit_code"]) is int and r["exit_code"] == 0, "runner failed")
    require(isinstance(r["checks"], dict) and set(r["checks"]) == set(p["checks"]) and
            all(v == "PASS" for v in r["checks"].values()), "checks missing, skipped or failed")
    require(match(SHA, r["artifact_sha256"]) and type(r["artifact_bytes"]) is int and
            0 < r["artifact_bytes"] <= MAX_ARTIFACT, "invalid artifact receipt")


def assess(repo, policy, receipt_a, receipt_b, artifact_a, artifact_b, now=None):
    now = int(time.time()) if now is None else now
    try:
        verify_policy(policy)
        verify_git(repo, policy)
        for r in (receipt_a, receipt_b):
            verify_receipt(r, policy, now)
        require(receipt_a["runner"] != receipt_b["runner"] and receipt_a["run"] != receipt_b["run"],
                "duplicate runner or run")
        a = bounded_file(artifact_a, MAX_ARTIFACT)
        b = bounded_file(artifact_b, MAX_ARTIFACT)
        require(a[2] != b[2], "same artifact inode")
        for r, measured in zip((receipt_a, receipt_b), (a, b)):
            require((r["artifact_sha256"], r["artifact_bytes"]) == measured[:2],
                    "artifact receipt does not match actual bytes")
        require(a[:2] == b[:2], "nonreproducible artifact bytes")
        verify_git(repo, policy)  # Reject moved baseline after the potentially long hashes.
        return {"status": "EVIDENCE MATCH", "release_authorized": False,
                "identity_authentication": "NOT CHECKED", "policy_sha256": policy_digest(policy),
                "candidate": policy["candidate"], "tree": policy["tree"],
                "artifact_sha256": a[0], "artifact_bytes": a[1]}
    except (ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError, RecursionError):
        # No raw provider payload or sensitive path in the error response.
        return {"status": "BLOCK", "release_authorized": False,
                "reason": "candidate evidence invalid or unavailable"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "policy", "receipt-a", "receipt-b", "artifact-a", "artifact-b"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    try:
        verdict = assess(args.repo, load_json(args.policy), load_json(args.receipt_a),
                         load_json(args.receipt_b), args.artifact_a, args.artifact_b)
    except (ValueError, TypeError, OSError, RecursionError):
        verdict = {"status": "BLOCK", "release_authorized": False, "reason": "input unreadable"}
    print(json.dumps(verdict, sort_keys=True))
    return 0 if verdict["status"] == "EVIDENCE MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
