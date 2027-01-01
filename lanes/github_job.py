"""The two ends of a GitHub job: take it in, hand it back. Never runs generated code.

  claim    checks who asked, looks for STOP, writes the job down, books the day's money
  publish  opens the draft, corrects the money, answers the issue

The record lives on the branch `factory-state`. GitHub runs one job at a time.
Needs git and gh. Run from the folder that holds factory/: python3 -m factory.lanes.github_job claim
"""

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BRANCH = "factory-state"
NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,100}\Z")
WHO = ["-c", "user.name=factory-bot", "-c", "user.email=factory-bot@users.noreply.github.com"]


def run(*cmd, cwd=None, check=True):
    done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and done.returncode:
        raise RuntimeError("%s failed: %s" % (" ".join(cmd[:3]), done.stderr.strip()[-300:]))
    return done


def money(value) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return number if math.isfinite(number) and number > 0 else 0.0


def today() -> str:
    return time.strftime("%Y-%m-%d", time.gmtime())


class State:
    """queue_state.json on its own branch. Saved by a commit, so every change can be seen."""

    def __init__(self, repo_dir):
        self.repo = str(repo_dir)
        self.dir = Path(tempfile.mkdtemp(prefix="factory-state-")) / "tree"
        found = run("git", "ls-remote", "--exit-code", "--heads", "origin", BRANCH, cwd=self.repo, check=False)
        if found.returncode == 0:
            run("git", "fetch", "--depth=1", "origin", BRANCH, cwd=self.repo)
            run("git", "worktree", "add", "--detach", str(self.dir), "FETCH_HEAD", cwd=self.repo)
        elif found.returncode == 2:  # git's own answer for "no such branch"
            run("git", "worktree", "add", "--orphan", "-b", BRANCH + "-new", str(self.dir), cwd=self.repo)
        else:
            raise RuntimeError("the queue record can't be reached")
        self.file = self.dir / "queue_state.json"
        # A damaged record raises here, so nothing is started on a guess.
        self.data = json.loads(self.file.read_text(encoding="utf-8")) if self.file.exists() else {}
        for part in ("active", "done", "spend"):
            if not isinstance(self.data.setdefault(part, {}), dict):
                raise ValueError("damaged queue record")

    def save(self, message):
        self.file.write_text(json.dumps(self.data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        run("git", "add", "queue_state.json", cwd=self.dir)
        run("git", *WHO, "commit", "--allow-empty", "-m", message, cwd=self.dir)
        run("git", "push", "origin", "HEAD:refs/heads/" + BRANCH, cwd=self.dir)


def decide(event, allowed, state, stop_open, limit):
    """Returns (proceed, message for the issue, snapshot). Changes state when it proceeds."""
    issue, sender = event.get("issue") or {}, event.get("sender") or {}
    author = str((issue.get("user") or {}).get("login", ""))
    labeler = str(sender.get("login", ""))
    names = {n.strip().casefold() for n in (allowed or "").split(",") if n.strip()}
    if author.casefold() not in names or labeler.casefold() not in names:
        return False, "", None  # strangers get no answer and cost nothing
    if stop_open:
        return False, "Not started: there is an open issue called STOP. Close it, then open a new job.", None
    key = "issue-%d" % issue["number"]
    if key in state["done"]:
        return False, "This job already ran (%s). To run it again, open a new job." % state["done"][key], None
    if key in state["active"]:
        return False, "This job started before and never finished. It isn't repeated by itself. Open a new job to try again.", None
    day = today()
    before = money(state["spend"].get(day))
    booked = max(before, money(limit))
    state["active"][key] = {"author": author, "approved_by": labeler, "day": day, "spent_before": before}
    state["spend"][day] = booked  # if this run dies, the day counts as fully spent
    return True, "", {
        "number": issue["number"], "title": str(issue.get("title") or ""),
        "body": str(issue.get("body") or ""), "spent": {day: before} if before else {},
    }


def settle(state, key, outcome, spend):
    """Close the job. With a spending record, the booking becomes the real amount."""
    job = state["active"].get(key, {})
    if spend is None:
        state["active"].setdefault(key, {})["interrupted"] = True
        return
    day = job.get("day")
    if day:
        state["spend"][day] = max(money(job.get("spent_before")), money(spend.get(day)))
    for other, amount in spend.items():
        if other != day and re.fullmatch(r"\d{4}-\d\d-\d\d", str(other)):
            state["spend"][other] = money(state["spend"].get(other)) + money(amount)
    state["active"].pop(key, None)
    state["done"][key] = outcome


def claim(repo_dir, out_file):
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    repo = os.environ["GITHUB_REPOSITORY"]
    pages = run("gh", "api", "--paginate", "--slurp", "repos/%s/issues?state=open&per_page=100" % repo).stdout
    stop = any("pull_request" not in i and str(i.get("title", "")).strip().casefold() == "stop"
               for page in json.loads(pages) for i in page)
    state = State(repo_dir)
    ok, message, snapshot = decide(event, os.environ.get("ALLOWED_USERS"), state.data, stop,
                                   os.environ.get("FACTORY_DAILY_USD"))
    if ok:
        state.save("Start issue-%d" % snapshot["number"])
        Path(out_file).write_text(json.dumps(snapshot), encoding="utf-8")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as handle:
        handle.write("proceed=%s\nmessage=%s\n" % (str(ok).lower(), message))
    print("started" if ok else "not started: " + (message or "not approved"))


def read_json(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def describe(result, look):
    """What really ran, in plain words."""
    lines = ["Tests: %d ran and passed, locked away from the network." % int(result.get("tests_run") or 0)]
    if look is None:
        if any(str(n).endswith((".html", ".htm")) for n in result["files"]):
            lines.append("Phone-size look: **did not run**.")
    elif look.get("ok") is True:
        lines.append("Phone-size look: opened, %d button(s) pressed, no errors." % len(look.get("buttons_clicked", [])))
    else:
        problems = [str(p)[:200].replace("`", "'") for p in look.get("problems", [])][:5]
        lines.append("Phone-size look: **found problems**\n" + "\n".join("  - `%s`" % p for p in problems))
    lines.append("Independent review: not done.")
    lines.append("AI cost: US$%.4f (%s)." % (money(result.get("cost_usd")), str(result.get("model"))[:60]))
    return "\n".join("- " + line for line in lines)


def publish(repo_dir, build_dir, look_dir):
    repo, number = os.environ["GITHUB_REPOSITORY"], int(os.environ["ISSUE_NUMBER"])
    key, build = "issue-%d" % number, Path(build_dir)
    message = os.environ.get("MESSAGE", "")
    if not message:
        result, spend = read_json(build / "result.json"), read_json(build / "spend.json") or {}
        if os.environ.get("BUILD_RESULT") != "success" or result is None:
            outcome, spend = "interrupted", None
            message = ("The job stopped before it finished. It isn't repeated by itself, and today's AI limit "
                       "counts as used, because the real amount is unknown. Open a new job to try again.")
        elif result.get("files"):
            outcome = result["status"]
            message = hand_back(repo_dir, repo, number, build, Path(look_dir), result)
        else:
            outcome = "failed"
            message = "Nothing was handed back.\n\n- Why: %s\n- AI cost: US$%.4f" % (
                str(result.get("reason"))[:300], money(result.get("cost_usd")))
            if result.get("last_error"):
                message += "\n\nLast error:\n\n~~~\n%s\n~~~" % str(result["last_error"]).replace("~~~", "")
        state = State(repo_dir)
        settle(state.data, key, outcome, spend)
        state.save("%s: %s" % (key, outcome))
    run("gh", "issue", "comment", str(number), "-R", repo, "--body", message)
    print(message)


def hand_back(repo_dir, repo, number, build, look_dir, result):
    names = result["files"]
    if not all(isinstance(n, str) and NAME.fullmatch(n) for n in names):
        raise ValueError("unsafe file name from the build")
    branch, folder = "factory/issue-%d" % number, "artifacts/issue-%d" % number
    look = read_json(look_dir / "browser_check.json")
    target = Path(repo_dir) / folder
    target.mkdir(parents=True)
    pictures = [p for p in sorted(look_dir.glob("phone_*.png")) if NAME.fullmatch(p.name)] if look else []
    for source in [build / "files" / n for n in names] + pictures:
        if source.is_symlink() or not source.is_file():
            raise ValueError("unsafe file from the build")
        shutil.copyfile(source, target / source.name)
    run("git", "checkout", "-b", branch, cwd=repo_dir)
    run("git", "add", "--", folder, cwd=repo_dir)
    run("git", *WHO, "commit", "-m", "Result of job #%d" % number, cwd=repo_dir)
    run("git", "push", "origin", branch, cwd=repo_dir)
    web = "https://github.com/" + repo
    held = result["status"] != "packaged"
    body = "%sFor #%d.\n\n%s\n%s\n\nGitHub doesn't start its own checks on a draft like this until a person approves them.\n\n**Undo:** close this and delete the branch `%s`." % (
        "**Held for Micah:** longer than the size limit.\n\n" if held else "", number, describe(result, look),
        "".join("\n![%s](%s/raw/%s/%s/%s)" % (p.stem, web, branch, folder, p.name) for p in pictures), branch)
    title = ("Held for Micah: " if held else "Factory: ") + (str(result.get("title")) or "job")[:150]
    made = run("gh", "pr", "create", "-R", repo, "--draft", "--base", "main", "--head", branch,
               "--title", title, "--body", body, check=False)
    if made.returncode == 0:
        where = "The draft is ready: " + made.stdout.strip()
    else:
        where = ("The files are ready: %s/tree/%s/%s\n\nGitHub didn't let the Factory open the draft. To allow it, tick "
                 "**Allow GitHub Actions to create and approve pull requests** on %s/settings/actions" % (web, branch, folder, web))
    return where + "\n\n" + describe(result, look)


def main(argv):
    if len(argv) == 3 and argv[0] == "claim":
        claim(argv[1], argv[2])
    elif len(argv) == 4 and argv[0] == "publish":
        publish(*argv[1:])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
