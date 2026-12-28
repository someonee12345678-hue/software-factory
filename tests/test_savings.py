"""Savings meter: tokens-per-job written to the ledger, /v1/savings data."""

import os
import tempfile
import unittest

from factory.adapters.savings import (
    MeteredChatbot,
    SavingsMeter,
    estimate_tokens,
)


class _Ledger:
    """Minimal ledger double with the same record() shape as the real one."""

    def __init__(self, path):
        self._path = path
        self.entries = []

    def record(self, job, state, detail):
        self.entries.append({"job": job, "state": state, "detail": detail})

    def append(self, line):  # mirrors the real ledger's file writes
        with open(self._path, "a", encoding="utf-8") as handle:
            handle.write(line.rstrip("\n") + "\n")


class _Bot:
    def complete(self, prompt):
        return "ok"


class SavingsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "ledger.jsonl")
        self.ledger = _Ledger(self.path)

    def _meter(self):
        return SavingsMeter(self.ledger)

    def test_estimate_is_quarter_of_bytes(self):
        self.assertEqual(estimate_tokens("abcd"), 1)
        self.assertEqual(estimate_tokens(""), 0)

    def test_record_writes_a_tokens_entry(self):
        self._meter().record("j1", 400, 100)
        entry = self.ledger.entries[-1]
        self.assertEqual(entry["state"], "tokens")
        self.assertIn("in_tokens", entry["detail"])

    def test_metered_chatbot_measures_prompt_and_reply(self):
        meter = self._meter()
        meter.current_job = "j2"
        MeteredChatbot(_Bot(), meter).complete("x" * 200)
        entry = self.ledger.entries[-1]
        self.assertEqual(entry["job"], "j2")
        self.assertEqual(entry["state"], "tokens")

    def test_summary_aggregates_by_job(self):
        meter = self._meter()
        meter.record("j1", 400, 100)
        meter.record("j1", 400, 100)
        meter.record("j2", 800, 50)
        summary = meter.summary(self.path
                                if os.path.exists(self.path) else None)
        self.assertEqual(summary["jobs"], 0)  # nothing on disk yet
        # write the entries to disk the way the real ledger does and re-read
        import json
        with open(self.path, "w", encoding="utf-8") as handle:
            for entry in self.ledger.entries:
                handle.write(json.dumps(entry) + "\n")
        summary = meter.summary(self.path)
        self.assertEqual(summary["jobs"], 2)
        self.assertEqual(summary["in_tokens"], 400)

    def test_no_job_records_nothing(self):
        meter = self._meter()
        meter.current_job = None
        MeteredChatbot(_Bot(), meter).complete("hello")
        self.assertEqual(self.ledger.entries, [])


if __name__ == "__main__":
    unittest.main()
