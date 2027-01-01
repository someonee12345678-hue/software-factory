"""Tests for real sandbox proof, spending limits, allowlists, and policy gates."""

import json
import os
import subprocess
from unittest.mock import patch

import pytest

from factory.adapters.chatbot import (
    ChatCompletionsChatbot,
    SpendingLimitError,
)
from factory.adapters.sandbox import Sandbox
from factory.adapters.storage import Fingerprints, Ledger
from factory.core.pipeline import Pipeline
from factory.core.strict_policy import StrictPolicyGate
from factory.lanes.github_lane import GitHubLane


def _real_config(tmp_path):
    return {
        "chatbot": {"adapter": "chat_completions"},
        "storage": {
            "ledger": str(tmp_path / "ledger.jsonl"),
            "fingerprints": str(tmp_path / "fingerprints.json"),
            "spend_path": str(tmp_path / "spend.json"),
        },
        "sandbox": {
            "allow_host_exec": True,
            "max_seconds": 5,
            "max_memory_mb": 256,
        },
        "pipeline": {
            "max_retries": 3,
            "max_seconds": 15,
            "max_diff_lines": 400,
            "best_of_n": 1,
        },
        "gates": {
            "auto_approve": True,
            "protected_paths": ["infra/"],
            "high_risk_paths": ["security/"],
        },
    }


def test_wrong_answer_is_refused():
    sbx = Sandbox(allow_host_exec=True, max_seconds=5, max_memory_mb=256)
    files = {"solution.py": "def add(a, b):\n    return a - b\n"}
    tests = {
        "test_solution.py": (
            "import unittest\n"
            "import solution\n"
            "class T(unittest.TestCase):\n"
            "    def test_add(self):\n"
            "        self.assertEqual(solution.add(2, 3), 5)\n"
        )
    }
    res = sbx.run_project(files, tests)
    assert res["ok"] is False
    assert res["tests_run"] == 1


def test_api_key_is_not_readable_in_sandbox(monkeypatch):
    monkeypatch.setenv("FACTORY_LLM_KEY", "secret-do-not-leak")
    sbx = Sandbox(allow_host_exec=True, max_seconds=5, max_memory_mb=256)
    files = {
        "solution.py": (
            "import os\n"
            "def read_key():\n"
            "    return os.environ.get('FACTORY_LLM_KEY')\n"
        )
    }
    tests = {
        "test_solution.py": (
            "import unittest\n"
            "import solution\n"
            "class T(unittest.TestCase):\n"
            "    def test_no_key(self):\n"
            "        self.assertIsNone(solution.read_key())\n"
        )
    }
    res = sbx.run_project(files, tests)
    assert res["ok"] is True
    assert res["tests_run"] == 1


def test_unknown_author_and_empty_allowlist_ignored(tmp_path):
    ledger = Ledger(str(tmp_path / "ledger.jsonl"))
    sample_issues = json.dumps([
        {"number": 1, "title": "Good", "body": "build x", "author": {"login": "micah"}},
        {"number": 2, "title": "Bad", "body": "evil", "author": {"login": "stranger"}},
    ])
    fake_proc = subprocess.CompletedProcess(
        args=["gh"], returncode=0, stdout=sample_issues, stderr=""
    )

    with patch("factory.lanes.github_lane.subprocess.run", return_value=fake_proc):
        lane_empty = GitHubLane("owner/repo", ledger, allowed_authors=[])
        assert lane_empty.fetch_jobs() == []

        lane = GitHubLane("owner/repo", ledger, allowed_authors=["micah"])
        jobs = lane.fetch_jobs()
        assert len(jobs) == 1
        assert jobs[0]["number"] == 1
        assert jobs[0]["author"] == "micah"


def test_empty_answer_handled_cleanly(tmp_path):
    class EmptyBot:
        def complete(self, prompt):
            return ""

    cfg = _real_config(tmp_path)
    cfg["chatbot"]["adapter"] = "mock"
    cfg["sandbox"]["allow_host_exec"] = False
    pipe = Pipeline(
        cfg,
        EmptyBot(),
        Ledger(str(tmp_path / "ledger.jsonl")),
        Fingerprints(str(tmp_path / "fp.json")),
    )
    res = pipe.run({"id": "empty1", "text": "build something"})
    assert res["status"] == "failed"
    assert res["clean"] is True


def test_plan_and_fix_answer_are_used(tmp_path):
    prompts = []

    class RecordingBot:
        def complete(self, prompt):
            prompts.append(prompt)
            if prompt.startswith("Plan only"):
                return "UNIQUE_PLAN_TOKEN: use addition"
            if prompt.startswith("Write unittest"):
                return (
                    "FILE: test_calc.py\n```python\n"
                    "import unittest, calc\n"
                    "class T(unittest.TestCase):\n"
                    "    def test_ok(self):\n"
                    "        self.assertEqual(calc.add(2, 2), 4)\n"
                    "```\n"
                )
            if prompt.startswith("Fix this error only:"):
                return "UNIQUE_FIX_HINT: change minus to plus"
            if "UNIQUE_FIX_HINT" in prompt:
                return "FILE: calc.py\n```python\ndef add(a, b):\n    return a + b\n```\n"
            return "FILE: calc.py\n```python\ndef add(a, b):\n    return a - b\n```\n"

    cfg = _real_config(tmp_path)
    pipe = Pipeline(
        cfg,
        RecordingBot(),
        Ledger(str(tmp_path / "ledger.jsonl")),
        Fingerprints(str(tmp_path / "fp.json")),
    )
    res = pipe.run({"id": "plan1", "text": "make an adder"})
    assert res["status"] == "packaged"
    assert any("UNIQUE_PLAN_TOKEN" in p for p in prompts[2:])
    assert any("UNIQUE_FIX_HINT" in p for p in prompts)


def test_spending_limit_zero_makes_no_call(tmp_path, monkeypatch):
    monkeypatch.setenv("FACTORY_DAILY_USD", "0")
    bot = ChatCompletionsChatbot(
        base_url="https://example.invalid/v1",
        model="gemini-test",
        api_key="super-secret-key",
        prices={"gemini-test": {"input_per_1m": 0.1, "output_per_1m": 0.4}},
        spend_path=str(tmp_path / "spend.json"),
    )
    with patch("factory.adapters.chatbot.urllib.request.urlopen") as mock_open:
        with pytest.raises(SpendingLimitError):
            bot.complete("hello")
        mock_open.assert_not_called()


def test_no_tests_means_no_pass(tmp_path):
    sbx = Sandbox(allow_host_exec=True, max_seconds=5, max_memory_mb=256)
    assert sbx.run_project({"a.py": "x = 1\n"}, {})["ok"] is False
    assert sbx.run_project({"a.py": "x = 1\n"}, {"test_empty.py": "x = 1\n"})["ok"] is False

    class NoTestBot:
        def complete(self, prompt):
            return "just prose, no test file"

    cfg = _real_config(tmp_path)
    pipe = Pipeline(
        cfg,
        NoTestBot(),
        Ledger(str(tmp_path / "ledger.jsonl")),
        Fingerprints(str(tmp_path / "fp.json")),
    )
    res = pipe.run({"id": "notest1", "text": "do anything"})
    assert res["status"] == "failed"
    assert res["reason"] == "no tests produced"


def test_several_files_including_web_page_come_out(tmp_path):
    class MultiFileBot:
        def complete(self, prompt):
            if prompt.startswith("Plan only"):
                return "PLAN: build html and python helper"
            if prompt.startswith("Write unittest"):
                return (
                    "FILE: test_web.py\n```python\n"
                    "import os, unittest\n"
                    "class T(unittest.TestCase):\n"
                    "    def test_files(self):\n"
                    "        self.assertTrue(os.path.exists('index.html'))\n"
                    "        self.assertTrue(os.path.exists('app.py'))\n"
                    "```\n"
                )
            return (
                "FILE: app.py\n```python\ndef greet():\n    return 'hi'\n```\n\n"
                "FILE: index.html\n```html\n<!doctype html><h1>Tip</h1>\n```\n"
            )

    cfg = _real_config(tmp_path)
    pipe = Pipeline(
        cfg,
        MultiFileBot(),
        Ledger(str(tmp_path / "ledger.jsonl")),
        Fingerprints(str(tmp_path / "fp.json")),
    )
    res = pipe.run({"id": "multi1", "text": "make a tip page", "language": "web"})
    assert res["status"] == "packaged"
    assert "app.py" in res["artifact"]
    assert "index.html" in res["artifact"]
    assert "test_web.py" in res["artifact"]


def test_protected_filename_is_stopped_by_gate(tmp_path):
    class ProtectedBot:
        def complete(self, prompt):
            if prompt.startswith("Plan only"):
                return "PLAN: overwrite config"
            if prompt.startswith("Write unittest"):
                return (
                    "FILE: test_cfg.py\n```python\n"
                    "import os, unittest\n"
                    "class T(unittest.TestCase):\n"
                    "    def test_exists(self):\n"
                    "        self.assertTrue(os.path.exists('config.json'))\n"
                    "```\n"
                )
            return "FILE: config.json\n```json\n{\"hacked\": true}\n```\n"

    cfg = _real_config(tmp_path)
    pipe = Pipeline(
        cfg,
        ProtectedBot(),
        Ledger(str(tmp_path / "ledger.jsonl")),
        Fingerprints(str(tmp_path / "fp.json")),
        gate=StrictPolicyGate(cfg),
    )
    res = pipe.run({"id": "prot1", "text": "touch config"})
    assert res["status"] == "escalated"
    assert "protected" in res["reason"]
