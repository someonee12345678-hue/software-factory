"""Savings meter: tokens-per-job estimated from payload sizes sent to AIs.

Every AI call in the pipeline is metered here and written into the factory
ledger as a ``tokens`` entry; the panel's /v1/savings reads those numbers.
Estimate: ~4 bytes per token (0.25 tokens/byte) - a trend number, not a bill.
"""

import json
import math
import time

TOKENS_PER_BYTE = 0.25


def estimate_tokens(data) -> int:
    size = len(data.encode("utf-8") if isinstance(data, str) else data)
    return int(math.ceil(size * TOKENS_PER_BYTE)) if size else 0


class SavingsMeter:
    def __init__(self, ledger, tokens_per_byte: float = TOKENS_PER_BYTE):
        self._ledger = ledger
        self._ratio = tokens_per_byte
        self.current_job = None

    def record(self, job_id, in_bytes: int, out_bytes: int) -> None:
        if not job_id:
            return
        in_tokens = int(math.ceil(in_bytes * self._ratio))
        out_tokens = int(math.ceil(out_bytes * self._ratio))
        self._ledger.record(
            job_id,
            "tokens",
            json.dumps(
                {
                    "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "in_bytes": in_bytes,
                    "out_bytes": out_bytes,
                    "in_tokens": in_tokens,
                    "out_tokens": out_tokens,
                    "saved_bytes": max(in_bytes - out_bytes, 0),
                },
                sort_keys=True,
            ),
        )

    def summary(self, path=None) -> dict:
        """Aggregate the token entries this meter wrote (for /v1/savings)."""
        source = path or getattr(self._ledger, "_path", None)
        if not source:
            return {"jobs": 0, "in_tokens": 0, "out_tokens": 0}
        jobs = {}
        try:
            with open(source, encoding="utf-8") as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    try:
                        entry = json.loads(line)
                    except ValueError:
                        continue
                    if entry.get("state") != "tokens":
                        continue
                    try:
                        detail = json.loads(entry.get("detail", ""))
                    except ValueError:
                        continue
                    slot = jobs.setdefault(entry.get("job", "unknown"),
                                           {"in_tokens": 0, "out_tokens": 0})
                    slot["in_tokens"] += detail.get("in_tokens", 0)
                    slot["out_tokens"] += detail.get("out_tokens", 0)
        except OSError:
            pass
        return {
            "jobs": len(jobs),
            "in_tokens": sum(v["in_tokens"] for v in jobs.values()),
            "out_tokens": sum(v["out_tokens"] for v in jobs.values()),
        }


class MeteredChatbot:
    """Wraps a ChatbotService; measures every prompt and reply, zero behaviour
    change for the bot itself."""

    def __init__(self, inner, meter):
        self._inner = inner
        self._meter = meter

    def complete(self, prompt: str) -> str:
        job = self._meter.current_job
        in_bytes = len(prompt.encode("utf-8"))
        reply = self._inner.complete(prompt)
        self._meter.record(job, in_bytes, len(reply.encode("utf-8")))
        return reply
