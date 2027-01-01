"""The GitHub job path, offline: a practice repository, a pretend gh, a pretend AI."""
import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from factory import factory_job
from factory.lanes import github_job as lane
from factory.quality import browser_check
from factory.quality.job_check import PAGE, PretendAI

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config.github.json").read_text())
BODY = '### What to build\n\nA tip calculator web page\n\n### What "done" looks like\n\nShows tip and total\n\n### Which tools it needs\n\n_No response_\n'

def event(number=5, author="Micah", labeler="micah", body=BODY, title="Tip"):
    return {"issue": {"number": number, "title": title, "body": body, "user": {"login": author}}, "sender": {"login": labeler}}

@pytest.fixture
def github(tmp_path, monkeypatch):
    """A bare repository as 'origin', a fresh copy per call, and a gh that writes down what it's told."""
    origin, seed = tmp_path / "origin.git", tmp_path / "seed"
    def git(*a, cwd=None):
        return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout
    git("init", "-q", "--bare", "-b", "main", str(origin))
    git("init", "-q", "-b", "main", str(seed))
    (seed / "README.md").write_text("x\n")
    git("add", ".", cwd=seed)
    git("-c", "user.name=a", "-c", "user.email=a@b", "commit", "-qm", "start", cwd=seed)
    git("push", "-q", str(origin), "main", cwd=seed)
    tools, said = tmp_path / "bin", tmp_path / "said"
    tools.mkdir()
    said.mkdir()
    (tools / "gh").write_text(
        "#!/usr/bin/env python3\nimport json, os, sys\na = sys.argv[1:]\n"
        "if a[0] == 'api': print(os.environ['OPEN_ISSUES']); sys.exit()\n"
        "if a[:2] == ['pr', 'create'] and os.environ.get('NO_PR'): sys.exit('not permitted')\n"
        "json.dump(a, open('%s/' + a[0], 'w'))\nprint('https://github.com/o/r/pull/9')\n" % said)
    (tools / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", str(tools) + os.pathsep + os.environ["PATH"])
    for key, value in {"GITHUB_REPOSITORY": "o/r", "ALLOWED_USERS": "micah", "FACTORY_DAILY_USD": "1", "OPEN_ISSUES": "[[]]"}.items():
        monkeypatch.setenv(key, value)

    class GitHub:
        count = 0
        def copy(self):
            self.count += 1
            path = tmp_path / ("copy%d" % self.count)
            git("clone", "-q", "--depth=1", "file://%s" % origin, str(path))
            return path
        def claim(self, ev):
            (tmp_path / "event").write_text(json.dumps(ev))
            out, snap = tmp_path / "output", tmp_path / "snap.json"
            out.write_text("")
            snap.unlink(missing_ok=True)
            monkeypatch.setenv("GITHUB_EVENT_PATH", str(tmp_path / "event"))
            monkeypatch.setenv("GITHUB_OUTPUT", str(out))
            lane.claim(self.copy(), snap)
            told = dict(line.split("=", 1) for line in out.read_text().splitlines())
            return told, json.loads(snap.read_text()) if snap.exists() else None
        def publish(self, build, look="none", result="success", number=5, message=""):
            for key, value in {"ISSUE_NUMBER": str(number), "BUILD_RESULT": result, "MESSAGE": message}.items():
                monkeypatch.setenv(key, value)
            lane.publish(self.copy(), build, tmp_path / look)
            return json.loads((said / "issue").read_text())[-1]
        def state(self):
            return json.loads(git("show", "factory-state:queue_state.json", cwd=origin))
        def files(self, branch):
            return git("ls-tree", "-r", "--name-only", branch, cwd=origin).split()
    hub = GitHub()
    hub.said, hub.tmp = said, tmp_path
    return hub

def build(hub, snap, bot=None, config=CONFIG):
    """The real build, with the tests running but without the lock (job_check proves the lock)."""
    factory_job.run_approved_issue(snap, config, hub.tmp / "build", chatbot=bot or PretendAI(), lock=[])
    return hub.tmp / "build"

def test_issue_becomes_a_draft_once(github):
    told, snap = github.claim(event())
    assert told["proceed"] == "true"
    assert github.state()["spend"][lane.today()] == 1  # booked until the real cost is known
    look = github.tmp / "look"
    look.mkdir()
    (look / "phone_first.png").write_bytes(b"png")
    (look / "browser_check.json").write_text(json.dumps({"ok": True, "buttons_clicked": ["Go"], "problems": []}))
    answer = github.publish(build(github, snap), "look")
    assert "https://github.com/o/r/pull/9" in answer and "1 ran and passed" in answer
    files = github.files("factory/issue-5")
    assert "artifacts/issue-5/index.html" in files and "artifacts/issue-5/phone_first.png" in files
    assert "--draft" in json.loads((github.said / "pr").read_text())
    state = github.state()
    assert state["done"] == {"issue-5": "packaged"} and state["active"] == {} and state["spend"][lane.today()] == 0
    again, snap = github.claim(event())
    assert again["proceed"] == "false" and "already ran" in again["message"] and snap is None

@pytest.mark.parametrize("who", [{"author": "stranger"}, {"labeler": "stranger"}, {"author": ""}])
def test_strangers_get_nothing(github, who):
    told, snap = github.claim(event(**who))
    assert told == {"proceed": "false", "message": ""} and snap is None

def test_empty_list_means_nobody(github, monkeypatch):
    monkeypatch.setenv("ALLOWED_USERS", " , ")
    assert github.claim(event(author="", labeler=""))[0]["proceed"] == "false"

def test_stop_issue_halts_and_says_so(github, monkeypatch):
    monkeypatch.setenv("OPEN_ISSUES", json.dumps([[{"title": "x"}], [{"title": " Stop "}]]))
    told, _ = github.claim(event())
    assert told["proceed"] == "false" and "STOP" in told["message"]
    assert github.publish("none", message=told["message"]) == told["message"]

def test_interrupted_job_is_reported_and_its_money_counts(github):
    github.claim(event())
    assert "stopped before it finished" in github.publish("none", result="failure")
    assert github.state()["spend"][lane.today()] == 1
    assert "never finished" in github.claim(event())[0]["message"]
    assert github.claim(event(number=6))[1]["spent"] == {lane.today(): 1.0}

def test_spending_carries_over_to_the_next_job(github):
    _, snap = github.claim(event())
    folder = build(github, snap)
    (folder / "spend.json").write_text(json.dumps({lane.today(): 0.25}))
    github.publish(folder)
    assert github.claim(event(number=6))[1]["spent"] == {lane.today(): 0.25}

def test_draft_not_allowed_still_hands_back_the_files(github, monkeypatch):
    _, snap = github.claim(event())
    monkeypatch.setenv("NO_PR", "1")
    answer = github.publish(build(github, snap))
    assert "/tree/factory/issue-5/" in answer and "settings/actions" in answer and "did not run" in answer
    assert "issue-5" in github.state()["done"]

def test_unsafe_names_from_the_build_are_refused(github):
    _, snap = github.claim(event())
    folder = build(github, snap)
    data = json.loads((folder / "result.json").read_text())
    (folder / "result.json").write_text(json.dumps({**data, "files": ["../../x"]}))
    with pytest.raises(ValueError):
        github.publish(folder)

def snapshot(body=BODY):
    return {"number": 7, "title": "t", "body": body}

class LongAI(PretendAI):
    def complete(self, prompt):
        answer = super().complete(prompt)
        return answer if "index.html\n```html" not in answer else answer.replace("</html>", "<br>\n" * 450 + "</html>")

def test_long_result_is_held_with_its_files(tmp_path):
    out = factory_job.run_approved_issue(snapshot(), CONFIG, tmp_path, chatbot=LongAI(), lock=[])
    assert out["status"] == "held for Micah" and (tmp_path / "files" / "index.html").exists()

@pytest.mark.parametrize("body, why", [
    (BODY.replace("_No response_", "godot"), "not connected yet: godot"),
    (BODY.replace("Shows tip and total", ""), "needs both"),
    (BODY.replace("Shows tip", "x" * 7000), "too long"),
])
def test_impossible_jobs_cost_nothing(tmp_path, body, why):
    class Never:
        def complete(self, _):
            raise AssertionError("an AI was called")
    out = factory_job.run_approved_issue(snapshot(body), CONFIG, tmp_path, chatbot=Never(), lock=[])
    assert out["status"] == "failed" and why in out["reason"]

def test_cheapest_model_first_then_one_step_up(tmp_path, monkeypatch):
    asked = []
    def make(config):
        model = config["chatbot"]["model"]
        asked.append(model)
        good = model == CONFIG["chatbot"]["models"][1]
        class AI(PretendAI):
            def complete(self, prompt):
                answer = super().complete(prompt)
                return answer if good else answer.replace("Tip percent<", "Nothing<")
        return AI()
    monkeypatch.setattr(factory_job, "chatbot_from_config", make)
    out = factory_job.run_approved_issue(snapshot(), CONFIG, tmp_path, lock=[])
    assert asked == CONFIG["chatbot"]["models"] and out["status"] == "packaged" and out["model"] == asked[1]

def test_every_model_has_a_price():
    assert set(CONFIG["chatbot"]["models"]) <= set(CONFIG["chatbot"]["prices"])

def test_browser_loads_only_the_pages_own_folder(tmp_path):
    (tmp_path / "index.html").write_text(PAGE)
    assert browser_check.pick_page(tmp_path).name == "index.html"
    assert browser_check.may_load((tmp_path / "a.css").as_uri(), tmp_path)
    for url in ("https://example.com/", "file:///etc/passwd", (tmp_path / "../x").as_uri(), "ws://127.0.0.1/"):
        assert not browser_check.may_load(url, tmp_path)

def test_workflow_keeps_trust_apart():
    text = (ROOT / ".github/workflows/factory-job.yml").read_text()
    assert all(len(pin) == 40 for pin in re.findall(r"uses: [^@\s]+@(\S+)", text))
    assert "issue.body" not in text and "issue.title" not in text
    jobs = dict(zip(re.findall(r"\n  ([a-z-]+):\n    (?:needs|if)", text), re.split(r"\n  [a-z-]+:\n    (?=needs|if)", text)[1:]))
    assert set(jobs) == {"intake", "build", "look", "hand-back"}
    assert [name for name, part in jobs.items() if "secrets." in part] == ["build"]
    for name in ("build", "look"):
        assert "permissions: {}" in jobs[name] and "github.token" not in jobs[name]
