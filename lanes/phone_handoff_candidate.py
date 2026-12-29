"""Candidate filesystem handoff for one existing queue.
Not connected to the real Folder Agent. Verify consumer lock semantics before
activation. Never treat file publication as proof the bot read or completed it.
"""
import fcntl
import hashlib
import json
import os
import tempfile
from pathlib import Path
from ..core.durable_queue import ID,sync_dir

ROUTES={"qwen":"qwen4","qwen4":"qwen4","qwen-4":"qwen4","deepseek":"deepseek"}
CAPS={"qwen4":36000,"deepseek":4000}

def canonical(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()

def write_new(path,raw):
    """Write+fsync then publish without overwriting an existing identity."""
    fd,tmp=tempfile.mkstemp(prefix=".handoff-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as out:
            out.write(raw); out.flush(); os.fsync(out.fileno())
        os.link(tmp,path)
        sync_dir(path.parent)
    finally:
        os.unlink(tmp)

def read_receipt(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("unsafe receipt")
    with open(path,"rb") as f: data=f.read(4097)
    if len(data)>4096: raise ValueError("oversized receipt")
    return json.loads(data)

class PhoneHandoffCandidate:
    def __init__(self,inbox,running):
        self.inbox=Path(inbox)
        self.running=Path(running)
        self.receipts=self.running/".factory-handoff-receipts"
        for p in (self.inbox,self.running,self.receipts):
            p.mkdir(parents=True,exist_ok=True,mode=0o700)
            if p.is_symlink() or not p.is_dir(): raise ValueError("unsafe handoff location")
        if self.inbox.resolve()==self.running.resolve():
            raise ValueError("inbox and running must differ")

    def submit(self,job):
        jid=job.get("id") if isinstance(job,dict) else None
        def refuse(reason):
            return {"id":jid,"queued":False,"reason":reason}
        if not isinstance(jid,str) or not ID.fullmatch(jid):
            return refuse("unsafe job identity")
        target=job.get("target")
        bot=ROUTES.get(target) if isinstance(target,str) else None
        text=job.get("text")
        if bot is None or not isinstance(text,str) or not text.strip() or len(text)>CAPS[bot]:
            return refuse("invalid route or payload")
        if bot=="deepseek" and ("legal" in text.casefold() or job.get("classification")!="nonlegal"):
            return refuse("DeepSeek requires explicit nonlegal classification")
        payload={"id":jid,"target":bot,"text":text,"voice":"owner"}
        raw=canonical(payload)
        sha=hashlib.sha256(raw).hexdigest()
        reserved=self.receipts/(jid+".reserved")
        submitted=self.receipts/(jid+".submitted")
        lockpath=self.running/(bot+".lock")
        jobpath=self.inbox/(jid+".json")
        with open(self.receipts/".lock","a+b") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if os.path.lexists(submitted):
                try:
                    receipt=read_receipt(submitted)
                except (ValueError,OSError,TypeError):
                    return refuse("uncertain receipt; reconcile")
                if receipt=={"id":jid,"bot":bot,"sha256":sha,"state":"submitted"}:
                    return {"id":jid,"bot":bot,"queued":True,"already_submitted":True,"payload_sha256":sha,"model_received":"NOT CHECKED"}
                return refuse("identity conflict; reconcile")
            if os.path.lexists(reserved) or os.path.lexists(jobpath):
                return refuse("uncertain existing handoff; reconcile")
            if os.path.lexists(lockpath):
                return refuse("busy - one job per bot")
            # Any failure after reservation intentionally retains the original
            # receipt/lock; never remove and blindly resubmit.
            write_new(reserved,canonical({"id":jid,"bot":bot,"sha256":sha,"state":"reserved"}))
            try:
                write_new(lockpath,str(os.getpid()).encode())
                write_new(jobpath,raw)
                write_new(submitted,canonical({"id":jid,"bot":bot,"sha256":sha,"state":"submitted"}))
            except Exception as exc:
                raise RuntimeError("uncertain handoff; reservation retained") from exc
            return {"id":jid,"bot":bot,"queued":True,"already_submitted":False,"payload_sha256":sha,"model_received":"NOT CHECKED"}
