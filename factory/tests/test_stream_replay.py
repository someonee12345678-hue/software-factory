import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from factory.quality.stream_replay import Journal, canonical


class StreamReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "test.db"
        self.journal = Journal(self.path, "p", "t", "r")
        self.seq, self.head = 0, None

    def raw(self, kind, payload=None, **changes):
        return canonical(dict(version=1, project="p", thread="t", run="r", seq=self.seq,
                              kind=kind, payload=payload or {}, prev_sha256=self.head) | changes)

    def push(self, kind, payload=None):
        raw = self.raw(kind, payload)
        result = self.journal.append(raw)
        self.seq += 1
        self.head = result["sha256"]
        return raw

    def test_disconnect_resume_reopen(self):
        self.push("RUN_STARTED")
        self.push("TEXT_MESSAGE_START", {"id":"m"})
        cursor = self.seq-1, self.head
        self.push("TEXT_MESSAGE_CONTENT", {"id":"m","delta":"bonjour"})
        self.journal = Journal(self.path, "p","t","r")
        self.assertEqual(self.journal.resume(*cursor)["events"][0]["event"]["payload"]["delta"], "bonjour")
        self.assertEqual(self.journal.resume()["status"], "RUNNING")
        self.push("TEXT_MESSAGE_END", {"id":"m"})
        self.push("RUN_FINISHED")
        self.assertEqual(self.journal.resume()["status"], "FINISHED")

    def test_exact_duplicate_and_changed_duplicate(self):
        first = self.push("RUN_STARTED")
        self.assertEqual(self.journal.append(first)["result"], "duplicate")
        with self.assertRaises(ValueError):
            self.journal.append(self.raw("RUN_ERROR", {"code":"bad"}, seq=0, prev_sha256=None))
        self.assertEqual(self.journal.resume()["head_seq"],0)

    def test_gap_and_wrong_scope(self):
        for change in [{"seq":1}, {"project":"q"}, {"thread":"u"}, {"run":"u"}, {"seq":True}, {"version":True}, {"prev_sha256":"a"*64}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.journal.append(self.raw("RUN_STARTED", **change))
        self.assertEqual(self.journal.resume()["status"], "EMPTY")

    def test_run_error_retains_partial(self):
        self.push("RUN_STARTED")
        self.push("TEXT_MESSAGE_START", {"id":"m"})
        self.push("TEXT_MESSAGE_CONTENT", {"id":"m","delta":"partial"})
        with self.assertRaises(ValueError): self.journal.append(self.raw("RUN_FINISHED"))
        self.push("RUN_ERROR", {"code":"disconnect_timeout"})
        self.assertEqual(self.journal.resume()["incomplete_message"],"m")
        with self.assertRaises(ValueError): self.journal.append(self.raw("RUN_FINISHED"))

    def test_cursor_bad_hash_and_tail_loss(self):
        self.push("RUN_STARTED")
        self.push("TOOL_STATUS", {"tool":"search","phase":"started"})
        with self.assertRaises(ValueError): self.journal.resume(0,"0"*64)
        with sqlite3.connect(self.path) as db:
            db.execute("DELETE FROM stream_events WHERE seq=1")
        with self.assertRaises(ValueError): self.journal.resume(1,self.head)

    def test_corrupt_row(self):
        self.push("RUN_STARTED")
        with sqlite3.connect(self.path) as db: db.execute("UPDATE stream_events SET hash=?",("0"*64,))
        with self.assertRaises(ValueError): self.journal.resume()
        with self.assertRaises(ValueError): self.journal.append(self.raw("RUN_FINISHED"))

    def test_json_and_size(self):
        for raw in [b'{"x":1,"x":2}',b'{"x":NaN}',b'\xff',b' '*65537,b'{"x":1e999}',b'[]']:
            with self.subTest(raw=raw[:20]), self.assertRaises(ValueError): self.journal.append(raw)
        self.push("RUN_STARTED")
        self.push("TEXT_MESSAGE_START", {"id":"m"})
        for delta in ["", "x"*32769, "\ud800"]:
            event = json.loads(self.raw("TEXT_MESSAGE_CONTENT", {"id":"m","delta":"ok"}))
            event["payload"]["delta"] = delta
            with self.assertRaises(ValueError): self.journal.append(json.dumps(event).encode())

    def test_concurrent_duplicate(self):
        raw = self.raw("RUN_STARTED")
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: self.journal.append(raw)["result"], range(16)))
        self.assertEqual(results.count("accepted"),1)
        self.assertEqual(results.count("duplicate"),15)

    def test_message_order_and_scope_isolation(self):
        self.push("RUN_STARTED")
        for kind, payload in [("TEXT_MESSAGE_END",{"id":"m"}),("TEXT_MESSAGE_CONTENT",{"id":"m","delta":"x"}),("RUN_STARTED",{}),("TOOL_STATUS",{"tool":"x","phase":"started","raw":"secret"})]:
            with self.assertRaises(ValueError): self.journal.append(self.raw(kind,payload))
        self.push("TEXT_MESSAGE_START", {"id":"m"})
        self.push("TEXT_MESSAGE_END", {"id":"m"})
        with self.assertRaises(ValueError): self.journal.append(self.raw("TEXT_MESSAGE_START", {"id":"m"}))
        self.assertEqual(Journal(self.path,"p","other","r").resume()["status"],"EMPTY")

    def test_total_bytes_limit(self):
        self.push("RUN_STARTED")
        self.push("TEXT_MESSAGE_START", {"id":"m"})
        with self.assertRaises(ValueError):
            for _ in range(40): self.push("TEXT_MESSAGE_CONTENT", {"id":"m","delta":"x"*32768})
        self.assertLess(self.journal.resume()["head_seq"],40)


if __name__ == "__main__":
    unittest.main()
