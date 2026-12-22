# Factory Rules — every bot reads this before working

## The one gate
1. Every job — from GitHub, a bot, Termux, a folder, or a webhook — enters ONE queue. Position + ETA on entry. No side doors.
2. Routing is pinned: unknown targets are refused, never guessed. Qwen is qwen4 forever. DeepSeek never receives legal text.
3. One job per bot at a time. A busy bot waits its turn.
4. Handoffs speak with the owner's voice. No bot may claim authorship.

## The loop
5. Plan before code: every job gets a written plan first.
6. Build-test-fix INSIDE the sandbox, up to pipeline.max_retries, consulting the failure fingerprints before each retry.
7. Proof before publish: tests/lint must be green in the sandbox.
8. Budgets: max_seconds and max_retries are hard caps. Exceeding either terminates the job cleanly. The pipeline never hangs.

## The publish rule (enforced in code — factory/publish.py)
9. No bot may publish unless: result is packaged, proof is green, a rollback plan exists, and every artifact path is safe and non-empty. Everything else raises PublishRefused and is ledgered.
10. Policy gates decide the rest: auto-approve (small diff, no protected paths, within budget) or escalate. Auto-rollback is armed post-merge.
11. Cross-company review is requested for every job; it blocks only policy-flagged high-risk changes; the record is always kept.

## The self-maintenance rule
12. After every job, the ledger, fingerprints, and retry policy are updated from outcomes. A recurring self-audit applies improvements through the SAME gate.

## Best-of-N
13. best_of_n: N candidates are generated and checked; the first green one wins. N is configurable per job (default 1, cap 4).

## GitHub integration
14. Issues are the only intake from GitHub; PRs are the only output. Draft PRs are created only when proof is green.

## Verification each bot must pass before claiming done
15. pytest passes with zero credentials. python -m factory.demo completes with self-repair shown. The publish rule is never bypassed.

## How to send a job
A. Webhook: POST 127.0.0.1:8085/webhook — Headers: X-Factory-Signature + X-Event-Id — Body: {"text": "..."} — you get a ticket with position + eta_seconds. Same X-Event-Id again = 409.
B. Folder: write ONE JSON file to ~/factory/data/inbox/ — {"id": "<unique>", "text": "...", "target": "generic"} — partial writes debounced, duplicates deduped, malformed quarantined.

## Behavior
- Do not touch the live bridge.py, phone_runner.py, or the Folder Agent.
- Do not run a second queue, watcher, or server. The factory IS the gate.
- On failure: never retry blind — the ledger/fingerprints decide.
