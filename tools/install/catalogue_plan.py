"""Append-only, wheel-only catalogue admission. No live deployment."""
import argparse
import hashlib
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import subprocess
import sys

PREFIX = "catalogue/admissions/"
MAX_BATCH = 3
MAX_LOCKS = 64
MAX_COMMENT_LOCKS = 32
MAX_BYTES = 32768
NAME = r"[a-z0-9]+(?:-[a-z0-9]+)*"
VERSION = r"[0-9]+(?:\.[0-9]+){1,5}"
LOCK_VERSION = rf"{VERSION}(?:\.post[0-9]+)?"
BASE_IDENT = rf"{NAME}--{VERSION}"
IDENT = rf"{BASE_IDENT}(?:--r(?:[2-9]|[1-9][0-9]{1,2}))?"
SHA = r"[0-9a-f]{64}"
COMMIT = r"[0-9a-f]{40}"
MODULE = r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*){0,3}"
MARKER = "FACTORY_ADMISSION_V1\n"
OLD = {"pipdeptree--2.34.0", "reporters-db--3.2.70", "fountain-py--0.3.0",
       "uv--0.13.15", "tenacity--9.2.1", "sqlite-vec--0.1.9"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def match(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def base_ident(ident):
    return ident.rsplit("--r", 1)[0] if re.search(r"--r[0-9]+$", ident) else ident


def prior_ident(ident):
    base = base_ident(ident)
    if base == ident:
        return None
    revision = int(ident.rsplit("--r", 1)[1])
    return base if revision == 2 else f"{base}--r{revision - 1}"


def unique(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, "duplicate JSON key")
        result[k] = v
    return result


def parse(raw, ident):
    require(match(IDENT, ident), "invalid admission ID")
    require(len(raw) <= MAX_BYTES, "manifest exceeds byte limit")
    data = json.loads(raw, object_pairs_hook=unique)
    require(isinstance(data, dict) and set(data) == {
        "schema", "package", "version", "source", "locks", "module", "probe"
    }, "unexpected manifest fields")
    require(type(data["schema"]) is int and data["schema"] == 1, "unknown schema")
    name, version = data["package"], data["version"]
    require(match(NAME, name) and match(VERSION, version), "invalid package or version")
    require(base_ident(ident) == f"{name}--{version}", "identity mismatch")
    require(data["source"] == f"https://pypi.org/project/{name}/{version}/", "source must be exact PyPI release")
    require(match(MODULE, data["module"]), "invalid import name")
    require(data["probe"] in ("import-only", "z3-sat-unsat"), "unknown probe")
    if data["probe"] == "z3-sat-unsat":
        require(name == "z3-solver" and data["module"] == "z3", "probe mismatch")
    locks = data["locks"]
    require(isinstance(locks, list) and 0 < len(locks) <= MAX_LOCKS, "invalid lock count")
    seen = {}
    for entry in locks:
        require(isinstance(entry, dict) and set(entry) == {"name", "version", "sha256"}, "invalid lock fields")
        n, v, h = entry["name"], entry["version"], entry["sha256"]
        require(match(NAME, n) and match(LOCK_VERSION, v) and match(SHA, h), "invalid pinned wheel")
        require(n not in seen, "duplicate/conflicting dependency")
        seen[n] = v
    require(seen.get(name) == version, "primary package missing or mismatched")
    return data


def git(*args):
    return subprocess.check_output(["git", *args], stderr=subprocess.PIPE)


def read_commit(commit, ident):
    require(match(COMMIT, commit) and match(IDENT, ident), "invalid commit or ID")
    path = PREFIX + ident + ".json"
    listing = git("ls-tree", commit, "--", path).decode().strip()
    require(listing.startswith("100644 blob ") and listing.endswith("\t" + path), "regular tracked file required")
    size = int(git("cat-file", "-s", f"{commit}:{path}"))
    require(0 < size <= MAX_BYTES, "manifest exceeds byte limit")
    raw = git("show", f"{commit}:{path}")
    return parse(raw, ident), raw


def validate_revision(previous_commit, ident, data):
    previous = prior_ident(ident)
    if previous is None:
        return
    old, _ = read_commit(previous_commit, previous)
    require(all(old[k] == data[k] for k in ("schema", "package", "version", "source", "module", "probe")),
            "revision changes primary admission identity")
    old_locks = {x["name"]: (x["version"], x["sha256"]) for x in old["locks"]}
    new_locks = {x["name"]: (x["version"], x["sha256"]) for x in data["locks"]}
    require(old_locks[data["package"]] == new_locks[data["package"]], "revision changes primary wheel")
    require(old_locks != new_locks, "revision must change dependency pins")


def plan(before, head):
    require(match(COMMIT, before) and match(COMMIT, head) and before != head, "invalid push range")
    require(subprocess.run(["git", "merge-base", "--is-ancestor", before, head], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0, "not an append-only history")
    parts = git("diff", "--name-status", "--no-renames", "-z", before, head, "--", PREFIX).split(b"\0")
    require(parts[-1] == b"" and len(parts[:-1]) % 2 == 0, "invalid diff")
    ids = []
    for status, path in zip(parts[0:-1:2], parts[1:-1:2]):
        require(status == b"A", "existing catalogue admission changed or deleted")
        path = path.decode("ascii")
        require(path.startswith(PREFIX) and path.endswith(".json"), "invalid admission path")
        ident = path[len(PREFIX):-5]
        data, _ = read_commit(head, ident)
        require(base_ident(ident) not in OLD, "existing manual pin must use the original lane")
        validate_revision(before, ident, data)
        ids.append(ident)
    require(len(ids) <= MAX_BATCH, "batch cap exceeded; retain commits for manual exact replay")
    require(len(set(ids)) == len(ids), "duplicate admission")
    return sorted(ids)


def comment_plan(event, owner):
    """The event snapshot is the admission receipt; never interpret arbitrary comments."""
    require(isinstance(event, dict) and event.get("action") == "created", "unsupported event")
    issue = event.get("issue", {})
    comment = event.get("comment", {})
    require(issue.get("number") == 7 and issue.get("state") == "open" and not issue.get("pull_request"), "wrong queue")
    require(comment.get("user", {}).get("login") == owner and event.get("sender", {}).get("login") == owner and comment.get("author_association") == "OWNER", "not authorized owner intake")
    require(type(comment.get("id")) is int and comment["id"] > 0, "missing event identity")
    body = comment.get("body")
    require(isinstance(body, str) and body.startswith(MARKER) and len(body.encode()) <= MAX_BYTES * MAX_BATCH, "invalid admission comment")
    entries = json.loads(body[len(MARKER):], object_pairs_hook=unique)
    require(isinstance(entries, list) and 0 < len(entries) <= MAX_BATCH, "invalid batch count")
    result = {}
    for data in entries:
        require(isinstance(data, dict), "invalid admission")
        ident = f"{data.get('package')}--{data.get('version')}"
        frozen = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
        parsed = parse(frozen, ident)
        require(len(parsed["locks"]) <= MAX_COMMENT_LOCKS, "owner comment lock cap exceeded; use reviewed manifest")
        require(ident not in OLD, "existing manual pin must use original lane")
        require(ident not in result, "duplicate admission")
        result[ident] = frozen.decode()
    return result


def build_matrix(entries):
    return {"include": [{"id": i, "copy": copy, "manifest": entries[i]}
                        for i in sorted(entries) for copy in ("first", "repeat")]}


def write_lock(data, raw, out):
    out.mkdir(mode=0o700, parents=True, exist_ok=True)
    (out / "runtime.lock").write_text("".join(
        f'{x["name"]}=={x["version"]} --hash=sha256:{x["sha256"]}\n'
        for x in sorted(data["locks"], key=lambda x: x["name"])
    ), encoding="ascii")
    (out / "admission.json").write_bytes(raw)


def probe(raw, ident):
    data = parse(raw, ident)
    dist = importlib.metadata.distribution(data["package"])
    require(dist.version == data["version"], "primary version mismatch")
    # A stdlib module or another distribution must not satisfy this test.
    module = importlib.import_module(data["module"])
    filename = getattr(module, "__file__", None)
    require(bool(filename), "module must have a file")
    path = Path(filename).resolve()
    owned = {Path(dist.locate_file(x)).resolve() for x in (dist.files or [])}
    require(path in owned, "import not owned by pinned distribution")
    result = {"import_and_ownership": "PASS"}
    if data["probe"] == "z3-sat-unsat":
        x = module.Int("synthetic_x")
        solver = module.Solver()
        solver.set(timeout=2000)
        solver.add(x > 3, x < 5)
        require(solver.check() == module.sat and solver.model()[x].as_long() == 4, "SAT control failed")
        solver.add(x == 5)
        require(solver.check() == module.unsat, "UNSAT control failed")
        result.update({"sat": "PASS", "unsat": "PASS"})
    return result


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--before")
    p.add_argument("--head", required=True)
    p.add_argument("--admission")
    p.add_argument("--event-file", type=Path)
    p.add_argument("--owner")
    p = sub.add_parser("lock")
    p.add_argument("commit")
    p.add_argument("ident")
    p.add_argument("out", type=Path)
    p = sub.add_parser("lock-env")
    p.add_argument("ident")
    p.add_argument("out", type=Path)
    p = sub.add_parser("probe")
    p.add_argument("ident")
    p.add_argument("manifest", type=Path)
    args = parser.parse_args()
    if args.cmd == "plan":
        require(sum(bool(x) for x in (args.before, args.admission, args.event_file)) == 1, "select one event mode")
        require(match(COMMIT, args.head), "invalid head commit")
        if args.event_file:
            require(bool(args.owner), "missing owner identity")
            entries = comment_plan(json.loads(args.event_file.read_bytes()), args.owner)
        elif args.admission:
            data, _ = read_commit(args.head, args.admission)
            require(base_ident(args.admission) not in OLD, "manual pin not supported here")
            validate_revision(args.head, args.admission, data)
            entries = {args.admission: json.dumps(data, sort_keys=True, separators=(",", ":"))}
        else:
            ids = plan(args.before, args.head)
            entries = {i: json.dumps(read_commit(args.head, i)[0], sort_keys=True, separators=(",", ":")) for i in ids}
        matrix = build_matrix(entries)
        print(f"matrix={json.dumps(matrix, separators=(',', ':'))}")
        print(f"count={len(entries)}")
    elif args.cmd == "lock":
        data, raw = read_commit(args.commit, args.ident)
        write_lock(data, raw, args.out)
        print(hashlib.sha256(raw).hexdigest())
    elif args.cmd == "lock-env":
        raw = os.environ["PINNED_MANIFEST"].encode()
        data = parse(raw, args.ident)
        write_lock(data, raw, args.out)
        print(hashlib.sha256(raw).hexdigest())
    else:
        print(json.dumps(probe(args.manifest.read_bytes(), args.ident)))


if __name__ == "__main__":
    main()
