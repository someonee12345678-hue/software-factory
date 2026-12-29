"""Stdlib diagnostic coverage for the two pytest-only modules.

These tests do not replace the original pytest release gate. Synthetic only.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from factory.core.publish import PublishRefused, Publisher
from factory.server.app import FactoryApp


def good():
    return {"status":"packaged","artifact":{"c.py":"ok"},
            "proof":{"ok":True},"rollback_plan":{"restore":"x"}}


class PublishChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.pub=Publisher(str(Path(self.temp.name)/"a"))

    def test_publish(self):
        result=self.pub.publish({"id":"j1"},good())
        self.assertIn("published",result)

    def test_not_packaged(self):
        with self.assertRaises(PublishRefused):
            self.pub.publish({"id":"j2"},{"status":"failed"})

    def test_red_proof(self):
        data=good()
        data["proof"]["ok"]=False
        with self.assertRaises(PublishRefused):
            self.pub.publish({"id":"j3"},data)

    def test_missing_rollback(self):
        data=good()
        del data["rollback_plan"]
        with self.assertRaises(PublishRefused):
            self.pub.publish({"id":"j4"},data)

    def test_unsafe_id(self):
        with self.assertRaises(PublishRefused):
            self.pub.publish({"id":"../e"},good())


class WebhookChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name)
        self.app=FactoryApp({
            "chatbot":{"adapter":"mock"},
            "telephony":{"adapter":"mock","webhook_secret":"test-secret"},
            "storage":{"ledger":str(root/"ledger.jsonl"),"fingerprints":str(root/"fingerprints.json"),
                       "queue_state":str(root/"queue_state.json")},
            "watcher":{"inbox":str(root/"inbox"),"processed":str(root/"processed"),
                       "quarantine":str(root/"quarantine"),"debounce_seconds":0.05},
            "sandbox":{"allow_host_exec":False,"max_seconds":5,"max_memory_mb":128},
            "pipeline":{"max_retries":3,"max_seconds":10,"max_diff_lines":400,"best_of_n":1},
            "gates":{"auto_approve":True,"protected_paths":["infra/"],"high_risk_paths":["security/"]}})

    def headers(self,event="e1",secret="test-secret"):
        return {"X-Factory-Signature":secret,"X-Event-Id":event}

    def test_accept_new(self):
        code,payload=self.app.webhook(self.headers(),json.dumps({"text":"job"}).encode())
        self.assertEqual(code,202)
        self.assertGreater(payload["eta_seconds"],0)

    def test_bad_signature(self):
        self.assertEqual(self.app.webhook(self.headers(secret="no"),b"{}")[0],401)

    def test_missing_event(self):
        self.assertEqual(self.app.webhook({"X-Factory-Signature":"test-secret"},b"{}")[0],400)

    def test_malformed(self):
        self.assertEqual(self.app.webhook(self.headers("bad-1"),b"nope")[0],400)

    def test_duplicate(self):
        body=json.dumps({"text":"a"}).encode()
        self.app.webhook(self.headers(),body)
        self.assertEqual(self.app.webhook(self.headers(),body)[0],409)

    def test_depth(self):
        self.app.webhook(self.headers("x1"),json.dumps({"text":"a"}).encode())
        self.assertEqual(self.app.queue_status()[1]["depth"],1)


class NativeHostChecks(unittest.TestCase):
    def test_actual_host_tesseract_launch(self):
        binary=shutil.which("tesseract")
        self.assertIsNotNone(binary,"host Tesseract not available")
        self.assertTrue(os.access(binary,os.X_OK))
        result=subprocess.run([binary,"--version"],capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0)
        self.assertIn(b"tesseract",result.stdout.lower())
