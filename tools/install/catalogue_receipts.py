"""Verify staged artifacts without extracting or executing candidate files."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

MAX_ARCHIVE = 300 * 1024 * 1024
MAX_MEMBER = 256 * 1024 * 1024
CONTROL = {
    "admission.json", "admission-sha256.txt", "runtime.lock", "audit.json",
    "packages.json", "probe.json", "pip-check.txt", "host-before.json",
    "host-after.json", "receipt.json",
}
WHEEL = re.compile(r"wheels/[A-Za-z0-9_.+-]+\.whl")
DIGEST = re.compile(r"[0-9a-f]{64}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def examine(path, artifact, row, run, attempt, commit):
    require(0 < path.stat().st_size <= MAX_ARCHIVE, "archive size exceeds limit")
    require(artifact.get("digest") == "sha256:" + file_digest(path), "outer hash mismatch")
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        names = [i.filename for i in infos]
        require(len(names) == len(set(names)) and len(names) <= 44, "duplicate or excessive ZIP entries")
        require(set(names) >= CONTROL | {"SHA256SUMS"}, "missing control files")
        require(all(n in CONTROL or n == "SHA256SUMS" or WHEEL.fullmatch(n) for n in names), "unexpected archive member")
        require(all(not i.is_dir() and i.file_size <= MAX_MEMBER for i in infos) and sum(i.file_size for i in infos) <= MAX_ARCHIVE, "expanded archive exceeds limit")

        def small(name):
            require(z.getinfo(name).file_size <= 1024*1024, "control file too large")
            return z.read(name)

        expected = {}
        for line in small("SHA256SUMS").decode("ascii").splitlines():
            h, name = line.split(maxsplit=1)
            require(DIGEST.fullmatch(h) and name not in expected, "invalid checksum line")
            expected[name] = h
        require(set(expected) == set(names) - {"SHA256SUMS"}, "checksum coverage mismatch")
        for name, h in expected.items():
            with z.open(name) as f:
                require(hashlib.file_digest(f, "sha256").hexdigest() == h, "inner hash mismatch")
        frozen = row["manifest"].encode()
        require(small("admission.json") == frozen, "manifest mismatch")
        require(small("admission-sha256.txt").decode().strip() == digest(frozen), "manifest hash mismatch")
        data = json.loads(frozen)
        lock = "".join(f'{x["name"]}=={x["version"]} --hash=sha256:{x["sha256"]}\n'
                       for x in sorted(data["locks"], key=lambda x: x["name"]))
        require(small("runtime.lock").decode() == lock, "runtime lock mismatch")
        wheels = {n: h for n, h in expected.items() if WHEEL.fullmatch(n)}
        require(len(wheels) == len(data["locks"]) and sorted(wheels.values()) == sorted(x["sha256"] for x in data["locks"]), "wheel pins mismatch")
        require(small("host-before.json") == small("host-after.json"), "host package changes")
        require(b"No broken requirements found" in small("pip-check.txt"), "dependency check missing")
        installed = json.loads(small("packages.json"))
        require(isinstance(installed,list), "invalid installed package list")
        versions = {x["name"].lower().replace("_","-"):x["version"] for x in installed}
        pinned = {x["name"]:x["version"] for x in data["locks"]}
        require(len(versions)==len(installed) and all(versions.get(n)==v for n,v in pinned.items())
                and set(versions)-set(pinned) <= {"pip","setuptools","wheel"}, "installed dependency mismatch")
        audit = json.loads(small("audit.json"))
        audited = [(x["name"].lower().replace("_", "-"), x["version"]) for x in audit["dependencies"]]
        require(sorted(audited) == sorted((x["name"], x["version"]) for x in data["locks"]) and all(not x["vulns"] for x in audit["dependencies"]), "audit incomplete or vulnerable")
        probe = json.loads(small("probe.json"))
        wanted = {"import_and_ownership"} | ({"sat", "unsat"} if data["probe"] == "z3-sat-unsat" else set())
        require(set(probe) == wanted and all(x == "PASS" for x in probe.values()), "probe failed")
        rec = json.loads(small("receipt.json"))
        require(all(rec.get(k) == v for k, v in {
            "status":"STAGED_SMOKE_PASS_NOT_LIVE", "admission":row["id"],
            "copy":row["copy"], "run":run, "attempt":attempt, "commit":commit
        }.items()), "receipt mismatch")
        return wheels


def verify(matrix, artifacts, folder, run, attempt, commit):
    rows = matrix["include"]
    expected = {f'auto-catalogue-{r["id"]}-{r["copy"]}-{attempt}': r for r in rows}
    require(rows and len(expected) == len(rows) and len(rows) <= 6, "invalid or empty matrix")
    selected = [x for x in artifacts["artifacts"] if x["name"] in expected and not x["expired"]]
    require(len(selected) == len(expected) and {x["name"] for x in selected} == set(expected), "missing or duplicate artifact")
    pairs = {}
    for x in selected:
        require(type(x["id"]) is int and x["id"] > 0, "invalid artifact ID")
        row = expected[x["name"]]
        wheels = examine(folder / f'{x["id"]}.zip', x, row, run, attempt, commit)
        pairs.setdefault(row["id"], {})[row["copy"]] = wheels
    require(all(set(p) == {"first", "repeat"} and p["first"] == p["repeat"] for p in pairs.values()), "repeat wheel mismatch")
    return {"status": "STAGED_SMOKE_PASS_NOT_LIVE", "pairs": pairs, "artifacts": len(selected)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("matrix", type=Path)
    p.add_argument("artifacts", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("run")
    p.add_argument("attempt")
    p.add_argument("commit")
    args = p.parse_args()
    print(json.dumps(verify(json.loads(args.matrix.read_text()), json.loads(args.artifacts.read_text()),
                            args.folder, args.run, args.attempt, args.commit)))


if __name__ == "__main__":
    main()
