"""Install job for one pinned candidate: stage, test, fuzz, check licences, pack, verify.

Standard library only. It never starts, replaces or publishes the live Factory.
Each command prints one JSON object and exits 0 for PASS or 1 for FAIL.
"""
import argparse
import hashlib
import importlib.metadata as metadata
import json
import pathlib
import platform
import random
import re
import subprocess
import sys
import unittest
import zipfile

MANIFEST = "docs/offline-stage-manifest-v4.json"
MANIFEST_SHA256 = "012c8c21995cb39b9d6843a3944257a584aa651640873fec9da5fc91806485db"
STAGER = "quality/offline_stage.py"
EXPECTED_TESTS = 148
ALLOWED = re.compile(r"\b(MIT|MIT-0|MIT-CMU|HPND|BSD|BSD-[23]-Clause|Apache|Apache-2\.0|MPL-2\.0|Mozilla|ISC|PSF|PSF-2\.0|Python Software Foundation)\b", re.I)
REFUSED = re.compile(r"\b(A?GPL|LGPL|SSPL|BUSL|Business Source|Commons Clause|Proprietary)\b", re.I)


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def need(ok, why):
    if not ok:
        raise ValueError(why)


def manifest(checkout):
    path = checkout / MANIFEST
    need(sha(path) == MANIFEST_SHA256, "the manifest is not the pinned one")
    return json.loads(path.read_text(encoding="utf-8"))


def stage(args):
    checkout, target = args.checkout.resolve(), args.target.resolve()
    rows = {r["source"]: r["sha256"] for r in manifest(checkout)["files"]}
    need(sha(checkout / STAGER) == rows[STAGER], "the installer is not the pinned one")
    done = subprocess.run([sys.executable, "-I", str(checkout / STAGER), str(checkout), str(target),
                           str(checkout / MANIFEST), MANIFEST_SHA256], capture_output=True, text=True, timeout=60)
    need(done.returncode == 0, "the pinned installer refused: " + done.stdout[-300:])
    return {"files": json.loads(done.stdout)["files"]}


def test(args):
    root = args.target.resolve()
    sys.path.insert(0, str(root))
    import factory
    need(pathlib.Path(factory.__file__).resolve() == root / "factory/__init__.py", "tested the wrong copy")
    names = ["factory.tests." + p.stem for p in sorted((root / "factory/tests").glob("test_*.py"))]
    result = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromNames(names))
    out = {"tests": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
           "skipped": [str(t) for t, _ in result.skipped]}
    need(result.wasSuccessful() and not result.skipped and result.testsRun == EXPECTED_TESTS, json.dumps(out))
    return out


def fuzz(args):
    """Damaged manifests must be refused with ValueError and never crash the installer another way."""
    sys.path.insert(0, str(args.target.resolve()))
    from factory.quality import offline_stage
    clean = args.manifest.read_bytes()
    need(sha(args.manifest) == MANIFEST_SHA256, "the manifest is not the pinned one")
    rng, refused, accepted = random.Random(args.seed), 0, 0
    for _ in range(args.rounds):
        raw = bytearray(clean)
        for _ in range(rng.randint(1, 6)):
            at, kind = rng.randrange(len(raw)), rng.randrange(4)
            if kind == 0:
                raw[at] = rng.randrange(256)
            elif kind == 1:
                del raw[at:at + rng.randint(1, 80)]
            elif kind == 2:
                raw[at:at] = rng.choice((b"../", b"\x00", b'"', b"{", b"[" * 40, b"/etc/", b"\\u0000"))
            else:
                raw[at:at] = raw[at:at + rng.randint(1, 200)]
        raw = bytes(raw)
        try:
            # The digest matches on purpose, so the parser behind it is what gets tested.
            good = offline_stage.parse(raw, hashlib.sha256(raw).hexdigest())
        except ValueError:
            refused += 1
            continue
        accepted += 1
        need(all(".." not in r["destination"] and not r["destination"].startswith("/") for r in good["files"]),
             "a damaged manifest got an unsafe path through")
    need(refused > 0, "the fuzzer never reached a refusal")
    return {"rounds": args.rounds, "seed": args.seed, "refused": refused, "harmless_changes_accepted": accepted}


def licences(args):
    wanted = re.findall(r"^([a-z0-9][a-z0-9._-]*)==([^\s\\]+)", args.lock.read_text(encoding="utf-8"), re.M)
    need(wanted, "the lock file is empty")
    rows = []
    for name, version in wanted:
        info = metadata.metadata(name)
        need(info["Version"] == version, f"{name}: {info['Version']} is installed, {version} is pinned")
        said = [info.get("License-Expression") or ""]
        said += [c for c in info.get_all("Classifier") or [] if c.startswith("License ::")]
        said += [(info.get("License") or "")[:200]] if not any(said) else []
        text = "; ".join(s for s in said if s)
        need(ALLOWED.search(text) and not REFUSED.search(text), f"{name}: licence not cleared: {text or 'none given'}")
        rows.append({"name": name, "version": version, "licence": text})
    return {"packages": rows}


def pack(args):
    target = args.target.resolve()
    files = sorted(p for p in target.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    with zipfile.ZipFile(args.out, "x", zipfile.ZIP_DEFLATED) as bundle:
        for path in files:
            entry = zipfile.ZipInfo(path.relative_to(target).as_posix(), (1980, 1, 1, 0, 0, 0))
            entry.external_attr, entry.compress_type = 0o100644 << 16, zipfile.ZIP_DEFLATED
            bundle.writestr(entry, path.read_bytes())
    return {"bundle_sha256": sha(args.out), "files": len(files), "python": platform.python_version(),
            "system": platform.platform()}


def unpack(args):
    """Independent check: open a kept bundle in a fresh place and compare every file with the pinned manifest."""
    need(sha(args.bundle) == args.sha256, "the bundle is not the one in the receipt")
    rows = {"factory/" + r["destination"]: r["sha256"] for r in manifest(args.checkout.resolve())["files"]}
    with zipfile.ZipFile(args.bundle) as bundle:
        names = bundle.namelist()
        need(len(names) == len(set(names)) and set(names) == set(rows) | {"stage-receipt.json"}, "wrong list of files")
        for name, digest in rows.items():
            need(hashlib.sha256(bundle.read(name)).hexdigest() == digest, name + " was changed")
        args.target.mkdir()
        bundle.extractall(args.target)
    return {"files": len(rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    path = pathlib.Path
    for name, run, options in (
            ("stage", stage, {"checkout": path, "target": path}), ("test", test, {"target": path}),
            ("fuzz", fuzz, {"target": path, "manifest": path, "seed": int, "rounds": int}),
            ("licences", licences, {"lock": path}), ("pack", pack, {"target": path, "out": path}),
            ("unpack", unpack, {"bundle": path, "sha256": str, "checkout": path, "target": path})):
        sub = commands.add_parser(name)
        sub.set_defaults(run=run)
        for option, kind in options.items():
            sub.add_argument("--" + option, type=kind, required=True)
    args = parser.parse_args()
    try:
        out, code = {"step": args.command, "status": "PASS", **args.run(args)}, 0
    except (ValueError, OSError, KeyError, zipfile.BadZipFile, metadata.PackageNotFoundError,
            subprocess.SubprocessError) as why:
        out, code = {"step": args.command, "status": "FAIL", "reason": str(why)[:500]}, 1
    print(json.dumps(out))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
