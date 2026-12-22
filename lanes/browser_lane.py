"""Browser lane (stub): fallback when no filesystem lane is available.

Design intent, not yet wired: a driver opens a browser session, pastes the
job, waits for the reply, and hands back the same ticket/collect contract
as PhoneBridgeLane so the factory can treat lanes uniformly.
"""


class BrowserLane:
    def __init__(self, ledger=None):
        self._ledger = ledger

    def available(self) -> bool:
        return False  # stub: no driver attached yet

    def submit(self, job: dict) -> dict:
        return {
            "id": job.get("id", ""),
            "queued": False,
            "reason": "browser lane not yet wired",
        }

    def collect(self, job_id: str):
        return None
