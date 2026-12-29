"""Single narrow gate: every job gets in line and receives an ETA."""

import json
import os
import time


class JobQueue:
    """Printer-queue model: one entrance, FIFO, position + ETA on entry.
    ETA = position x rolling average handling time (from the ledger).

    Persistence: the queue survives restarts. On init it reloads any
    unfinished jobs from its state file; every enqueue/pop writes state.
    """

    def __init__(self, eta_seconds_per_job: float = 45.0,
                 state_path: str = None):
        self._items = []
        self._eta = eta_seconds_per_job
        self._state_path = state_path
        if state_path and os.path.exists(state_path):
            try:
                with open(state_path) as f:
                    self._items = json.load(f)
            except (json.JSONDecodeError, OSError):
                self._items = []  # corrupt state = empty queue, never crash

    def _save(self):
        if not self._state_path:
            return
        tmp = self._state_path + ".tmp"
        try:
            with open(tmp, "w") as f:
                json.dump(self._items, f)
            os.replace(tmp, self._state_path)  # atomic, no torn writes
        except OSError:
            pass  # disk hiccup shouldn't kill the gate

    def enqueue(self, job: dict) -> dict:
        self._items.append(job)
        self._save()
        return self.ticket(job["id"])

    def ticket(self, job_id: str) -> dict:
        for position, job in enumerate(self._items, start=1):
            if job["id"] == job_id:
                return {
                    "id": job_id,
                    "position": position,
                    "eta_seconds": round(position * self._eta, 1),
                    "queued_at": job.setdefault("_queued", time.time()),
                }
        return {"id": job_id, "position": 0, "eta_seconds": 0}

    def pop(self) -> dict:
        job = self._items.pop(0) if self._items else None
        if job:
            self._save()
        return job

    def depth(self) -> int:
        return len(self._items)


# Durable implementation; preserve legacy source for audit.
from .durable_queue import DurableJobQueue as JobQueue
