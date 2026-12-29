"""Single, durable queue. An unacknowledged claim is retained, never replayed blindly."""
import copy
import fcntl
import json
import os
import re
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
MAX_STATE = 32 * 1024 * 1024

def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def valid_job(job):
    if not isinstance(job, dict) or not isinstance(job.get("id"), str) or not ID.fullmatch(job["id"]):
        raise ValueError("invalid job identity")
    if "text" in job and (not isinstance(job["text"], str) or not job["text"].strip()):
        raise ValueError("invalid job text")

class DurableJobQueue:
    def __init__(self, eta_seconds_per_job=45.0, state_path=None):
        self._eta = eta_seconds_per_job
        self._path = Path(state_path).absolute() if state_path else None
        self._mutex = threading.RLock()
        self._memory = {"version":2,"pending":[],"active":{},"done":{}}
        if self._path:
            self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._transaction():
            pass

    @contextmanager
    def _transaction(self):
        with self._mutex:
            if not self._path:
                s = copy.deepcopy(self._memory)
                yield s
                self._memory = s
                return
            # Cross-process and thread serialization; never hold across model calls.
            with open(str(self._path)+".lock","a+b") as lock:
                fcntl.flock(lock,fcntl.LOCK_EX)
                try:
                    s = self._load()
                    old = copy.deepcopy(s)
                    yield s
                    if s != old:
                        self._save(s)
                finally:
                    fcntl.flock(lock,fcntl.LOCK_UN)

    def _load(self):
        if not self._path.exists():
            return {"version":2,"pending":[],"active":{},"done":{}}
        with open(self._path,"rb") as handle:
            raw = handle.read(MAX_STATE+1)
        if len(raw)>MAX_STATE:
            raise ValueError("queue state exceeds budget")
        s=json.loads(raw)
        if isinstance(s,list): # legacy queue file, migrate on first mutation
            s={"version":2,"pending":s,"active":{},"done":{}}
        if not isinstance(s,dict) or set(s)!={"version","pending","active","done"} or type(s["version"]) is not int or s["version"]!=2:
            raise ValueError("unknown queue state")
        if not isinstance(s["pending"],list) or not isinstance(s["active"],dict) or not isinstance(s["done"],dict):
            raise ValueError("malformed queue state")
        ids=[]
        for job in s["pending"]:
            valid_job(job); ids.append(job["id"])
        for key, job in s["active"].items():
            valid_job(job)
            if key!=job["id"]: raise ValueError("wrong active identity")
            ids.append(key)
        for key, outcome in s["done"].items():
            if not ID.fullmatch(key) or not isinstance(outcome,str): raise ValueError("malformed completion")
            ids.append(key)
        if len(ids)!=len(set(ids)): raise ValueError("duplicate queue identity; recovery required")
        return s

    def _save(self,s):
        raw=json.dumps(s,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode()
        if len(raw)>MAX_STATE: raise OSError("queue state budget reached")
        fd, tmp=tempfile.mkstemp(prefix=".queue-",dir=self._path.parent)
        try:
            with os.fdopen(fd,"wb") as f:
                f.write(raw); f.flush(); os.fsync(f.fileno())
            os.replace(tmp,self._path)
            sync_dir(self._path.parent)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)

    def _ticket(self,s,job_id):
        for i,job in enumerate(s["pending"],1):
            if job["id"]==job_id:
                return {"id":job_id,"position":i,"eta_seconds":round(i*self._eta,1),"queued_at":job.get("_queued")}
        return {"id":job_id,"position":0,"eta_seconds":0}

    def enqueue(self, job):
        valid_job(job)
        item=copy.deepcopy(job)
        item.pop("_factory_result",None) # private retry data cannot be injected
        item["_queued"]=time.time()
        with self._transaction() as s:
            if item["id"] in s["active"] or item["id"] in s["done"] or any(x["id"]==item["id"] for x in s["pending"]):
                return {**self._ticket(s,item["id"]),"duplicate":True}
            s["pending"].append(item)
            return self._ticket(s,item["id"])

    def ticket(self,job_id):
        with self._transaction() as s:
            return self._ticket(s,job_id)

    def claim(self):
        """Exactly one active job. A crash holds the queue for reconciliation."""
        with self._transaction() as s:
            if s["active"] or not s["pending"]: return None
            job=s["pending"].pop(0)
            s["active"][job["id"]]=job
            return copy.deepcopy(job)

    def pop(self):
        """Legacy offline callers: persistent pops retain unacknowledged jobs."""
        with self._transaction() as s:
            if not s["pending"]: return None
            job=s["pending"].pop(0)
            if self._path:
                s["active"][job["id"]]=job
            else:
                s["done"][job["id"]]="legacy-pop"
            return copy.deepcopy(job)

    def ack(self,job_id,outcome):
        if not isinstance(outcome,str) or not outcome: raise ValueError("missing outcome")
        with self._transaction() as s:
            if job_id not in s["active"]: raise ValueError("no active job")
            del s["active"][job_id]
            s["done"][job_id]=outcome

    def retry(self,job_id,result):
        """Only an explicit known-refused retry; retain the already built candidate."""
        with self._transaction() as s:
            if job_id not in s["active"]: raise ValueError("no active job")
            job=s["active"].pop(job_id)
            job["_factory_result"]=copy.deepcopy(result)
            s["pending"].append(job)

    def depth(self):
        with self._transaction() as s:
            return len(s["pending"])+len(s["active"])

    def recovery(self):
        with self._transaction() as s:
            return {"pending":len(s["pending"]),"unacknowledged":sorted(s["active"]),
                    "completed":len(s["done"]),"automatic_replay":False}
