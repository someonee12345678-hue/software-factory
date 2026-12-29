"""One folder gate: recoverable file escrow before the existing durable queue."""
import fcntl
import hashlib
import json
import os
import stat
import time
import uuid
from pathlib import Path
from ..core.durable_queue import sync_dir, valid_job

MAX_FILE = 1024 * 1024

class DurableFolderLane:
    def __init__(self, config, queue, ledger, intake=None):
        watch = config.get("watcher", {})
        self.inbox = Path(watch.get("inbox", "data/inbox")).absolute()
        self.processed = Path(watch.get("processed", "data/processed")).absolute()
        self.quarantine = Path(watch.get("quarantine", "data/quarantine")).absolute()
        self.stage = self.inbox / ".factory-intake"
        self.debounce = float(watch.get("debounce_seconds", 0.2))
        if not 0 <= self.debounce <= 30:
            raise ValueError("invalid debounce")
        for p in (self.inbox, self.processed, self.quarantine, self.stage):
            p.mkdir(parents=True, exist_ok=True)
            if p.is_symlink() or not p.is_dir(): raise ValueError("unsafe intake location")
        if len({str(p.resolve()) for p in (self.inbox,self.processed,self.quarantine)}) != 3:
            raise ValueError("intake locations must be distinct")
        self.queue, self.ledger = queue, ledger

    def _move_stage(self, item, dest):
        # Keep a whole original in an identity-named directory; never overwrite.
        dest = dest / item.name
        if os.path.lexists(dest):
            raise OSError("archive collision; preserved in escrow")
        os.rename(item, dest)
        sync_dir(dest.parent)
        sync_dir(self.stage)

    def _hold(self, item, reason):
        self.ledger.record(item.name,"intake-held",reason)
        self._move_stage(item,self.quarantine)

    def _process(self, item):
        files = list(item.iterdir())
        if not files: # crash after creating empty escrow, before moving source
            item.rmdir()
            sync_dir(self.stage)
            return 0
        if len(files) != 1: raise ValueError("invalid escrow layout")
        p=files[0]
        if p.is_symlink() or not p.is_file():
            self._hold(item,"nonregular input"); return 0
        if p.suffix.lower() != ".json":
            # Do not auto-forward arbitrary documents or OCR to an external model.
            self._hold(item,"local document/OCR review required"); return 0
        with open(p,"rb") as handle:
            before=os.fstat(handle.fileno())
            raw=handle.read(MAX_FILE+1)
            after=os.fstat(handle.fileno())
            if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):
                raise OSError("input changed during read; held in escrow")
            os.fsync(handle.fileno())
        sync_dir(item)
        try:
            if len(raw)>MAX_FILE: raise ValueError("input over budget")
            job=json.loads(raw.decode("utf-8"))
            valid_job(job)
            if "text" not in job: raise ValueError("missing text")
            if not isinstance(job.get("target","generic"),str): raise ValueError("invalid target")
            if "_factory_result" in job: raise ValueError("private retry field")
        except (ValueError,UnicodeError,TypeError):
            self._hold(item,"malformed or oversized job"); return 0
        job["target"]=job.get("target","generic")
        job["_hash"]=hashlib.sha256(raw).hexdigest()
        # An exception here retains the original escrow. No optimistic acknowledgment.
        ticket=self.queue.enqueue(job)
        if ticket.get("duplicate"):
            self._hold(item,"duplicate identity; original retained for reconciliation")
            return 0
        self.ledger.record(job["id"],"queued","durable folder gate position %d"%ticket["position"])
        self._move_stage(item,self.processed)
        return 1

    def poll_once(self):
        count=0
        with open(self.stage/".lock","a+b") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            try:
                # Resume existing escrow first: it is not a separate job queue.
                for item in sorted(self.stage.iterdir()):
                    if item.is_symlink(): raise ValueError("unsafe escrow entry")
                    if item.is_dir(): count+=self._process(item)
                for p in sorted(self.inbox.iterdir()):
                    if p.name.startswith(".") or p.is_symlink() or not p.is_file():
                        continue
                    a=p.stat()
                    time.sleep(self.debounce)
                    try: b=p.stat()
                    except FileNotFoundError: continue
                    if (a.st_size,a.st_mtime_ns,a.st_ino)!=(b.st_size,b.st_mtime_ns,b.st_ino) or b.st_size==0:
                        continue
                    item=self.stage/("intake-"+uuid.uuid4().hex)
                    item.mkdir(mode=0o700)
                    sync_dir(self.stage)
                    os.rename(p,item/p.name)
                    sync_dir(item)
                    sync_dir(self.inbox)
                    count+=self._process(item)
                return count
            finally:
                fcntl.flock(lock,fcntl.LOCK_UN)
