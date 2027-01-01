"""One program that owns a job from start to finish.

intake -> plan -> (tests in real mode) -> generate -> deterministic checks
-> model escalation on real errors (capped retries, fingerprint-aware)
-> proof -> polish -> policy gate (auto-approve/escalate) -> packaged artifact.

An unverified change can never reach the artifact: the gate check precedes
the artifact write. A job exceeding its budget terminates cleanly, never
hangs.
"""

import re
import time

from ..adapters.chatbot import ChatbotError, SpendingLimitError
from ..adapters.sandbox import Sandbox
from ..adapters.savings import MeteredChatbot, SavingsMeter
from .best_of_n import BestOfN
from .gates import PolicyGate


_FILE_BLOCK_RE = re.compile(
    r"(?:^|\n)FILE:\s*([^\n]+?)\s*\n```[^\n]*\n(.*?)```",
    re.DOTALL,
)


FILE_FORMAT = (
    "Answer with whole files only. Before each file write a line 'FILE: name', "
    "then one fenced code block. Plain names, no folders. Python standard library only."
)


class BudgetExceeded(Exception):
    pass


def _is_plain_filename(name: str) -> bool:
    if not isinstance(name, str) or not name:
        return False
    if "/" in name or "\\" in name or "\x00" in name:
        return False
    if name in (".", "..") or ".." in name:
        return False
    return True


class Pipeline:
    def __init__(
        self,
        config: dict,
        chatbot,
        ledger,
        fingerprints,
        gate=None,
    ):
        self._config = config
        self._raw_chatbot = chatbot
        self._meter = SavingsMeter(ledger)
        self._chatbot = MeteredChatbot(chatbot, self._meter)
        self._ledger = ledger
        self._fingerprints = fingerprints
        self._gate = gate or PolicyGate(config)
        pipe = config.get("pipeline", {})
        self._max_retries = pipe.get("max_retries", 3)
        self._max_seconds = pipe.get("max_seconds", 300)
        self._best_of_n_default = pipe.get("best_of_n", 1)
        sbx = config.get("sandbox", {})
        self._sandbox = Sandbox(
            sbx.get("allow_host_exec", False),
            sbx.get("max_seconds", 59),
            sbx.get("max_memory_mb", 256),
            command_prefix=sbx.get("command_prefix"),
        )
        self._best_of_n = BestOfN(
            chatbot,
            self._sandbox,
            fingerprints,
        )
        self._best_of_n_winner = None

    def _is_mock_mode(self) -> bool:
        adapter = self._config.get("chatbot", {}).get("adapter", "mock")
        allow_exec = self._config.get("sandbox", {}).get("allow_host_exec", False)
        return adapter == "mock" and not allow_exec

    def _current_cost(self) -> float:
        return float(getattr(self._raw_chatbot, "total_cost_usd", 0.0) or 0.0)

    def _call_ai(self, prompt: str) -> str:
        reply = self._chatbot.complete(prompt)
        if reply is None:
            return ""
        return str(reply)

    def run(self, job: dict) -> dict:
        try:
            return self._run(job)
        except ChatbotError as exc:
            self._ledger.record(job["id"], "failed", "AI not reachable: " + str(exc)[:100])
            return {"id": job["id"], "status": "failed", "reason": "AI not reachable", "clean": True}

    def _run(self, job: dict) -> dict:
        lang = job.get("language", "python")
        allowed_langs = ("python",) if self._is_mock_mode() else ("python", "web", "html")
        if lang not in allowed_langs or job.get("quality_profile") not in (
            None,
            "python-mock",
            "real-tests",
        ):
            self._ledger.record(
                job["id"],
                "failed",
                "requested quality profile is not connected",
            )
            return {
                "id": job["id"],
                "status": "failed",
                "reason": "quality profile NOT CHECKED",
                "clean": True,
            }

        if not self._is_mock_mode() and not self._config.get("sandbox", {}).get("allow_host_exec", False):
            self._ledger.record(job["id"], "failed", "real testing is off, so no AI was called")
            return {"id": job["id"], "status": "failed", "reason": "real testing is off", "clean": True}

        started = time.time()
        cost_before = self._current_cost()
        self._best_of_n_winner = None
        self._meter.current_job = job["id"]
        self._ledger.record(
            job["id"],
            "queued",
            "entered the gate",
        )

        try:
            plan = self._call_ai("Plan only, no code: " + job["text"])
        except SpendingLimitError as exc:
            self._ledger.record(job["id"], "spending-limit", str(exc)[:120])
            return {
                "id": job["id"],
                "status": "failed",
                "reason": str(exc),
                "clean": True,
            }

        plan_line = plan.splitlines()[0][:80] if plan.strip() else "(empty plan)"
        self._ledger.record(job["id"], "planned", plan_line)

        mock_mode = self._is_mock_mode()
        test_files = {}
        if not mock_mode:
            done_when = job.get("done_when") or job["text"]
            try:
                test_reply = self._call_ai(
                    "Write unittest test files, named test_*.py, that verify every "
                    "requirement below. Do not write the solution. Import it, or open "
                    "its files from the current folder. Each test must fail when the "
                    "answer is wrong. " + FILE_FORMAT + "\n\n"
                    f"Requirements:\n{done_when}\n\nPlan:\n{plan}"
                )
            except SpendingLimitError as exc:
                self._ledger.record(job["id"], "spending-limit", str(exc)[:120])
                return {
                    "id": job["id"],
                    "status": "failed",
                    "reason": str(exc),
                    "clean": True,
                }
            # Plain talk isn't a test file.
            parsed_tests = (
                self._extract_files(test_reply, default_name="test_solution.py")
                if "```" in test_reply else {}
            )
            test_files = {
                k: v
                for k, v in parsed_tests.items()
                if _is_plain_filename(k) and k.startswith("test_") and k.endswith(".py")
            }
            if not test_files:
                self._ledger.record(job["id"], "failed", "no tests produced")
                return {
                    "id": job["id"],
                    "status": "failed",
                    "reason": "no tests produced",
                    "clean": True,
                }

        attempt = 0
        n = 1
        fix_hint = ""
        files = {}
        checks = {"ok": False, "error": ""}

        while True:
            if time.time() - started > self._max_seconds:
                self._ledger.record(
                    job["id"],
                    "failed",
                    "time budget exceeded",
                )
                return {
                    "id": job["id"],
                    "status": "failed",
                    "reason": "time budget",
                    "clean": True,
                }

            attempt += 1
            prompt_parts = [job["text"]]
            if plan.strip():
                prompt_parts.append("Plan:\n" + plan.strip())
            if test_files:
                prompt_parts.append(
                    "Tests to satisfy (do not modify or return these test files):\n"
                    + "\n".join("FILE: %s\n%s" % item for item in sorted(test_files.items()))
                )
                prompt_parts.append(FILE_FORMAT)
            if attempt > 1:
                fp_key = self._last_fingerprint(job["id"])
                prior = self._fingerprints.seen(fp_key)
                prompt_parts.append(
                    "Previous failure fingerprint: "
                    + fp_key
                    + " error: "
                    + prior.get("error", "")
                    + " prior fix: "
                    + prior.get("fix", "")
                )
                if fix_hint.strip():
                    prompt_parts.append("Suggested fix to apply:\n" + fix_hint.strip())

            prompt = "\n\n".join(prompt_parts)

            raw_n = (
                job.get("best_of_n")
                if job.get("best_of_n") is not None
                else self._best_of_n_default
            )
            try:
                n = int(raw_n)
            except (TypeError, ValueError):
                n = 1
            n = min(max(n, 1), 4)

            if mock_mode and attempt == 1 and n != 1:
                winner = self._best_of_n.run(prompt, n=n)
                files = {"code.py": winner["code"]}
                checks = {
                    "ok": winner["ok"],
                    "error": winner["error"],
                }
                self._best_of_n_winner = winner
            else:
                try:
                    reply = self._call_ai(prompt)
                except SpendingLimitError as exc:
                    self._ledger.record(job["id"], "spending-limit", str(exc)[:120])
                    return {
                        "id": job["id"],
                        "status": "failed",
                        "reason": str(exc),
                        "clean": True,
                    }

                if not reply.strip():
                    self._ledger.record(
                        job["id"],
                        "empty-reply",
                        "attempt=%d" % attempt,
                    )
                    checks = {"ok": False, "error": "empty AI reply"}
                    files = {}
                else:
                    files = self._extract_files(reply, default_name="code.py")
                    if mock_mode:
                        code_text = files.get("code.py") or next(iter(files.values()), "")
                        checks = self._sandbox.run_checks(code_text)
                    else:
                        # Code request may not overwrite generated test files.
                        code_files = {
                            k: v for k, v in files.items() if k not in test_files
                        }
                        invalid = [k for k in code_files if not _is_plain_filename(k)]
                        if invalid:
                            checks = {
                                "ok": False,
                                "error": "invalid filenames: " + ", ".join(invalid),
                                "tests_run": 0,
                            }
                        else:
                            checks = self._sandbox.run_project(code_files, test_files)
                            files = code_files

            if checks["ok"]:
                self._ledger.record(
                    job["id"],
                    "proof-green",
                    "attempt %d" % attempt,
                )
                break

            first_code = next(iter(files.values()), "")
            fingerprint = self._fingerprints.key(
                checks["error"],
                job["text"][:60],
            )
            self._fingerprints.record(
                fingerprint,
                checks["error"],
                first_code[:120],
            )
            self._ledger.record(
                job["id"],
                "attempt-failed",
                "fp=%s attempt=%d" % (fingerprint, attempt),
            )

            if attempt >= self._max_retries:
                self._ledger.record(
                    job["id"],
                    "failed",
                    "retry cap %d reached" % self._max_retries,
                )
                return {
                    "id": job["id"],
                    "status": "failed",
                    "reason": "retry cap",
                    "clean": True,
                }

            try:
                fix_hint = self._call_ai(
                    "Fix this error only: " + checks["error"][:300]
                    + ("" if mock_mode else "\n\nThe code now:\n" + "\n".join(
                        "FILE: %s\n%s" % item for item in sorted(files.items())))
                )
            except SpendingLimitError as exc:
                self._ledger.record(job["id"], "spending-limit", str(exc)[:120])
                return {
                    "id": job["id"],
                    "status": "failed",
                    "reason": str(exc),
                    "clean": True,
                }

        all_files = dict(files)
        for name, content in test_files.items():
            all_files.setdefault(name, content)

        polished = self._polish(job, all_files, plan)
        job["_changed_paths"] = sorted(polished["artifact"].keys())

        proof = {
            "ok": True,
            "checks": checks,
            "scope": "mock-static" if mock_mode else "real-tests",
            "review": {
                "reviewer": None,
                "verdict": "NOT CHECKED",
                "kept": True,
            },
        }
        decision = self._gate.decide(
            job,
            proof,
            polished["diff"],
            proof["review"],
        )
        self._ledger.record(
            job["id"],
            "gate-" + decision["action"],
            decision["reason"],
        )
        if decision["action"] != "auto_approve":
            return {
                "id": job["id"],
                "status": "escalated",
                "reason": decision["reason"],
                "review": decision["review"],
            }

        job_cost = max(0.0, self._current_cost() - cost_before)
        summary = (
            f"Built {len(all_files)} file(s): {', '.join(sorted(all_files))}. "
            f"Tests run: {checks.get('tests_run', 'n/a')}."
        )
        artifact = {
            "id": job["id"],
            "status": "packaged",
            "artifact": polished["artifact"],
            "proof": proof,
            "summary": summary,
            "cost_usd": round(job_cost, 6),
            "rollback_plan": {
                "previous": None,
                "restore": "reinstall previous artifact",
            },
            "previous": None,
            "built_at": time.strftime(
                "%Y-%m-%dT%H:%M:%SZ",
                time.gmtime(),
            ),
        }
        if self._best_of_n_winner is not None:
            artifact["best_of_n"] = {
                "n": n,
                "winner": self._best_of_n_winner["n"],
            }
        self._ledger.record(
            job["id"],
            "packaged",
            polished["artifact"],
        )
        return artifact

    def _polish(
        self,
        job: dict,
        files: dict,
        plan: str,
    ) -> dict:
        """Polish stage: docs refresh, changelog, version metadata, final
        pass - all subject to the same proof gates.
        """
        changelog = "## Changes\n- %s\n" % job["text"][:60]
        metadata = {
            "job": job["id"],
            "version": 1,
            "plan": plan[:80],
        }
        artifact = dict(files)
        artifact.setdefault("CHANGELOG.md", changelog)
        artifact.setdefault("metadata.json", str(metadata))
        diff_parts = []
        for name in sorted(files):
            diff_parts.append(files[name])
        diff_parts.append(changelog)
        diff = "\n".join(diff_parts)
        return {"artifact": artifact, "diff": diff}

    def _last_fingerprint(self, job_id: str) -> str:
        entries = getattr(self._ledger, "entries", None)
        if callable(entries):
            for entry in reversed(entries(job_id)):
                detail = entry.get("detail", "")
                if "fp=" in detail:
                    return detail.split("fp=", 1)[1].split(" ", 1)[0]
        states = self._ledger.states(job_id)
        for line in reversed(states):
            if "fp=" in line:
                return line.split("fp=", 1)[1].split(" ", 1)[0]
        return ""

    @staticmethod
    def _extract_code(reply: str) -> str:
        if "```python" in reply:
            return (
                reply.split("```python", 1)[1]
                .split("```", 1)[0]
                .strip()
                + "\n"
            )
        return reply.strip() + "\n"

    @classmethod
    def _extract_files(cls, reply: str, default_name: str = "code.py") -> dict:
        matches = _FILE_BLOCK_RE.findall(reply or "")
        if matches:
            out = {}
            for raw_name, body in matches:
                name = raw_name.strip()
                if name:
                    out[name] = body.strip() + "\n"
            if out:
                return out
        code = cls._extract_code(reply or "")
        if not code.strip():
            return {}
        return {default_name: code}
