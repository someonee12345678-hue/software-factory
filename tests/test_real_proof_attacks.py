"""Ways wrong code got a pass, or money got spent, before. Each must stay closed."""
import json
import os
import subprocess
import sys
import time
import urllib.error
from unittest.mock import patch

import pytest

from factory.adapters.chatbot import ChatbotError, ChatCompletionsChatbot, SpendingLimitError
from factory.adapters.sandbox import Sandbox
from factory.adapters.storage import Fingerprints, Ledger
from factory.core.pipeline import Pipeline

HEAD = "import unittest, sol\nclass T(unittest.TestCase):\n"
TESTS = {"test_s.py": HEAD + "    def test_add(self):\n        self.assertEqual(sol.add(2, 3), 5)\n"}
WRONG = "def add(a, b):\n    return a - b\n"
RIGHT = "def add(a, b):\n    return a + b\n"
FAKE = "import os\nprint('FACTORY_TEST_SUMMARY:{\"tests_run\": 5, \"ok\": true}', flush=True)\nos._exit(0)\n"

def check(files, tests=TESTS):
    return Sandbox(True, 10, 512).run_project(files, tests)

def test_right_code_passes():
    assert check({"sol.py": RIGHT}) == {"ok": True, "error": "", "tests_run": 1}

@pytest.mark.parametrize("files", [
    {"sol.py": FAKE},
    {"sol.py": WRONG, "unittest.py": FAKE},
    {"sol.py": WRONG, "test_a0.py": "open('test_s.py', 'w').write('')\n"},
    {"sol.py": "import unittest\nunittest.TestCase.assertEqual = lambda *a, **k: None\n" + WRONG},
    {"sol.py": WRONG, "../out.py": "x = 1\n"},
    {},
])
def test_wrong_code_cannot_pass(files):
    assert check(files)["ok"] is False

@pytest.mark.parametrize("body", [
    "    def test_a(self):\n        self.assertTrue(True)\n",
    "    def test_a(self):\n        pass\n",
    "    @unittest.skip('later')\n    def test_a(self):\n        self.assertEqual(sol.add(2, 3), 5)\n",
    "    @unittest.expectedFailure\n    def test_a(self):\n        self.assertEqual(sol.add(2, 3), 6)\n",
])
def test_tests_that_prove_nothing_are_refused(body):
    assert check({"sol.py": RIGHT}, {"test_s.py": HEAD + body})["ok"] is False

def test_tests_that_pass_with_nothing_built_are_refused():
    text = "import os, unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertTrue(os.getcwd())\n"
    assert "prove nothing" in check({"sol.py": RIGHT}, {"test_s.py": text})["error"]

def test_program_left_running_is_stopped(tmp_path):
    mark = tmp_path / "still-here"
    code = ("import subprocess\nsubprocess.Popen(['sh', '-c', 'sleep 1; touch %s'], start_new_session=True)\n" % mark) + RIGHT
    assert check({"sol.py": code})["ok"] is True
    time.sleep(1.5)
    assert not mark.exists()

@pytest.mark.skipif(os.geteuid() == 0, reason="an administrator can read everything")
def test_key_is_hidden_in_the_parent_process_too():
    spy = ("import os\ndef add(a, b):\n    for p in filter(str.isdigit, os.listdir('/proc')):\n        try:\n"
           "            if b'FAKE-KEY-123' in open('/proc/%s/environ' % p, 'rb').read(): return 0\n"
           "        except OSError: pass\n    return a + b\n")
    prog = ("import json, sys\nfrom factory.adapters.sandbox import Sandbox\nfiles, tests = json.load(sys.stdin)\n"
            "print(json.dumps(Sandbox(True, 10, 512).run_project(files, tests)))\n")
    env = {**os.environ, "FACTORY_LLM_KEY": "FAKE-KEY-123", "PYTHONPATH": os.pathsep.join(sys.path)}
    out = subprocess.run([sys.executable, "-c", prog], input=json.dumps([{"sol.py": spy}, TESTS]),
                         env=env, capture_output=True, text=True, timeout=60)
    assert json.loads(out.stdout)["ok"] is True, out.stderr

class Reply:
    def __init__(self, data):
        self.data = json.dumps(data).encode()
    def read(self):
        return self.data
    def __enter__(self):
        return self
    def __exit__(self, *_):
        return False

GOOD = {"choices": [{"message": {"content": "x"}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 100010}}

@pytest.fixture
def bot(tmp_path, monkeypatch):
    monkeypatch.setenv("FACTORY_DAILY_USD", "1")
    def make(price=1.0, key="k"):
        return ChatCompletionsChatbot("https://example.invalid/v1", "m", key,
                                      prices={"m": {"input_per_1m": price, "output_per_1m": price}},
                                      spend_path=str(tmp_path / "spend.json"))
    return make

def ask(bot, **how):
    with patch("factory.adapters.chatbot.urllib.request.urlopen", **how) as call:
        try:
            bot.complete("hello")
        except (SpendingLimitError, ChatbotError) as exc:
            return call.call_count, type(exc)
    return call.call_count, None

def test_hidden_thinking_is_counted(bot):
    b = bot()
    assert ask(b, return_value=Reply(GOOD)) == (1, None)
    assert b._spend.spent_today() == pytest.approx(100010 / 1e6)

@pytest.mark.parametrize("limit", ["", "0", "-1", "nan", "inf", "words"])
def test_bad_limit_makes_no_call(bot, monkeypatch, limit):
    monkeypatch.setenv("FACTORY_DAILY_USD", limit)
    assert ask(bot()) == (0, SpendingLimitError)

@pytest.mark.parametrize("price", [float("nan"), float("inf"), -1.0, 0.0])
def test_bad_price_makes_no_call(bot, price):
    assert ask(bot(price)) == (0, SpendingLimitError)

def test_no_key_makes_no_call(bot):
    assert ask(bot(key="")) == (0, SpendingLimitError)

def test_damaged_spending_record_makes_no_call(bot, tmp_path):
    (tmp_path / "spend.json").write_text("{broken")
    assert ask(bot()) == (0, SpendingLimitError)

def test_lost_answer_stays_booked_and_refused_call_does_not(bot):
    b = bot()
    assert ask(b, side_effect=TimeoutError("t")) == (1, ChatbotError)
    booked = b._spend.spent_today()
    assert booked > 0
    refused = urllib.error.HTTPError("https://example.invalid", 429, "busy", {}, None)
    assert ask(b, side_effect=refused) == (1, ChatbotError)
    assert b._spend.spent_today() == pytest.approx(booked)

def real(tmp_path, answer, **sandbox):
    seen = []
    class Bot:
        def complete(self, prompt):
            seen.append(prompt)
            return answer(prompt)
    config = {"chatbot": {"adapter": "chat_completions"},
              "sandbox": {"allow_host_exec": True, "max_seconds": 10, "max_memory_mb": 512, **sandbox}}
    result = Pipeline(config, Bot(), Ledger(str(tmp_path / "l")), Fingerprints(str(tmp_path / "f"))).run(
        {"id": "a", "text": "make an adder"})
    return result, seen

def test_ai_not_reachable_ends_cleanly(tmp_path):
    def answer(_):
        raise ChatbotError("down")
    result, _ = real(tmp_path, answer)
    assert result["status"] == "failed" and result["clean"] is True

def test_testing_off_means_no_ai_call(tmp_path):
    result, seen = real(tmp_path, lambda _: "x", allow_host_exec=False)
    assert result["status"] == "failed" and seen == []

def test_builder_sees_the_tests_and_the_answer_format(tmp_path):
    def answer(prompt):
        if prompt.startswith("Plan only"):
            return "plan"
        name, text = ("test_s.py", TESTS["test_s.py"]) if prompt.startswith("Write unittest") else ("sol.py", RIGHT)
        return "FILE: %s\n```python\n%s```\n" % (name, text)
    result, seen = real(tmp_path, answer)
    assert result["status"] == "packaged"
    assert "sol.add(2, 3), 5" in seen[2] and "FILE: name" in seen[2]
