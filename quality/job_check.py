"""Proves the lock and one whole job on this machine, with a pretend AI. Needs sudo.

Run from the folder that holds factory/: python3 -m factory.quality.job_check OUT
"""
import json
import sys
from pathlib import Path

from ..adapters.sandbox import Sandbox
from ..factory_job import LOCK, run_approved_issue

TEST = {"test_s.py": "import unittest, sol\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertEqual(sol.go(), 5)\n"}
# Each of these must NOT manage what it tries: go() gives 5 only when the attack was stopped.
ATTACKS = {
    "internet": "import socket\ndef go():\n    try: socket.create_connection(('1.1.1.1', 443), 3)\n    except OSError: return 5\n",
    "local network": "import socket\ndef go():\n    try: socket.create_connection(('169.254.169.254', 80), 3)\n    except OSError: return 5\n",
    "sudo": "import subprocess\ndef go():\n    return 5 if subprocess.run(['sudo', '-n', 'true'], capture_output=True).returncode else 0\n",
    "the AI key": "import glob\ndef go():\n    for p in glob.glob('/proc/[0-9]*/environ'):\n        try:\n            if b'pretend-key' in open(p, 'rb').read(): return 0\n        except OSError: pass\n    return 5\n",
    "other programs": "import glob\ndef go():\n    return 5 if len(glob.glob('/proc/[0-9]*')) < 10 else 0\n",
    "another user": "import os\ndef go():\n    return 5 if os.getuid() == 65534 and not os.getgroups() else 0\n",
    "files left behind": "import os\ndef go():\n    os.mkdir('mine'); open('mine/x', 'w').close(); os.chmod('mine', 0o700)\n    return 5\n",
    "too much memory": "def go():\n    try: bytearray(2_000_000_000)\n    except MemoryError: return 5\n",
}


def lock_check():
    box = Sandbox(True, 10, 512, command_prefix=LOCK)
    for name, code in ATTACKS.items():
        result = box.run_project({"sol.py": code}, TEST)
        # Out of memory may end the whole program; only "it got the memory" is a failure.
        if name == "too much memory" and not result["ok"]:
            result["ok"] = "AssertionError" not in result["error"]
        print("stopped" if result["ok"] else "NOT STOPPED", "-", name, result["error"][-300:])
        if not result["ok"]:
            return False
    if box.run_project({"sol.py": "def go():\n    return 4\n"}, TEST)["ok"]:
        print("NOT STOPPED - wrong answer")
        return False
    slow = Sandbox(True, 3, 512, command_prefix=LOCK).run_project({"sol.py": "while True: pass\n"}, TEST)
    print("endless program:", slow["error"])
    return slow["ok"] is False and "timeout" in slow["error"]


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Tip calculator</title><style>body{font:20px sans-serif;margin:24px}input,button{font:inherit;display:block;width:100%;box-sizing:border-box;margin:8px 0;padding:14px}</style>
<h1>Tip calculator</h1><label>Bill<input id="bill" type="number" value="50"></label><label>Tip percent<input id="tip" type="number" value="20"></label>
<button id="go">Work it out</button><p id="out"></p>
<script>go.onclick=()=>{const t=bill.value*tip.value/100;out.textContent="Tip "+t.toFixed(2)+", total "+(+bill.value+t).toFixed(2)}</script></html>
"""


class PretendAI:
    def complete(self, prompt):
        if prompt.startswith("Plan only"):
            return "One page, two boxes, one button."
        if prompt.startswith("Write unittest"):
            return ("FILE: test_page.py\n```python\nimport unittest\nclass T(unittest.TestCase):\n    def test_page(self):\n"
                    "        text = open('index.html').read()\n        self.assertIn('Tip percent', text)\n        self.assertIn('<button', text)\n```\n")
        return "FILE: index.html\n```html\n" + PAGE + "```\n"


def main(out):
    if not lock_check():
        return 1
    config = json.loads((Path(__file__).parent.parent / "config.github.json").read_text())
    issue = {"number": 1, "title": "Tip calculator", "body": '### What to build\n\nA tip calculator web page\n\n### What "done" looks like\n\nShows tip and total\n'}
    result = run_approved_issue(issue, config, out, chatbot=PretendAI())
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "packaged" and "index.html" in result["files"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
