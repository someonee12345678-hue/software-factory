"""Frozen acceptance and hash-linked observations. No self-attested release authority."""
import hashlib
import json
import re

HEX=re.compile(r"[0-9a-f]{64}\Z")
GIT=re.compile(r"[0-9a-f]{40}\Z")
IDENT=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
ZERO="0"*64

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()

def valid(value,pattern):
    return isinstance(value,str) and pattern.fullmatch(value) is not None

def verify_acceptance(criteria,receipts,*,trusted_criteria_sha,head,artifact_sha,builder,verifier):
    """Inputs must come from an authenticated control plane; this function cannot authenticate users."""
    def fail(reason):
        return {"status":"FAIL","reason":reason,"release_authorized":False}
    try:
        if not all(valid(x,IDENT) for x in (builder,verifier)) or builder.casefold()==verifier.casefold():
            return fail("independent verifier required")
        if not valid(trusted_criteria_sha,HEX) or not valid(head,GIT) or not valid(artifact_sha,HEX):
            return fail("invalid trusted bindings")
        if not isinstance(criteria,list) or not 1<=len(criteria)<=512 or digest(criteria)!=trusted_criteria_sha:
            return fail("criteria changed or missing")
        expected={}
        for c in criteria:
            if not isinstance(c,dict) or set(c)!={"id","expected_exit","description"} or not valid(c["id"],IDENT) or c["id"] in expected or type(c["expected_exit"]) is not int or not 0<=c["expected_exit"]<=255 or not isinstance(c["description"],str) or not c["description"].strip():
                return fail("invalid criterion")
            expected[c["id"]]=c["expected_exit"]
        if not isinstance(receipts,list) or len(receipts)!=len(expected): return fail("missing or extra evidence")
        seen=set()
        for row in receipts:
            if not isinstance(row,dict) or set(row)!={"id","head","artifact_sha","criteria_sha","verifier","exit","evidence_sha"}:
                return fail("invalid receipt fields")
            i=row["id"]
            if not valid(i,IDENT) or i not in expected or i in seen: return fail("duplicate or unknown criterion")
            seen.add(i)
            if (row["head"],row["artifact_sha"],row["criteria_sha"],row["verifier"])!=(head,artifact_sha,trusted_criteria_sha,verifier):
                return fail("stale or wrong verifier")
            if type(row["exit"]) is not int or row["exit"]!=expected[i] or not valid(row["evidence_sha"],HEX):
                return fail("failed check or missing evidence")
        return {"status":"PASS","scope":"evidence-shape-and-bindings-only","checks":len(seen),"release_authorized":False,"identity_authenticated":False}
    except (ValueError,TypeError,OverflowError):
        return fail("malformed evidence")

def verify_trace(events,*,trusted_tail,expected_count):
    """Detect corruption/reordering against independently retained count and tail."""
    if not valid(trusted_tail,HEX) or type(expected_count) is not int or not 0<=expected_count<=10000 or not isinstance(events,list) or len(events)!=expected_count:
        return False
    previous=ZERO
    for n,e in enumerate(events,1):
        if not isinstance(e,dict) or set(e)!={"seq","tool","input_sha","output_sha","revision","status","previous","hash"}:
            return False
        if type(e["seq"]) is not int or e["seq"]!=n or e["previous"]!=previous or not valid(e["tool"],IDENT) or not all(valid(e[x],HEX) for x in ("input_sha","output_sha","revision","hash")) or e["status"] not in ("PASS","FAIL","NOT CHECKED"):
            return False
        if digest({k:v for k,v in e.items() if k!="hash"})!=e["hash"]: return False
        previous=e["hash"]
    return previous==trusted_tail
