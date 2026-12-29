# Factory research intake: context, evaluation, agent UI, resilience
2026-12-29 · 58 distinct supplied URLs (repeated URLs consolidated).
Status: first-party README or official page screening, not independent source audit, installation, runtime, license clearance or certification. On a phone or free server, borrow the concept before adding a runtime dependency. Rule 34: untested until paired baseline and candidate trials pass. No paid APIs, external transcript uploads, keys or case data. No copying third-party code in this batch.

## Recommended architecture
One durable queue remains the execution authority. Separate (1) local immutable originals + selected context manifest, (2) retrieval benchmark and acceptance evidence, (3) provider-neutral streaming event adapter and user-facing workspace, (4) release guard enforced outside the builder. No second workflow engine or memory server initially.
For UI: xyflow for optional graph, assistant-ui for chat building blocks, AG-UI for event interoperability, Lucide for icon system. CopilotKit is an alternative integration layer, not a requirement. Tauri is a possible Rust desktop/mobile host, not an Android release result.
For evaluations: use Inspect AI/Promptfoo as external test runners, RULER/needle for longitudinal position tests, current tau-bench successor for stateful tool outcomes, garak/PyRIT for consented synthetic red teams. Compare against same seeded datasets/routing and freeze expected outputs before generating variants. No model-as-sole-judge; exact IDs, spans, versions, negative controls, lowest cell and refusal rate matter.
For memory: CFS-inspired mount/release, hash-bound checkpoint, pinned instructions, explicit project boundary and no invented provider cache hit. Use source identity before ranking. Compression, embeddings and reranking compete against this baseline, never overwrite originals.
For reliability: save step state before acknowledging work. Retry only when no side effect is known to have occurred or the external operation has independently verified idempotency. A single gateway (if needed), one provider route per turn, no silent model fallback. Never duplicate queues just to get retries.

## Links and feature decisions
R = README source retrieved; W = official page retrieved; D = discovery or secondary article only. Production stability/terms and license for every actual component NOT CHECKED except root license samples below. All installs and integrations NOT CHECKED. Concept choices (not package adoption):
| Source | Read | Feature / decision |
|---|---|---|
| [tldraw](https://github.com/tldraw/tldraw) | R | Infinite spatial canvas, freeform; concept only, custom license, use xyflow for dependency diagrams. |
| [xyflow](https://github.com/xyflow/xyflow) | R | Lead for typed dependency visualizations, no execution authority. |
| [CopilotKit](https://github.com/CopilotKit/CopilotKit) | R | Candidate agent-aware UI adapters; compare with assistant-ui instead of stacking frameworks. |
| [AG-UI](https://github.com/ag-ui-protocol/ag-ui) | R | Lead for streaming observable lifecycle events, versioned event contract; no hidden model reasoning. |
| [assistant-ui](https://github.com/assistant-ui/assistant-ui) | R | Candidate chat components; collapsed receipts and side branches. |
| [use-gesture](https://github.com/pmndrs/use-gesture) | R | Optional touch/drag, must also work with buttons/keyboard. |
| [react-spring](https://github.com/pmndrs/react-spring) | R | Optional spring animation; compare Motion, choose one. |
| [vaul](https://github.com/emilkowalski/vaul) | R | Drawer pattern only; README explicitly says unmaintained. |
| [sonner](https://github.com/emilkowalski/sonner) | R | Toasts for noncritical confirmations; durable failures remain visible. |
| [promptfoo](https://github.com/promptfoo/promptfoo) | R | Lead for comparative regression and adversarial tests; synthetic only. |
| [DeepEval](https://github.com/confident-ai/deepeval) | R | Alternative metric/test runner, no model judge as gate. |
| [garak](https://github.com/NVIDIA/garak) | R | Defensive LLM probe suite in owned sandbox; no real private data. |
| [PyRIT](https://github.com/Azure/PyRIT) | R+W | Moved to [Microsoft PyRIT](https://github.com/microsoft/PyRIT); controlled multi-turn risk evaluation. |
| [Giskard](https://www.giskard.ai/) | W | Test taxonomy for agent vulnerabilities; service not enrolled. |
| [needle-in-a-haystack](https://github.com/gkamradt/needle-in-a-haystack) | R | Length/depth sweep and exact recall; implemented local synthetic counterpart. |
| [RULER](https://github.com/NVIDIA/RULER) | R | Effective context vs stated size; multiple task families, not one needle. |
| [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) | R | UK AI Security Institute evaluation framework; preferred independent harness reference. |
| [Scale MRT](https://labs.scale.com/papers/mrt) | W | Independently stress-test monitors, don't trust monitor agreement alone. |
| [tau-bench](https://github.com/sierra-research/tau-bench) | R | Original tasks outdated per README; use maintained [successor](https://github.com/sierra-research/tau2-bench), actual execution pending. |
| [DeepTeam](https://github.com/confident-ai/deepteam) | R | Alternative defensive red-team taxonomy, overlap with garak/PyRIT. |
| [LLMLingua](https://github.com/microsoft/LLMLingua) | R | Compression experiment AFTER exact retrieval; retain original/pins; measure lost constraints and tokens. |
| [rerankers](https://github.com/AnswerDotAI/rerankers) | R | Rank candidate passages, never override verified identity/version. |
| [DSPy](https://github.com/stanfordnlp/dspy) | R | Optimization on held-out datasets only; freeze tests outside optimizer. |
| [handoff](https://github.com/aijacob/handoff) | R | Branch checkpoint, adapt to automatic recovery with immutable originals. |
| [claude-checkpoint](https://github.com/sinzin91/claude-checkpoint) | R | Session save/restore idea; tool-specific summaries not full restoration. |
| [CFS MCP](https://github.com/Rreeqqwel/cfs-mcp) | R | Most relevant memory prototype: archive/mount/release; README experimental single user Linux tested, claims not reproduced. |
| [context-transfer topic](https://github.com/topics/context-transfer) | D | Discovery, not a specific tested package. |
| [vector-memory-mcp](https://github.com/AerionDyseti/vector-memory-mcp) | R | Local hybrid memory and waypoints; exact identity still authoritative. |
| [Temporal website](https://temporal.io/) | W | Durable execution, use ideas in existing factory, no second queue. |
| [Inngest website](https://www.inngest.com/) | W | Step checkpoint/event triggers, alternative to Temporal. |
| [Vercel AI](https://github.com/vercel/ai) | W | README unavailable; official AI SDK docs read, streaming/provider abstraction alternative. |
| [LiteLLM](https://github.com/BerriAI/litellm) | R | Candidate unified model gateway; usage policy, route pinning, no enterprise code. |
| [Portkey](https://github.com/portkey-ai/gateway) | R | Competing gateway, 2.0 pre-release per README; no silent fallback. |
| [LangGraph](https://github.com/langchain-ai/langgraph) | R | Graph/checkpoint pattern; preserve existing queue and explicit state. |
| [Temporal repository](https://github.com/temporalio/temporal) | R | Same platform as website; heavyweight alternative, no duplicate queue. |
| [Kong](https://github.com/Kong/kong) | R | API gateway separation/auth/rate limits; unnecessary for current local tool. |
| [Tenacity](https://github.com/jd/tenacity) | R | Bounded retry/backoff only for verified safe operations. |
| [Cockatiel](https://github.com/connor4312/cockatiel) | W | README connector unavailable, public repository read; circuit breaker and timeouts, JS alternative. |
| [Helicone](https://github.com/Helicone/helicone) | R | Gateway observability; local redacted usage and latency, no raw request uploads. |
| [Pydantic AI](https://github.com/pydantic/pydantic-ai) | R | Typed outputs/validation; compare stdlib contracts before dependency. |
| [Inngest repository](https://github.com/inngest/inngest) | R | Same platform as website; workflow alternative, not extra queue. |
| [Trigger.dev](https://trigger.dev/) | W | Durable background task patterns, service not enrolled. |
| [Motion Primitives](https://github.com/ibelick/motion-primitives) | R | Already catalogued, beta per README; optional motion only. |
| [Cult UI](https://www.cult-ui.com/) | W | UI reference; license/phone performance not checked. |
| [Kibo UI](https://www.kibo-ui.com/) | W | Functional widgets (code, dropzone, etc.), selective use. |
| [SmoothUI](https://smoothui.dev/) | W | Animation examples, do not add animation framework for its own sake. |
| [Eldora UI](https://www.eldoraui.site/) | W | Decorative UI reference, lower priority than functionality. |
| [Lucide](https://lucide.dev/) | W | Default consistent lightweight icons; labels for critical actions. |
| [Phosphor](https://phosphoricons.com/) | W | Alternative icon family, no need for two. |
| [animated icons](https://github.com/pqoqubbw/icons) | R | Optional animation; respect reduced motion. |
| [use-sound](https://github.com/joshwcomeau/use-sound) | R | Optional user-controlled sound, default off. |
| [soundcn](https://soundcn.xyz/) | W | Landing title only retrieved, sound catalog details NOT CHECKED; default off, no audio dependency. |
| [Paper](https://paper.design/) | W | Already catalogued visual design reference, no required service. |
| [Microsoft modernization guidance](https://learn.microsoft.com/en-us/azure/developer/java/migration/github-copilot-app-modernization-for-java-rearchitecture) | W | Staged rearchitecture, inventory/checkpoint/parity; no Java scope or Copilot account change. |
| [Bun Rust article](https://we0.ai/articles/bun-s-ai-powered-rust-rewrite) | D | Secondary article, no verified rewrite/performance claim; reproduce parity and benchmark before any migration. |
| [Node-RED](https://github.com/node-red/node-red) | R | Event-driven visual wiring inspiration, do not expose bypass of queue. |
| [Tauri](https://github.com/tauri-apps/tauri) | R | Rust host candidate; actual Android build and device test still required. |
| [PocketBase](https://github.com/pocketbase/pocketbase) | R | README says moved; local datastore concept, existing SQLite/JSON preferred. |

Root license samples (first 12 lines of repository license, not full dependency/legal review): MIT indicated on xyflow, AG-UI, assistant-ui, Inspect AI, CFS MCP, Temporal, Portkey and Promptfoo (MIT-style); RULER Apache 2.0; LiteLLM mixed enterprise vs MIT; tldraw custom terms; Tauri MIT file. All other licence details and third-party terms NOT CHECKED. No code copied, no installation.
Sources are hyperlinks in table; reviewed 2026-12-29. No claim of vendor quality or stability beyond explicitly attributed README status.

## Candidate implementation and evidence
- DurableFolderLane retains original file in on-disk escrow before enqueue; restarts resume escrow. Duplicates and conflicts remain in quarantine rather than overwrite. One existing queue; no second daemon.
- Non-JSON automatic OCR forwarding is held (original preserved) pending an explicit local review path. Legacy direct OCR helpers remain unchanged. This changes integrated intake behavior; real OCR/Android are not certified. Producers should publish completed files by atomic rename; debounce alone cannot prove a writer has closed a file. Archive directories must be same filesystem, or the original remains escrowed on rename error.
- ContextArchive stores immutable bytes and a hash-bound versioned manifest, rejects stale entries, wrong project, changed pin, corruption and oversize; only selected/pinned bytes restored. No model cache billing proof, no encryption implementation, no authentication; use synthetic fixtures only. Trusted head is supplied independently by caller; no production wiring.
- Context benchmark: 3 seeds x 3 sizes x 3 positions x 3 history lengths = 81 cells. Exact ID lookup 81/81; flawed newest-prefix match 0/81; flawed edge-only lookup 54/81, worst cell 0%. These are deterministic controls, NOT model or legal accuracy. A real model comparison must measure prompt lengths in actual tokenizer tokens, multi-hop/negative queries, repeated runs, retrieval recall@k, wrong-document rate, and per-cell confidence bounds.
- Release diagnostic helper: merged red receipt is incident, never authorizes merge. Caller must independently obtain authenticated receipts.
- Combined unittest 35/35, original gauntlet 50/50, receipt mutation tests 15,360, real loopback HTTP 9/9; full pytest NOT CHECKED (dependency unavailable locally), real Rust/device/provider NOT CHECKED.
- Release incident: PR #4 was merged after draft FAIL, no recorded reviews. Main run #9 failed. A concrete reproducible defect: tests/test_ocr_intake.py test_real_tesseract_binary_exists requires /data/data/com.termux/files/usr/bin/tesseract, but hosted CI is ubuntu-24.04. Local Linux has /usr/bin/tesseract and that test fails exactly as written. Do not claim this is the sole CI failure. Do not fake that path, suppress, skip or delete the assertion. Need separate host OCR execution and actual Termux device assertion, with CI and device receipts, plus owner-approved protected workflow/rules configuration. GitHub log access was unavailable previously; branch rules not verified. No live server deployment.

### Real host OCR negative result
Ran `python -m factory.quality.ocr_host_smoke` using local Tesseract 5.5.0 and two generated bitmap fixtures, no external files or dependencies. "TEST" matched exactly; "TEST 123" was read as "TEST 12s" despite process exit 0. The smoke deliberately returns nonzero (1/2 exact). This is proof that executable presence and zero exit cannot certify document fidelity. Retain the failing fixture. No claim this represents overall OCR accuracy or real legal records. Android binary/quality remains NOT CHECKED.

## Follow-up: release-control incident and phone delivery reservation
GitHub direct GET verified the main branch is unprotected (protected=false, required checks enforcement off, empty contexts); repository private and GitHub auto-merge setting false. Full protection GET: 403 integration permission. Rulesets GET: 403 states private repository requires upgrade or public visibility. PR #4 merged via owner-account identity; not evidence of who operated it. PR #5 CI run #10 failed (logs 404); test merge check-runs GET returned zero. Workflow factory-release.yml is active. Incident: https://github.com/someonee12345678-hue/software-factory/issues/6 . Do not change visibility, spend, or merge. External deployment authority is recommended for $0 private; not configured here.

New quality/branch_guard.py: read-only strict classic branch-protection checks, pinned check-app identity, admin enforcement, no forced push/delete, current branch binding and stale review/bypass checks; returns BLOCK on inaccessible or partial evidence, never release_authorized. Not a substitute for GitHub enforcement. No protected workflow changes. The proposed independent controller still must be wired outside builder permissions; no production authorization.

New lanes/phone_handoff_candidate.py: separate, **not activated** candidate for reservation-before-publication, fsync and no-overwrite, per-bot mutual exclusion, persistent job identity, duplicate payload receipt surviving consumer pickup, uncertain crash hold and explicit route boundary. No real phone, provider, account, bridge script or network actions. The actual consumer's lock-before-publication contract, filesystem hardlink support, reply acknowledgment, classification authority, and recovery operator interface remain NOT CHECKED; classification field is not itself trusted authorization. Do not activate until verified on owned test phone and actual protocol simulation. No second job queue. Original factory adapter unchanged.

Follow-up local regression: combined 53/53 (18 additional), original gauntlet 50/50, HTTP contract 9/9, source compile 77 fetched source files plus new files. Existing OCR unittest 6/7 (same actual Termux-path failure). Full pytest install attempt failed: no distribution available in environment, not a pass. No live deployment.
