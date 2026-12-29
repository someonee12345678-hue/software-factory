"""Offline, exact-evidence paired retrieval evaluation; no LLM judge.
Trusted gold labels are independently authored and frozen by the caller.
A score is not legal correctness, statistical independence or certification.
"""
import hashlib
import math
import re
from collections import defaultdict
from factory.quality.stream_replay import canonical

ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
SHA=re.compile(r"[a-f0-9]{64}\Z")
MAX_CASES=10000
MAX_EVIDENCE=16
MAX_BYTES=16*1024*1024
KEYS={"source_id","original_sha256","passage_sha256"}


def insist(ok):
    if not ok:
        raise ValueError("invalid evaluation evidence")


def label(x):
    return isinstance(x,str) and ID.fullmatch(x) is not None


def evidence(items):
    insist(isinstance(items,list) and len(items)<=MAX_EVIDENCE)
    got=set()
    for e in items:
        insist(isinstance(e,dict) and set(e)==KEYS and label(e["source_id"])
                and all(isinstance(e[k],str) and SHA.fullmatch(e[k])
                        for k in ("original_sha256","passage_sha256")))
        key=tuple(e[k] for k in ("source_id","original_sha256","passage_sha256"))
        insist(key not in got)
        got.add(key)
    return frozenset(got)


def bound(target,confidence):
    """Zero-failure sample size under independent identical Bernoulli trials.
    This is a planning calculation, not evidence that trials are independent.
    """
    insist(type(target) in (float,int) and type(confidence) in (float,int)
            and 0<target<1 and 0<confidence<1)
    return math.ceil(math.log1p(-confidence)/math.log(target))


def gold_index(gold):
    insist(isinstance(gold,list) and 0<len(gold)<=MAX_CASES)
    index={}
    for row in gold:
        insist(isinstance(row,dict) and set(row)=={"id","scope","group","evidence"}
                and all(label(row[k]) for k in ("id","scope","group")) and row["id"] not in index)
        index[row["id"]]=(row["scope"],row["group"],evidence(row["evidence"]))
    # Dataset pin is canonical in case ID and evidence order, not caller order.
    normalized=[{"id":k,"scope":v[0],"group":v[1],"evidence":sorted(v[2])}
                for k,v in sorted(index.items())]
    raw=canonical(normalized)
    insist(len(raw)<=MAX_BYTES)
    return index,hashlib.sha256(raw).hexdigest()


def gold_digest(gold):
    return gold_index(gold)[1]


def evaluate(index,rows):
    insist(isinstance(rows,list) and len(rows)<=MAX_CASES)
    results={}
    for row in rows:
        insist(isinstance(row,dict) and set(row)=={"id","scope","status","evidence"}
                and label(row["id"]) and row["id"] in index and row["id"] not in results
                and label(row["scope"]) and row["status"] in ("ANSWERED","ABSTAIN"))
        got=evidence(row["evidence"])
        insist(bool(got)==(row["status"]=="ANSWERED"))
        scope,group,wanted=index[row["id"]]
        if row["scope"]!=scope:
            outcome="WRONG_SCOPE"
        elif got==wanted:
            outcome="PASS"
        elif not wanted:
            outcome="FALSE_ANSWER"
        elif not got:
            outcome="FALSE_ABSTAIN"
        elif got-wanted:
            outcome="WRONG_OR_EXTRA_EVIDENCE"
        else:
            outcome="INCOMPLETE_EVIDENCE"
        results[row["id"]]=outcome
    for k in index.keys()-results.keys():
        results[k]="MISSING"
    groups=defaultdict(list)
    for k,v in index.items():
        groups[v[1]].append(results[k])
    def summarize(v):
        counts={k:v.count(k) for k in sorted(set(v))}
        n=len(v)
        passes=counts.get("PASS",0)
        return {"trials":n,"passes":passes,"rate":passes/n,"outcomes":counts,
                "zero_failure_lower_95":(math.exp(math.log(0.05)/n) if passes==n else None)}
    return results,summarize(list(results.values())),{k:summarize(v) for k,v in sorted(groups.items())}


def compare(gold,expected_gold_sha256,baseline,candidate):
    blocked={"status":"BLOCK","certified":False,"release_authorized":False,
             "meaning":"NOT CHECKED","independence":"NOT CHECKED"}
    try:
        idx,pin=gold_index(gold)
        insist(expected_gold_sha256==pin)
        a,aa,ag=evaluate(idx,baseline)
        b,bb,bg=evaluate(idx,candidate)
        regressions=sorted(k for k in idx if a[k]=="PASS" and b[k]!="PASS")
        repairs=sorted(k for k in idx if a[k]!="PASS" and b[k]=="PASS")
        return {**blocked,"status":"MEASURED ONLY","gold_sha256":pin,
                "baseline":aa,"candidate":bb,"baseline_groups":ag,"candidate_groups":bg,
                "worst_candidate_group_rate":min(g["rate"] for g in bg.values()),
                "regressions":regressions,"repairs":repairs,
                "independent_zero_failure_trials_for_99_9pct_at_95pct":bound(.999,.95)}
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):
        return {**blocked,"reason":"invalid or changed benchmark evidence"}
