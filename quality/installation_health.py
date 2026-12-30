"""Compare trusted, independently collected before/after installation receipts.
Does not collect evidence, authorize activation, modify programs, or rollback.
"""
import re
from .installation_manager import digest, identity, require, version

SHA = re.compile(r"[a-f0-9]{64}\Z")
MAX_PROGRAMS = 128
MAX_PACKAGES = 4096


def hash_value(value):
    require(isinstance(value, str) and SHA.fullmatch(value), "invalid evidence hash")


def snapshot(value):
    require(isinstance(value, dict) and set(value) == {"platform", "shared", "programs"}, "snapshot schema")
    identity(value["platform"])
    shared = value["shared"]
    programs = value["programs"]
    require(isinstance(shared, dict) and len(shared) <= MAX_PACKAGES, "shared inventory bounds")
    for name, number in shared.items():
        identity(name)
        version(number)
    require(isinstance(programs, dict) and 0 < len(programs) <= MAX_PROGRAMS, "program inventory bounds")
    for name, row in programs.items():
        identity(name)
        require(isinstance(row, dict) and set(row) == {"runtime_sha256", "packages_sha256", "probe_sha256", "health"}, "program evidence schema")
        for key in ("runtime_sha256", "packages_sha256", "probe_sha256"):
            hash_value(row[key])
        require(row["health"] in ("PASS", "FAIL", "NOT_CHECKED"), "invalid health")
    return value


def compare(before, after, protected, target, expected_target):
    """Strict no-change comparison for all pre-existing programs and shared packages.
    expected_target is a separately approved candidate identity, not self-reported.
    A matching receipt is only evidence of the specified checks, never release permission.
    """
    try:
        identity(target)
        require(isinstance(protected, list) and 0 < len(protected) <= MAX_PROGRAMS, "protected list bounds")
        for name in protected:
            identity(name)
        require(len(set(protected)) == len(protected), "duplicate protected program")
        baseline, current = snapshot(before), snapshot(after)
        require(isinstance(expected_target, dict) and set(expected_target) == {"runtime_sha256", "packages_sha256", "probe_sha256"}, "expected target schema")
        for value in expected_target.values():
            hash_value(value)
        require(target not in baseline["programs"], "target is not a new environment")
        require(set(protected) == set(baseline["programs"]), "incomplete protected program list")
        blockers = []
        if baseline["platform"] != current["platform"]:
            blockers.append("platform changed")
        if baseline["shared"] != current["shared"]:
            blockers.append("shared inventory changed")
        if set(current["programs"]) != set(protected) | {target}:
            blockers.append("program inventory changed unexpectedly")
        for name in sorted(protected):
            a, b = baseline["programs"][name], current["programs"].get(name)
            if a["health"] != "PASS" or not b or b["health"] != "PASS":
                blockers.append("protected health incomplete or failed: " + name)
            if b != a:
                blockers.append("protected program evidence changed: " + name)
        wanted = {**expected_target, "health": "PASS"}
        if current["programs"].get(target) != wanted:
            blockers.append("candidate differs from approved evidence or failed")
        return {"status": "BLOCK" if blockers else "CHECKS_MATCH",
                "execution_authorized": False, "release_authorized": False,
                "before_sha256": digest(before), "after_sha256": digest(after),
                "blockers": blockers,
                "next": "hold candidate and investigate; do not alter shared state" if blockers else "independent review and activation gate still required"}
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as exc:
        return {"status": "BLOCK", "execution_authorized": False,
                "release_authorized": False, "blockers": [str(exc)[:200]]}
