"""Local, immutable content pointers and repeatable retrieval controls.

This is not a provider cache, model-attention proof, or automatic compactor.
Trusted head and pin choices are given by the caller, not inferred from text.
"""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from .acceptance import digest
from ..core.durable_queue import sync_dir

HEX = re.compile(r"[0-9a-f]{64}\Z")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
MAX_BLOB = 4*1024*1024

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def isid(x):
    return isinstance(x,str) and ID.fullmatch(x) is not None

def ishash(x):
    return isinstance(x,str) and HEX.fullmatch(x) is not None

class ContextArchive:
    def __init__(self, root):
        self.root=Path(root)
        self.root.mkdir(parents=True,exist_ok=True,mode=0o700)
        if self.root.is_symlink(): raise ValueError("unsafe archive")

    def put(self, raw):
        if not isinstance(raw,bytes) or not 0<len(raw)<=MAX_BLOB:
            raise ValueError("invalid content")
        key=sha(raw)
        path=self.root/key
        if os.path.lexists(path):
            if self.read(key)!=raw: raise ValueError("content mismatch")
            return key
        fd,tmp=tempfile.mkstemp(dir=self.root,prefix=".blob-")
        try:
            with os.fdopen(fd,"wb") as out:
                out.write(raw); out.flush(); os.fsync(out.fileno())
            try: os.link(tmp,path)
            except FileExistsError:
                if self.read(key)!=raw: raise ValueError("content mismatch")
            sync_dir(self.root)
        finally:
            os.unlink(tmp)
        return key

    def read(self,key):
        if not ishash(key): raise ValueError("invalid pointer")
        path=self.root/key
        if path.is_symlink() or not path.is_file(): raise ValueError("missing or unsafe blob")
        with open(path,"rb") as handle: data=handle.read(MAX_BLOB+1)
        if len(data)>MAX_BLOB or sha(data)!=key: raise ValueError("content corruption")
        return data

    def freeze(self, *, project, revision, parent, entries):
        if not isid(project) or type(revision) is not int or revision<0 or (parent is not None and not ishash(parent)):
            raise ValueError("invalid revision")
        if (revision==0)!=(parent is None): raise ValueError("missing or unexpected parent")
        if parent is not None:
            prior=self.manifest(parent)
            if prior["project"]!=project or prior["revision"]+1!=revision:
                raise ValueError("wrong parent")
        m={"schema":1,"project":project,"revision":revision,"parent":parent,"entries":entries}
        self._validate(m)
        if parent is not None:
            current={e["id"]:e for e in entries}
            for old in prior["entries"]:
                if old["pinned"] and current.get(old["id"])!=old:
                    raise ValueError("pinned constraint changed; explicit authorization required")
        for e in entries:
            self.read(e["sha256"])
        return self.put(json.dumps(m,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode())

    def _validate(self,m):
        if not isinstance(m,dict) or set(m)!={"schema","project","revision","parent","entries"} or type(m["schema"]) is not int or m["schema"]!=1 or not isid(m["project"]) or type(m["revision"]) is not int or m["revision"]<0:
            raise ValueError("invalid manifest")
        if m["parent"] is not None and not ishash(m["parent"]): raise ValueError("invalid parent")
        if (m["revision"]==0)!=(m["parent"] is None): raise ValueError("invalid lineage")
        entries=m["entries"]
        if not isinstance(entries,list) or not 1<=len(entries)<=2048: raise ValueError("entry count")
        names=set()
        for e in entries:
            if not isinstance(e,dict) or set(e)!={"id","sha256","kind","active","pinned"} or not isid(e["id"]) or e["id"] in names or not ishash(e["sha256"]) or e["kind"] not in ("instruction","document","conversation") or type(e["active"]) is not bool or type(e["pinned"]) is not bool:
                raise ValueError("invalid entry")
            if e["pinned"] and not e["active"]: raise ValueError("inactive pin")
            names.add(e["id"])

    def manifest(self,key):
        m=json.loads(self.read(key))
        self._validate(m)
        return m

    def restore(self, trusted_head, *, project, selected, budget_bytes):
        m=self.manifest(trusted_head)
        if m["project"]!=project: raise ValueError("cross-project pointer")
        if type(budget_bytes) is not int or not 0<budget_bytes<=MAX_BLOB: raise ValueError("invalid budget")
        if not isinstance(selected,list) or any(not isid(x) for x in selected) or len(set(selected))!=len(selected): raise ValueError("invalid selection")
        active={e["id"]:e for e in m["entries"] if e["active"]}
        if any(i not in active for i in selected): raise ValueError("unknown or superseded selection")
        # Preserve the frozen order; never let recency override explicit pinned constraints.
        keep=set(selected)|{i for i,e in active.items() if e["pinned"]}
        result=[]; used=0
        for e in m["entries"]:
            if e["id"] not in keep: continue
            data=self.read(e["sha256"])
            used+=len(data)
            if used>budget_bytes: raise ValueError("context budget too small; no silent trimming")
            result.append((e["id"],data))
        return result,{"head":trusted_head,"included":[i for i,_ in result],"bytes":used,"provider_cache":"NOT CHECKED","model_attention":"NOT CHECKED"}
