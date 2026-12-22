"""Watchdog: proves the factory is alive, and restores it if it isn't.

Persistence model:
- the worker writes a heartbeat (pid + timestamp) to a state file
- on restart, the watchdog replays the queue state file (already
  persistent in core.queue) and clears stale locks
- no ad-hoc watchers: this is the only supervised loop in the pipeline
"""

import json
import os
import time


class Watchdog:
    STALE_SECONDS = 120

    def __init__(self, state_dir="data"):
        self._dir = os.path.abspath(state_dir)
        os.makedirs(self._dir, exist_ok=True)
        self._heartbeat = os.path.join(
            self._dir, "watchdog_heartbeat.json"
        )

    def beat(self, note=""):
        """Worker calls this every loop: 'I am alive, here is when'."""
        state = {
            "pid": os.getpid(),
            "at": time.time(),
            "note": str(note)[:80],
        }
        tmp = self._heartbeat + ".tmp"
        try:
            with open(tmp, "w") as handle:
                json.dump(state, handle)
            os.replace(tmp, self._heartbeat)
        except OSError:
            pass  # heartbeat loss must never crash the worker

    def last_beat(self):
        try:
            with open(self._heartbeat) as handle:
                return json.load(handle)
        except (OSError, json.JSONDecodeError):
            return None

    def is_stale(self):
        beat = self.last_beat()
        if beat is None:
            return True
        return (time.time() - beat.get("at", 0)) > self.STALE_SECONDS

    def recover(self, stale_lock_dirs=()):
        """On restart: clear stale bot locks so no lane stays busy forever."""
        cleared = 0
        for directory in stale_lock_dirs:
            directory = os.path.abspath(directory)
            if not os.path.isdir(directory):
                continue
            for name in os.listdir(directory):
                if not name.endswith(".lock"):
                    continue
                path = os.path.join(directory, name)
                try:
                    if time.time() - os.path.getmtime(path) > (
                        self.STALE_SECONDS
                    ):
                        os.remove(path)
                        cleared += 1
                except OSError:
                    pass
        return {"cleared_locks": cleared, "was_stale": self.is_stale()}
