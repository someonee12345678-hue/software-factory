"""Static architecture inventory and drift guard (no execution, no install).
Trusted policy and complete source inventory must come from outside candidate control.
Direct imports only; dynamic execution and unresolved imports require review.
"""
import ast
import hashlib
import json
import re
import sys
from collections import defaultdict

MAX_MODULES = 512
MAX_FILE = 512 * 1024
MAX_TOTAL = 16 * 1024 * 1024
PATH = re.compile(r"factory(?:/[A-Za-z_][A-Za-z_0-9]*)+\.py\Z")
DYNAMIC = {"__import__", "eval", "exec", "import_module", "spec_from_file_location", "run_module", "run_path"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def module_name(path):
    require(isinstance(path, str) and PATH.fullmatch(path), "invalid source path")
    return path[:-3].replace("/", ".").removesuffix(".__init__")


def inventory(sources):
    """Input: complete runtime .py path -> raw bytes, selected by trusted caller."""
    require(isinstance(sources, dict) and 0 < len(sources) <= MAX_MODULES, "source inventory count")
    modules, total = {}, 0
    hashes, shadowed = {}, {}
    for path, data in sources.items():
        name = module_name(path)
        require(isinstance(data, bytes) and len(data) <= MAX_FILE, "source file size")
        total += len(data)
        require(total <= MAX_TOTAL, "source inventory size")
        hashes[path] = hashlib.sha256(data).hexdigest()
        if name in modules:
            old = modules[name]
            require(path.endswith("/__init__.py") != old[0].endswith("/__init__.py"), "ambiguous module collision")
            active, legacy = ((path,data),old) if path.endswith("/__init__.py") else (old,(path,data))
            modules[name] = active
            shadowed[name+"#shadowed"] = legacy
        else:
            modules[name] = (path,data)
    edges, external, review = set(), set(), set()
    for name, (path, _) in shadowed.items():
        review.add((name, "shadowed-module:"+path))
    for name, (path, data) in sorted((modules | shadowed).items()):
        tree = ast.parse(data, filename=path)
        package = name if path.endswith("/__init__.py") else name.rpartition(".")[0]
        def add(target):
            root = target.split(".")[0]
            if root == "factory":
                if target in modules:
                    if target != name:
                        edges.add((name, target))
                else:
                    review.add((name, "unresolved:" + target))
            elif root not in sys.stdlib_module_names:
                external.add((name, root))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for item in node.names:
                    add(item.name)
                    if item.name.split(".")[0] in {"importlib", "runpy", "builtins"}:
                        review.add((name, "dynamic-import-capability:" + item.name))
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    parts = package.split(".")
                    require(node.level <= len(parts), "relative import escapes package")
                    target = ".".join(parts[:len(parts)-node.level+1])
                    if node.module:
                        target += "." + node.module
                else:
                    target = node.module
                if target:
                    add(target)
                    if target == "factory" or target.startswith("factory."):
                        for item in node.names:
                            full = target + "." + item.name
                            if full in modules:
                                add(full)
                            if item.name == "*":
                                review.add((name, "wildcard:" + target))
                    if target in {"importlib", "runpy", "builtins"}:
                        review.add((name, "dynamic-import-capability:" + target))
            elif isinstance(node, ast.Call):
                func = node.func
                called = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
                if called in DYNAMIC:
                    review.add((name, "dynamic-call:" + called))
    # Reachability yields every cyclic edge, not only the first cycle.
    adjacency = defaultdict(set)
    for a, b in edges:
        adjacency[a].add(b)
    def reachable(start, goal):
        pending, seen = [start], set()
        while pending:
            node = pending.pop()
            if node == goal:
                return True
            if node not in seen:
                seen.add(node)
                pending.extend(adjacency[node] - seen)
        return False
    cyclic = {(a,b) for a,b in edges if reachable(b,a)}
    return {"schema":1, "files":hashes, "bytes":total,
            "edges":[list(e) for e in sorted(edges)], "external":[list(e) for e in sorted(external)],
            "review":[list(e) for e in sorted(review)], "cyclic":[list(e) for e in sorted(cyclic)]}


def assess(sources, baseline, max_bytes):
    """Detect new static dependencies, cycles, missing files and budget growth.
    Does not authorize release; existing review flags remain explicitly visible.
    """
    try:
        require(type(max_bytes) is int and 0 < max_bytes <= MAX_TOTAL, "budget")
        require(isinstance(baseline, dict) and set(baseline) == {"schema","files","bytes","edges","external","review","cyclic"}
                and type(baseline["schema"]) is int and baseline["schema"] == 1, "baseline")
        require(isinstance(baseline["files"],dict) and 0 < len(baseline["files"]) <= MAX_MODULES
                and type(baseline["bytes"]) is int and 0 <= baseline["bytes"] <= MAX_TOTAL, "baseline files")
        for path, digest in baseline["files"].items():
            module_name(path)
            require(isinstance(digest,str) and re.fullmatch(r"[a-f0-9]{64}",digest), "baseline digest")
        current = inventory(sources)
        gaps = {}
        for key in ("edges","external","review","cyclic"):
            old = baseline[key]
            require(isinstance(old,list) and len(old)<=MAX_MODULES*MAX_MODULES
                    and all(isinstance(e,list) and len(e)==2 and all(isinstance(x,str) for x in e) for e in old), "baseline graph")
            gaps["new_"+key] = [list(x) for x in sorted(set(map(tuple,current[key])) - set(map(tuple,old)))]
        gaps["missing_files"] = sorted(set(baseline["files"]) - set(current["files"]))
        gaps["new_files"] = sorted(set(current["files"]) - set(baseline["files"]))
        gaps["budget_exceeded"] = current["bytes"] > max_bytes
        return {"status":"BLOCK" if any(gaps.values()) else "NO STATIC DRIFT",
                "release_authorized":False,"gaps":gaps,"inventory":current,
                "inventory_sha256":hashlib.sha256(json.dumps(current,sort_keys=True,separators=(",",":")).encode()).hexdigest()}
    except (ValueError, TypeError, SyntaxError, UnicodeError, RecursionError, MemoryError):
        return {"status":"BLOCK","release_authorized":False,"reason":"invalid or incomplete static evidence"}
