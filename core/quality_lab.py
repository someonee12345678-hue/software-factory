"""Owner-run diagnostic lab; never a publish or merge gate and never runs a job."""
import hashlib
import json
import random
import re
import shutil
from pathlib import Path
import subprocess
import tempfile

TOOLS = ("rustc", "cargo", "cargo-fuzz", "clang", "cmake", "ninja", "pkg-config",
         "docker", "podman", "bwrap", "rex", "git")
HEX = re.compile(r"[0-9a-f]{40}\Z")


def inventory():
    return {tool: "FOUND" if shutil.which(tool) else "NOT FOUND" for tool in TOOLS}


def pr_evidence(head, required, rows, total):
    """Evidence inspection only. Caller must fetch fresh check runs for this head."""
    if not isinstance(head, str) or not HEX.fullmatch(head):
        raise ValueError("invalid head")
    if not isinstance(required, list) or not required or len(required) > 50 or any(
        not isinstance(n, str) or not 1 <= len(n) <= 128 for n in required
    ) or len(set(required)) != len(required):
        raise ValueError("invalid required checks")
    if not isinstance(rows, list) or len(rows) > 100 or type(total) is not int:
        raise ValueError("invalid check receipt")
    complete = total == len(rows)
    results = {}
    for name in required:
        matches = [r for r in rows if isinstance(r, dict) and r.get("name") == name]
        status = "NOT CHECKED"
        if complete and len(matches) == 1:
            row = matches[0]
            if row.get("head_sha") == head and row.get("status") == "completed":
                if row.get("conclusion") == "success":
                    status = "PASS"
                elif row.get("conclusion") in ("failure", "cancelled", "timed_out", "action_required"):
                    status = "FAIL"
        results[name] = status
    return {"head": head, "checks": results, "merge_authorized": False,
            "scope": "supplied evidence only; no independent review or live GitHub verification"}


def fuzz(seed=271828, rounds=512, inspect=pr_evidence):
    """Reproducible adversarial and property checks of the actual evidence inspector."""
    if type(seed) is not int or not 0 <= seed < 2**32 or type(rounds) is not int or not 1 <= rounds <= 4096:
        raise ValueError("invalid bounded fuzz parameters")
    rng = random.Random(seed)
    head = "a" * 40
    cases = 0
    for index in range(rounds):
        name = "build-" + str(rng.randrange(1 << 30))
        good = {"name": name, "head_sha": head, "status": "completed", "conclusion": "success"}
        variants = [([good], 1, "PASS"), ([good, good], 2, "NOT CHECKED"),
                    ([{**good, "head_sha": "b"*40}], 1, "NOT CHECKED"),
                    ([{**good, "status": "in_progress"}], 1, "NOT CHECKED"),
                    ([good], 2, "NOT CHECKED"),
                    ([{**good, "conclusion": "failure"}], 1, "FAIL")]
        rng.shuffle(variants)
        for rows, total, expected in variants:
            cases += 1
            try:
                r = inspect(head, [name], rows, total)
                if r["checks"][name] != expected or r["merge_authorized"] is not False:
                    raise AssertionError("evidence verdict mismatch")
            except Exception as exc:
                data = json.dumps([head, [name], rows, total], sort_keys=True).encode()
                return {"status": "FAIL", "seed": seed, "iteration": index, "cases": cases,
                        "reason": type(exc).__name__, "reproducer": data.decode(),
                        "sha256": hashlib.sha256(data).hexdigest()}
    return {"status": "PASS", "seed": seed, "cases": cases,
            "scope": "check-receipt properties only"}


def native_smoke():
    """Compile a dependency-free fixed Rust sample. No repository/job code or network."""
    rustc = shutil.which("rustc")
    if not rustc:
        return {"status": "NOT CHECKED", "reason": "rustc missing"}
    source = """
pub fn prefix(x: &[u8], n: usize) -> &[u8] { &x[..x.len().min(n)] }
#[test] fn exhaustive_boundaries() {
  let x: Vec<u8> = (0..=255).collect();
  for k in 0..=x.len() { for n in 0..=257 {
    let p = prefix(&x[..k], n);
    assert_eq!(p.len(), k.min(n)); assert!(x[..k].starts_with(p));
  }}
}
"""
    try:
        with tempfile.TemporaryDirectory(prefix="factory-rust-smoke-") as d:
            path = Path(d)
            (path / "smoke.rs").write_text(source)
            # Offline, fixed compiler and arguments; no cargo dependency fetch. A
            # rustup proxy may need a preinstalled toolchain; offline failure stays red.
            import os
            env = {"PATH": os.environ.get("PATH", ""), "HOME": d, "TMPDIR": d,
                   "RUSTUP_HOME": os.environ.get("RUSTUP_HOME", str(Path.home()/".rustup")),
                   "RUSTUP_TOOLCHAIN": os.environ.get("RUSTUP_TOOLCHAIN", "stable"),
                   "RUSTUP_OFFLINE": "1", "CARGO_NET_OFFLINE": "true"}
            # rustup proxies can download missing toolchains; refuse the proxy unless
            # a real compiler is selected in PATH (normal system/Termux package).
            if "rustup" in str(Path(rustc).resolve()) or Path(rustc).parent == Path.home()/".cargo/bin":
                return {"status": "NOT CHECKED", "reason": "select a preinstalled real rustc, not rustup proxy"}
            build = subprocess.run([rustc, "--test", "--edition=2021", "smoke.rs", "-o", "smoke"],
                                   cwd=d, env=env, capture_output=True, timeout=45)
            if build.returncode:
                return {"status": "FAIL", "reason": "compiler failed"}
            trial = subprocess.run([str(path/"smoke")], cwd=d, env=env, capture_output=True, timeout=15)
            return {"status": "PASS" if trial.returncode == 0 else "FAIL",
                    "scope": "fixed dependency-free compiler smoke; not native coverage fuzzing"}
    except (OSError, subprocess.TimeoutExpired):
        return {"status": "NOT CHECKED", "reason": "compiler unavailable or timed out"}


def main():
    report = {"discovery": inventory(), "property_fuzz": fuzz(), "native_smoke": native_smoke()}
    print(json.dumps(report, indent=2))
    return 1 if any(report[k]["status"] == "FAIL" for k in ("property_fuzz", "native_smoke")) else (
        2 if report["native_smoke"]["status"] != "PASS" else 0)


if __name__ == "__main__":
    raise SystemExit(main())
