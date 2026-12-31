# Software Factory (MVP)

A small, standalone factory program: every job gets a plan, works in a sandbox, passes proof gates, and only then becomes a packaged artifact. Failing jobs repair themselves through capped, fingerprint-aware retries. The pipeline never waits on a human by default.

**What the factory has: [catalogue/SHELF.md](catalogue/SHELF.md)**

## Where things are
| Folder | What it does |
|---|---|
| `server/` | Starts the factory (`python -m factory.server`) |
| `core/` | The queue, the steps, the gates, publishing. The only copy |
| `lanes/` | Ways in and out: folder, phone, GitHub |
| `adapters/` | Connections to other services |
| `catalogue/` | Which tools were let in, and the shelf list |
| `tools/install/` | The installer. Protected |
| `quality/`, `tests/` | Checks |

## Setup and run (offline mock mode is the DEFAULT)
    pip install pytest
    pytest
    python -m factory.demo
    python -m factory.server        # or: factory-start

Runs with zero external credentials, zero paid accounts, zero human interaction. Stdlib + pytest only.

## Swapping in real adapters (configuration only)
Edit config.json: chatbot.adapter = "chat_completions" with base_url/model/api_key_env; telephony.adapter = "twilio" with account_sid_env/auth_token_env/from_number. Vendor code lives only in factory/adapters/.

## API examples
    curl -X POST 127.0.0.1:8085/webhook -H "X-Factory-Signature: test-secret" -H "X-Event-Id: e1" -d "{\"text\": \"build a quote checker\"}"
    curl 127.0.0.1:8085/queue
    curl 127.0.0.1:8085/health
    curl 127.0.0.1:8085/rules       # returns AGENTS.md

## Folder-watcher usage
Drop JSON job files into data/inbox/. Debounced, deduplicated by content hash, malformed files quarantined.

## Where the rules are enforced in code
- Publish rule: factory/core/publish.py (PublishRefused)
- Policy gates: factory/core/gates.py (auto-approve/escalate, rollback armed)
- Fingerprints: factory/adapters/storage.py (consulted before retry)
- Best-of-N: factory/core/best_of_n.py (cap 4, first green wins)
- GitHub lane: factory/lanes/github_lane.py (labeled issues in, draft PRs out)
- Self-audit: factory/core/self_audit.py (recurring failures -> improvement jobs)
- Phone lane: factory/lanes/phone_bridge.py (pinned routing, one job per bot)

## Trust boundaries
Phone: worker lane only, no Docker on unrooted Android, filesystem exchange with the live bridge only. Sandbox: mock mode never executes generated code on the host; host exec is opt-in and resource-limited.

## Install
bash ~/factory/install_factory.sh — verify, pytest-gate, creates factory-start command. See AGENTS.md for the rules bots must follow.

## 2026-12-29 recovery candidate
Use the package entrypoint `python -m factory.server` from the configured working directory with the package importable. Do NOT use the legacy direct `python -m factory.server.app` (old inline main predates the append-only hardened definitions). Do not deploy until the old launcher is retired by an authorized change and real CI/review are green.
The local queue upgrades its JSON format on the first mutation. Stop the old worker and back up the old JSON securely before migration. Do not downgrade against a migrated file. On restart, GET /recovery lists unacknowledged jobs; they intentionally hold processing. Reconciling an uncertain external outcome requires an operator procedure; do not delete or blindly resend jobs.
Local packaging is **not release approval**. Run `python -m unittest factory.tests.test_recovery_acceptance`, `python -m factory.quality.gauntlet`, and `python -m factory.quality.http_contract` from the package parent using isolated synthetic data. See quality/AGENT_UI_MATRIX.md.

## Context and intake candidate (2026-12-29)
See quality/CONTEXT_AND_AGENT_STACK_2026-12-29.md for source decisions and observed failures. The folder lane now preserves originals via local escrow; non-JSON documents are held for review rather than uploaded. Use only synthetic data until an approved privacy/OCR workflow exists. New diagnostic commands, from package parent: `python -m unittest factory.tests.test_context_intake_recovery factory.tests.test_recovery_acceptance`, `python -m factory.quality.context_benchmark`, and `python -m factory.quality.ocr_host_smoke`. The last command is intentionally nonzero when character fidelity fails. These are not a release receipt.
