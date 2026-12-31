"""Fixed OPA candidate only. All receipt checks use bytes, not execution."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import zipfile

PINS = {
    "schema": 1, "package": "opa", "version": "1.23.3",
    "platform": "linux-amd64-static",
    "source": "https://github.com/open-policy-agent/opa/releases/download/v1.23.3/opa_linux_amd64_static",
    "sha256": "eb9f15fa31dcef64b0becae753dbd3e27ec6fe7641748614d4ea7903af50bd1c",
    "size": 64895610,
    "checksum_sha256": "13da499c0769a6c3e0231d0e09090cb6d36d2e87620afe428623778adcd6a6d2",
    "checksum_size": 89,
}
PROBE = dict.fromkeys(("version", "allow", "deny", "default-deny", "invalid-policy", "offline"), "PASS")
AUDIT = {"scanner": "govulncheck@v1.11.0", "mode": "binary", "status": "PASS"}
FILES = {"opa", "opa.sha256", "admission.json", "audit.log", "audit.json",
         "probe.json", "receipt.json", "SHA256SUMS"}
LIMIT = 80 * 1024 * 1024
CONTROL_LIMIT = 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    d = {}
    for k, v in pairs:
        require(k not in d, "duplicate JSON key")
        d[k] = v
    return d


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique)


def validate_manifest(raw):
    require(len(raw) <= 4096 and decode(raw) == PINS, "not the reviewed native pin")
    require(type(decode(raw)["schema"]) is int, "invalid schema")


def hash_file(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_checksum(raw):
    require(len(raw) == PINS["checksum_size"] and hashlib.sha256(raw).hexdigest() == PINS["checksum_sha256"], "checksum asset mismatch")
    require(raw.decode("ascii").split() == [PINS["sha256"], "opa_linux_amd64_static"], "upstream checksum is not for the pinned asset")


def check_files(folder):
    validate_manifest((folder/"admission.json").read_bytes())
    p = folder/"opa"
    require(p.stat().st_size == PINS["size"] and hash_file(p) == PINS["sha256"], "binary pin mismatch")
    check_checksum((folder/"opa.sha256").read_bytes())


def probe(binary):
    require(os.getuid() != 0 and {n for _, n in socket.if_nameindex()} == {"lo"}, "not offline/non-root")
    require("NoNewPrivs:\t1" in Path("/proc/self/status").read_text(), "privilege guard missing")
    binary = str(binary.resolve())
    def run(*args):
        return subprocess.run([binary, *args], capture_output=True, timeout=10, check=False)
    v = run("version")
    require(v.returncode == 0 and "Version: 1.23.3" in v.stdout.decode().splitlines(), "wrong version")
    with tempfile.TemporaryDirectory(dir=Path.home()) as tmp:
        policy = Path(tmp)/"policy.rego"
        inp = Path(tmp)/"input.json"
        policy.write_text('package factory\n default allow := false\n allow if { input.role == "builder"; input.approved == true }\n')
        for data, wanted in [({"role": "builder", "approved": True}, True),
                             ({"role": "builder", "approved": False}, False), ({}, False)]:
            inp.write_text(json.dumps(data))
            r = run("eval", "--format=json", "--strict-builtin-errors", "--data", str(policy), "--input", str(inp), "data.factory.allow")
            require(r.returncode == 0 and decode(r.stdout)["result"][0]["expressions"][0]["value"] is wanted, "policy probe mismatch")
        policy.write_text("package factory\n allow if {")
        require(run("check", str(policy)).returncode != 0, "invalid policy accepted")
    return PROBE


def receipt(copy, run, attempt, commit):
    return {"status": "STAGED_SMOKE_PASS_NOT_LIVE", "admission": "opa--1.23.3",
            "copy": copy, "run": run, "attempt": attempt, "commit": commit}


def examine(path, artifact, copy, run, attempt, commit):
    require(0 < path.stat().st_size <= LIMIT and artifact["digest"] == "sha256:"+hash_file(path), "outer ZIP hash/size mismatch")
    with zipfile.ZipFile(path) as z:
        entries = z.infolist()
        require(len(entries) == len(FILES) and {i.filename for i in entries} == FILES, "unexpected ZIP members")
        require(all(not i.is_dir() and i.file_size <= (PINS["size"] if i.filename == "opa" else CONTROL_LIMIT) for i in entries), "ZIP expansion exceeds cap")
        def read(n): return z.read(n)
        hashes = {}
        for line in read("SHA256SUMS").decode("ascii").splitlines():
            h, n = line.split(maxsplit=1)
            require(n not in hashes, "duplicate hash")
            hashes[n] = h
        require(set(hashes) == FILES - {"SHA256SUMS"}, "incomplete checksums")
        for n, h in hashes.items():
            with z.open(n) as f:
                require(hashlib.file_digest(f, "sha256").hexdigest() == h, "inner mismatch")
        require(z.getinfo("opa").file_size == PINS["size"] and hashes["opa"] == PINS["sha256"], "binary pin mismatch")
        check_checksum(read("opa.sha256"))
        validate_manifest(read("admission.json"))
        require(decode(read("audit.json")) == AUDIT and bool(read("audit.log").strip()), "audit missing/failed")
        require(decode(read("probe.json")) == PROBE, "probe missing/failed")
        require(decode(read("receipt.json")) == receipt(copy, run, attempt, commit), "receipt mismatch")


def verify(meta, folder, run, attempt, commit):
    names = {f"native-opa-{c}-{attempt}": c for c in ("first", "repeat")}
    rows = [a for a in meta["artifacts"] if a["name"] in names and not a["expired"]]
    require(len(rows) == 2 and {a["name"] for a in rows} == set(names), "missing/duplicate pair")
    require(len({a["id"] for a in rows}) == 2, "duplicate identity")
    for a in rows:
        require(type(a["id"]) is int and a["id"] > 0, "invalid artifact ID")
        examine(folder/f'{a["id"]}.zip', a, names[a["name"]], run, attempt, commit)
    return {"status": "STAGED_SMOKE_PASS_NOT_LIVE", "admission": "opa--1.23.3", "binary_sha256": PINS["sha256"], "artifacts": 2}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["check", "probe", "seal", "verify"])
    p.add_argument("path", type=Path)
    args = p.parse_args()
    if args.mode == "check":
        check_files(args.path)
    elif args.mode == "probe":
        print(json.dumps(probe(args.path)))
    elif args.mode == "seal":
        check_files(args.path)
        require(decode((args.path/"probe.json").read_bytes()) == PROBE, "probe failed")
        (args.path/"audit.json").write_text(json.dumps(AUDIT))
        (args.path/"receipt.json").write_text(json.dumps(receipt(os.environ["COPY"], os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"], os.environ["GITHUB_SHA"])))
        (args.path/"SHA256SUMS").write_text("".join(f"{hash_file(args.path/n)}  {n}\n" for n in sorted(FILES-{"SHA256SUMS"})))
    else:
        print(json.dumps(verify(decode((args.path/"artifacts.json").read_bytes()), args.path, os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"], os.environ["GITHUB_SHA"])))


if __name__ == "__main__":
    main()
