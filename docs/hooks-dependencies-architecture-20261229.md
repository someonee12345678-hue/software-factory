# Hooks, dependency and architecture hardening — 2026-12-29

All 16 supplied links screened against upstream repositories/site documentation.
Two already recorded (Context7 and GitMCP). No duplicate runtime. No paid API,
account creation, credentials, external service or live server change.

| Source | Factory choice |
|---|---|
| https://github.com/GowayLee/cchooks | Candidate Python Claude hook SDK; pre-tool checks; install attempt failed. Keep policy vendor-independent. |
| https://github.com/disler/claude-code-hooks-mastery | Reference event lifecycle and pre/post-tool checks; examples are not trusted production scripts. Do not install example hook configurations. |
| https://github.com/NVIDIA-NeMo/Guardrails | Candidate secondary policy rails for model and tool boundaries; deterministic authorization remains primary. Model/streaming behavior and dependencies NOT CHECKED. |
| https://github.com/anthropics/claude-code | Existing architecture/audit lane reference; no new login or role change, no installer execution. |
| https://github.com/google-gemini/gemini-cli | Optional adapter reference; no login or expansion beyond current owner routing rules. |
| https://github.com/anomalyco/opencode | Candidate provider-independent coding agent adapter; use existing factory queue and sandbox rather than a second orchestrator. |
| https://github.com/EmbarkStudios/cargo-deny | Preferred Rust dependency policy tool for advisories, licenses, bans and sources; cargo unavailable here; not installed. |
| https://github.com/ai/size-limit | Candidate JS bundle/performance budget checker; install failed; raw size below is not equivalent to bundle or runtime performance. |
| https://github.com/renovatebot/renovate | Candidate update-proposal generator; upstream AGPL-3.0; review license and deployment; never grant automatic production writes or merges. |
| https://context7.com/ | EXISTING documentation retrieval candidate; no duplicate service; verify exact upstream version. |
| https://gitmcp.io/ | EXISTING public repo context candidate; no private repo data/credentials; verify upstream source. |
| https://github.com/mattpocock/skills | Reference design, testing, domain modeling and agent workflow skills. Pin reviewed revisions; never automatically update or run foreign skill instructions. |
| https://github.com/kilimchoi/engineering-blogs | Discovery and engineering practice reference; not a runtime or proof. |
| https://github.com/ashishps1/awesome-engineering-articles | Discovery of engineering case studies; validate against original article. |
| https://www.archunit.org/ | Java bytecode architecture tests, layers/cycles; candidate for Android Java build. Current Python AST inventory is independent and more limited. |
| https://docs.github.com/en/repositories/releasing-projects-on-github/viewing-your-repositorys-releases-and-tags | Release/tag discovery; tags alone don't prove source identity or approval; verify exact commit, artifact hash and independent receipts. |

## New capabilities (standard library, candidate only)
1. `factory/quality/architecture_drift.py` scans bounded Python source bytes
   with AST, never imports candidate modules, records exact per-file hashes,
   internal edges, cycle edges, external roots, explicit dynamic import and
   unresolved import flags, raw byte budget. Compares to separately trusted
   inventory, blocks new files/edges/cycles/dependencies/review flags, missing
   files and exceeded budgets. New legitimate modules need policy review.
   Existing file changes are fingerprinted, but not blocked merely for changing
   content if topology remains; not a malicious-code detector. Static Python
   cannot prove all dynamic dependencies. Reflective/aliased behavior may evade
   this scan; OS sandbox and independent testing remain mandatory.
2. `factory/quality/dependency_admission.py` compares exact package identities,
   registry/source, file bytes and SHA-256, total size and independent
   review-record equality; rejects unknown license/advisory status, unreviewed
   changes, extra/missing artifacts. Does not fetch or execute packages.
   Supports restricted npm/PyPI/Cargo naming. No lockfile resolution,
   actual signature verification, vulnerability lookup, dependency closure
   or license interpretation. Trusted policy/authenticated review and full
   resolved package inventory must be supplied by external authority.
   Synthetic tests only; never treat EVIDENCE MATCH as release approval.

## Actual observed architecture
Local copy of previously fetched repository source plus candidate branch additions:
70 runtime Python files (excludes tests), 253902 raw source bytes, 64 direct
internal import edges, zero observed cycle edges; one non-stdlib direct external
root at factory.quality.browser_contract -> playwright (optional browser test).
Existing **factory/server.py and factory/server/__init__.py collide** at
factory.server; importing the package by name normally selects the package
rather than the legacy module. Initial inventory failed on this collision.
Refined to retain hashes and analyze both; legacy module explicitly marked
shadowed, not silently excluded or deleted. No behavior change. Independent
review should decide intended entrypoint and how to retire duplicate paths.
Raw source size is not an APK/JS bundle size or runtime memory metric.
Actual inventory and seven real-source mutation results recorded in
`docs/architecture-inventory-20261229.json` (builder observation, NOT an
approved trusted policy). 7/7 expected outcomes: baseline no drift, added
external package, dynamic import capability, new internal edge, missing file,
new file and too-small budget each blocked. Source scan does not execute code.

## Actual installation and regression
- Isolated npm install size-limit, scripts disabled, official registry:
  403 Forbidden. NOT INSTALLED.
- Isolated binary-only pip install cchooks, official index:
  no matching distribution. NOT INSTALLED.
- cargo/rustc and javac unavailable here; Java runtime present. cargo-deny,
  ArchUnit and other proposed services not installed; no bypass attempted.
- 20/20 new unit checks PASS (12 architecture, 8 dependency).
- 158 attempted by unittest discovery: 155 PASS, 1 FAIL (existing Android
  Tesseract fixed path on Linux), 2 import ERROR (pytest missing). Existing OCR
  incorrect result not resolved. Full pytest and Android tests NOT CHECKED.
- No separate independent audit; no release authority. Issue #6 open.
- No direct main writes, no PR opening, no server or queue changes.

## Failsafe and integration choices
Pre-tool hook -> normalize proposed action -> exact tool pin and permission
check -> sandbox -> existing queue -> build -> dependency/architecture checks ->
independent verified evidence -> release gate. Hooks are not a second queue.
Missing event, unknown adapter, schema drift or denied operation must stop
at the boundary. Post-tool logs alone cannot prevent writes or egress.
Renovate presents updates only; candidate packages go through exact version,
source, transitive lock, license/advisory, signature/hash and budget review.
Never run install scripts from unreviewed dependencies. No auto-update policy.
Use ArchUnit for Java only when the Android toolchain is available; cargo-deny
for Rust only when pinned toolchain exists; Size Limit when real JS bundles
and a trusted Node runner exist. Current stdlib checks complement, not replace
those specialized tools.

NEXT: separate trusted policy from candidate checkout, integrate into existing
release pipeline only after tests and independent review; fix host/Android
OCR test handling without suppressing physical-device failures; actual package
admission using an authorized runner. UNDO: new files isolated on branch only;
production unchanged.
