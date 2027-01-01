"""Run one approved GitHub issue through the Factory Pipeline and save the output.

Works from a copy of the issue made when it was approved, so later edits don't count.
Tests run behind a lock: a user with no rights, no network, no sudo.
A result over the size limit still hands back its files, marked "held for Micah".

Run from the folder that holds factory/: python3 -m factory.factory_job
"""

import argparse
import copy
import json
import re
import shutil
import sys
from pathlib import Path

from .adapters.chatbot import chatbot_from_config
from .adapters.storage import Fingerprints, Ledger
from .core.pipeline import Pipeline
from .core.strict_policy import StrictPolicyGate

MAX_TEXT = 6000
HELD = "held for Micah"
# Only what is really connected. Anything else is refused before an AI is paid.
TOOLS = {"browser", "playwright"}

LOCK = [
    "sudo", "-n", "timeout", "-s", "KILL", "{seconds}",
    "unshare", "--net", "--pid", "--fork", "--kill-child", "--mount-proc", "--",
    "setpriv", "--reuid=65534", "--regid=65534", "--clear-groups",
    "--no-new-privs", "--inh-caps=-all", "--bounding-set=-all",
]


class HoldingPolicyGate:
    """The strict gate, but a result that is only too long is kept for Micah to look at."""

    def __init__(self, config: dict):
        self._inner = StrictPolicyGate(config)
        self.held = False

    def decide(self, job, proof, diff_text, review):
        decision = self._inner.decide(job, proof, diff_text, review)
        if decision["action"] == "escalate" and decision["reason"] == "diff over budget":
            self.held = True
            return {"action": "auto_approve", "reason": "over the size limit, " + HELD, "review": review}
        return decision


def parse_issue_body(body: str) -> dict:
    """The sections of the GitHub form."""
    sections, current = {}, None
    for line in (body or "").splitlines():
        match = re.match(r"^###\s+(.+?)\s*$", line)
        if match:
            current = match.group(1).casefold()
            sections[current] = []
        elif current is not None:
            sections[current].append(line)

    def section(start):
        for key, lines in sections.items():
            if key.startswith(start):
                text = "\n".join(lines).strip()
                return "" if text == "_No response_" else text
        return ""

    tools = [t.strip().casefold() for t in re.split(r"[,\n]+", section("which tools"))]
    return {
        "what_to_build": section("what to build"),
        "done_when": section('what "done"'),
        "tools": [t for t in tools if t and t not in ("none", "no", "n/a", "-")],
    }


def is_web_job(text: str) -> bool:
    words = ("web page", "webpage", "website", "html", "web app", "button")
    return any(word in text.casefold() for word in words)


def refusal(parsed: dict) -> str:
    if not parsed["what_to_build"] or not parsed["done_when"]:
        return 'the form needs both "What to build" and what "done" looks like'
    if max(len(parsed["what_to_build"]), len(parsed["done_when"])) > MAX_TEXT:
        return "the job is too long: at most %d characters in each box" % MAX_TEXT
    missing = [t for t in parsed["tools"] if t not in TOOLS]
    if missing:
        return "not connected yet: " + ", ".join(missing)
    return ""


def run_approved_issue(snapshot: dict, config: dict, output_dir, chatbot=None, lock=LOCK) -> dict:
    out = Path(output_dir)
    files_dir = out / "files"
    shutil.rmtree(files_dir, ignore_errors=True)
    files_dir.mkdir(parents=True)

    config = copy.deepcopy(config)
    config.setdefault("sandbox", {}).update(allow_host_exec=True, command_prefix=list(lock))
    chat = config.setdefault("chatbot", {})
    chat["spend_path"] = str(out / "spend.json")
    if snapshot.get("spent"):
        (out / "spend.json").write_text(json.dumps(snapshot["spent"]), encoding="utf-8")

    parsed = parse_issue_body(snapshot.get("body", ""))
    job_id = "issue-%d" % snapshot["number"]
    job = {
        "id": job_id,
        "title": snapshot.get("title", ""),
        "text": parsed["what_to_build"],
        "done_when": parsed["done_when"],
        "language": "web" if is_web_job(parsed["what_to_build"] + parsed["done_when"]) else "python",
        "quality_profile": "real-tests",
        "origin": "github",
    }
    reason = refusal(parsed)
    result = {"id": job_id, "status": "failed", "reason": reason, "clean": True}
    cost, models = 0.0, [] if reason else list(chat.get("models") or [chat.get("model")])
    used = None
    # Cheapest first. Step up only when a model really failed the tests.
    for model in models:
        chat["model"] = used = model
        bot = chatbot if chatbot is not None else chatbot_from_config(config)
        gate = HoldingPolicyGate(config)
        pipeline = Pipeline(config, bot, Ledger(str(out / "ledger.jsonl")),
                            Fingerprints(str(out / "fingerprints.json")), gate=gate)
        before = float(getattr(bot, "total_cost_usd", 0.0))
        result = pipeline.run(dict(job))
        cost += float(getattr(bot, "total_cost_usd", 0.0)) - before
        if result["status"] == "packaged" and gate.held:
            result["status"] = HELD
        if result.get("reason") not in ("retry cap", "no tests produced"):
            break

    saved = []
    for name, content in sorted((result.get("artifact") or {}).items()):
        (files_dir / name).write_text(str(content), encoding="utf-8")
        saved.append(name)
    checks = result.get("proof", {}).get("checks", {})
    payload = {
        "title": job["title"],
        "status": result["status"],
        "reason": result.get("reason", ""),
        "model": used,
        "cost_usd": round(cost, 6),
        "files": saved,
        "tests_run": checks.get("tests_run", 0),
        "last_error": "" if saved else _last_error(out / "fingerprints.json"),
    }
    (out / "result.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def _last_error(path: Path) -> str:
    try:
        rows = list(json.loads(path.read_text(encoding="utf-8")).values())
        return str(rows[-1].get("error", ""))[-400:]
    except (OSError, ValueError, IndexError, AttributeError):
        return ""


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args(argv)
    payload = run_approved_issue(
        json.loads(Path(args.input).read_text(encoding="utf-8")),
        json.loads(Path(args.config).read_text(encoding="utf-8")),
        args.output_dir,
    )
    print(json.dumps({k: payload[k] for k in ("status", "reason", "model", "cost_usd", "files", "tests_run")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
