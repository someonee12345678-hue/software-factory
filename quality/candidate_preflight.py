"""Pure strict structural preflight for a LOCAL candidate, no write/release permission.

The production publisher must call this before any artifact write once approved.
A separate trusted runner must establish real proof, rollback recovery and atomicity.
Never use a structural PASS as release or deployment evidence.
"""
import hashlib
import json
import re

SAFE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
def candidate_manifest(job, result):
    if not isinstance(job, dict) or not isinstance(result, dict):
        raise ValueError("invalid job or result")
    job_id=job.get("id")
    if not isinstance(job_id,str) or not SAFE.fullmatch(job_id):
        raise ValueError("unsafe job id")
    if result.get("status")!="packaged":
        raise ValueError("not packaged")
    proof=result.get("proof")
    if not isinstance(proof,dict) or proof.get("ok") is not True:
        raise ValueError("proof not explicitly true")
    rollback=result.get("rollback_plan")
    if not isinstance(rollback,dict) or not isinstance(rollback.get("restore"),str) or not rollback["restore"].strip():
        raise ValueError("missing rollback instructions")
    artifacts=result.get("artifact")
    if not isinstance(artifacts,dict) or not artifacts or len(artifacts)>256:
        raise ValueError("empty/oversized artifact list")
    manifest={}
    folded=set()
    size=0
    for name,content in artifacts.items():
        if not isinstance(name,str) or not SAFE.fullmatch(name) or name.casefold() in folded:
            raise ValueError("unsafe/ambiguous artifact name")
        folded.add(name.casefold())
        if not isinstance(content,str) or not content.strip():
            raise ValueError("empty/nontext artifact")
        raw=content.encode("utf-8")
        size+=len(raw)
        if size>16*1024*1024:
            raise ValueError("artifact budget exceeded")
        manifest[name]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    data=json.dumps({"job":job_id,"files":manifest},sort_keys=True,separators=(",",":")).encode()
    return {"status":"PASS","scope":"local-candidate-structure-only","files":manifest,
            "manifest_sha256":hashlib.sha256(data).hexdigest(),"release_authorized":False}
