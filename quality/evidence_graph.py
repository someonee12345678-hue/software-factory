"""Bounded, deterministic evidence DAG and stale-propagation experiment.

Inspects externally supplied snapshots. Hashes attest byte identity against an
independently trusted root, not authorship, meaning, legal correctness, or
completeness. No model, network, persistence, tool execution, or release.
"""
import hashlib
import heapq
import re
from collections import defaultdict
from factory.quality.stream_replay import canonical

MAX_NODES = 1024
MAX_EDGES = 8192
MAX_BYTES = 2 * 1024 * 1024
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
HASH = re.compile(r"[0-9a-f]{64}\Z")
KINDS = {"SOURCE", "PASSAGE", "CLAIM", "WORK"}
FIELDS = {"scope", "id", "kind", "payload_sha256", "depends_on"}
ORDER = {"SOURCE":0,"PASSAGE":1,"CLAIM":2,"WORK":3}


def require(ok):
    if not ok:
        raise ValueError("invalid graph evidence")


def h(raw):
    return hashlib.sha256(raw).hexdigest()


def label(value):
    return isinstance(value,str) and ID.fullmatch(value) is not None


def digest(value):
    return isinstance(value,str) and HASH.fullmatch(value) is not None


def index(scope, nodes):
    require(label(scope) and isinstance(nodes,list) and 0<len(nodes)<=MAX_NODES)
    by_id, children, degree = {}, defaultdict(list), {}
    edges=0
    for node in nodes:
        require(isinstance(node,dict) and set(node)==FIELDS
                and node["scope"]==scope and label(node["id"])
                and isinstance(node["kind"],str) and node["kind"] in KINDS
                and digest(node["payload_sha256"]) and node["id"] not in by_id
                and isinstance(node["depends_on"],list))
        deps=node["depends_on"]
        require(len(deps)<=MAX_NODES and all(label(d) for d in deps)
                and len(deps)==len(set(deps)) and node["id"] not in deps)
        require((not deps)==(node["kind"]=="SOURCE"))
        edges+=len(deps)
        require(edges<=MAX_EDGES)
        by_id[node["id"]]={**node,"depends_on":sorted(deps)}
    require(len(canonical(list(by_id.values())))<=MAX_BYTES)
    for name,node in by_id.items():
        degree[name]=len(node["depends_on"])
        for dep in node["depends_on"]:
            require(dep in by_id and ORDER[by_id[dep]["kind"]] <= ORDER[node["kind"]]
                    and by_id[dep]["kind"]!="WORK"
                    and (node["kind"]!="PASSAGE" or by_id[dep]["kind"]=="SOURCE"))
            children[dep].append(name)
    ready=[name for name,n in degree.items() if n==0]
    heapq.heapify(ready)
    ordered=[]
    while ready:
        name=heapq.heappop(ready)
        ordered.append(name)
        for child in children[name]:
            degree[child]-=1
            if degree[child]==0:
                heapq.heappush(ready,child)
    require(len(ordered)==len(by_id))
    # Every node digest commits to its own identity and dependency identities,
    # including the recursive hashes of every prior dependency.
    commits={}
    for name in ordered:
        node=by_id[name]
        commits[name]=h(canonical({"node":node,"parents":[[p,commits[p]] for p in node["depends_on"]]}))
    root=h(canonical({"version":1,"scope":scope,"nodes":[[n,commits[n]] for n in sorted(commits)]}))
    return by_id,children,ordered,commits,root


def checkpoint(scope,nodes):
    """Compute a checkpoint; caller must preserve it independently."""
    return index(scope,nodes)[-1]


def compare(scope, previous, expected_previous_root, current):
    """Compare immutable snapshots; any changed/removed dependency marks all
    its old descendants STALE (including nodes deleted in the new graph).
    New/changed content is never automatically 'approved'.
    """
    blocked={"status":"BLOCK","release_authorized":False,
             "meaning":"NOT CHECKED","checkpoint_authenticity":"NOT CHECKED"}
    try:
        require(digest(expected_previous_root))
        old,children,_,before,old_root=index(scope,previous)
        require(old_root==expected_previous_root)
        new,_,order,after,new_root=index(scope,current)
        direct={n for n in old if n not in new or old[n]!=new[n]}
        stale=set(direct)
        queue=list(direct)
        for n in queue:
            for child in children[n]:
                if child not in stale:
                    stale.add(child)
                    queue.append(child)
        # Recursive digests are an independent invariant for unchanged IDs.
        require(all((before[n]!=after[n])==(n in stale) for n in old.keys()&new.keys()))
        added=new.keys()-old.keys()
        return {**blocked,"status":"CHECKPOINT MATCH ONLY","old_root":old_root,
                "new_root":new_root,"direct_changes":sorted(direct),
                "stale_previous_ids":sorted(stale),"new_ids":sorted(added),
                "rebuild_order":[n for n in order if n in stale or n in added]}
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):
        return {**blocked,"reason":"invalid graph, cross-scope dependency or checkpoint mismatch"}
