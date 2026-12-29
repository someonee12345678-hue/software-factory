# Quality factory: ten selected engineering systems, December 29 2026

This is the prioritized list, not a claim that tools are installed or that marketing claims are proven. Do not buy services, enable overages, send private documents, install unreviewed dependencies, or automate commercial AI chat websites. In each project, pin versions, check actual license and dependencies, provide synthetic fixtures, then demonstrate the tool on planted negative controls before requiring its receipt. A tool name or installed binary cannot turn a red gate green.

| Priority / source | Why selected | Concrete acceptance test | State at this revision |
|---|---|---|---|
| Google ClusterFuzzLite + AFL++ LibAFL | Continuous, corpus-guided native fuzzing; Rust library | Rust parser with seeded invalid UTF-8, truncated formats, boundary lengths; retain minimized crash and coverage; require a planted bug found | Planned, dependency-free receipt-property campaign executed instead; native NOT CHECKED |
| Microsoft Playwright | Browser automation, multiple engines, diagnostic traces | Actual owned app mobile viewport and reconnect; prove the submit, duplicate, and invalid-signature behaviors against local fixture | Executable browser_contract.py added; Playwright package present locally but Chromium binary missing. NOT CHECKED |
| mobile.dev Maestro / Appium device-farm / ByteDance Fastbot | Real-device UI journeys and model-based UI exploration | Android cold launch, background/resume, disconnect, restore, keyboard/safe-area, notification; run only owned APK with synthetic data | Device NOT CHECKED; choose Maestro first, Fastbot exploratory later, no duplicate farms |
| Shopify Toxiproxy | Deterministic connection faults | Reset TCP before/after acknowledgement; retry must neither silently lose nor duplicate a job | Real in-process restart, disk fault and duplicate probes added; TCP proxy NOT CHECKED |
| Pact / Specmatic | Consumer/provider contract compatibility | Exact response codes, required IDs, schema change, malformed request | Real loopback HTTP consumer contract added and executed; Pact or Specmatic runner NOT CHECKED |
| Docker Testcontainers | Disposable real dependencies | Fresh database/empty volume, migrate, kill worker, restore; require exact records and no production connection | NOT CHECKED (container runtime not present); Python temp-dir test is not a container security boundary |
| Promptfoo / DeepEval | Repeatable multi-model evaluation and red-team | Near-duplicate sources, stale context, incorrect quote, forbidden egress; deterministic oracle first | NOT CHECKED for models. Promptfoo may use remote generation/grading by default; force local or approved synthetic-only provider before enabling |
| OpenTelemetry / Arize Phoenix | Observability and trace receipts | Correlate job→test→artifact→review with input/output digest, timing and failure reason; do not log secrets or case text | JSON local receipts added; exporter/collector NOT CHECKED |
| MCP Inspector / Schemathesis | Protocol schemas, transport and API conformance | Modified schema, unknown tool, malformed arguments, replay, dropped responses, truncation | HTTP contract only executed; MCP actual server and tooling NOT CHECKED |
| Qodo legacy PR-Agent / CodeRabbit / GitHub review | Automated review and cross-company audit | Independent auditor seeded-defect challenge, exact revision, negative control; never accept self approval | Existing PR checker in main; independent review NOT CHECKED. PR-Agent is AI-assisted, not a replacement for software gates |

## Secondary candidates from owner's research (not installed or fully reviewed)
OpenHands: worker sandbox, not a second controller. GitHub Spec Kit, OpenSpec, BMAD: requirements and trace IDs, not another orchestration stack. Storybook/BackstopJS: UI snapshots on approved owned apps; separate from functional tests. Unleash/Flagsmith/GO Feature Flag: reversible release toggles only when needed; Fastlane: signed Android release pipeline later. Dagger, GitLab CI: alternatives, not parallel copies. MobileBoost, TestMu, Bitrise, Codemagic, EAS, Chromatic, Percy and device cloud are research comparisons, not a $0 deployment commitment. DeviceFarmer, GADS, mcloud, Patrol, Detox, Droidrun, AppAgent/MobileAgent and further candidates remain NOT CHECKED individually; avoid duplicate infrastructure. Langfuse, Opik, LangGraph, mem0, Letta and similar memory tools belong to a separate agent/memory evaluation after the factory release gate is actually working.

## Five-axis quality target (not a claimed fivefold result)
1. Functional/contract: valid inputs, invalid schemas, exact expected behavior.
2. Fuzz/negative controls: deterministic property seeds, native coverage, mutation kill rate.
3. Recovery: network/disk failures, background/resume, crash before receipt/after receipt, restore.
4. User-facing: actual phone/browser journeys, artifacts, screenshots, accessibility, no silent UI failure.
5. Release evidence: exact build revision & artifact hash, independently reviewed checks, authorization & rollback restore, no missing or skipped proof.

Baseline comparison: repeat the same held-out fault corpus on old and new candidate; measure escape count, false blocks, recovery rate, elapsed runner time and cost. Target at most one fifth of baseline critical escapes; allow no known critical escapes on release. If baseline has zero escapes, use absolute zero rather than dividing. Hold independent cases back from builders; never tune and certify on the same corpus. Stratify by failure class and model/OS; report denominator and individual worst class, not only a mean. Running five seeds (15,360 receipt checks here vs previous 3,072) is fivefold *volume*, not fivefold product quality.

## Running, record, integration
`python -m factory.quality.gauntlet` from the parent package directory. Exit 1 is an existing defect or unavailable case, not a runner success. No real provider, production queue, or external network.
`python -m factory.quality.http_contract` runs the actual handler on a temporary loopback port without a worker. `python -m factory.quality.browser_contract` does the browser-side contract if the pinned browser is preprovisioned; missing runtime stays NOT CHECKED. This is not a real Android device or UI journey.
`candidate_preflight.candidate_manifest` is a strict reference preflight with content hashes, not yet invoked by existing Publisher and not an atomic write implementation. Test the same fixtures against existing code and the new candidate. Never accept the reference's local PASS for a production release.

Next: identify server auto-merge entrypoint and wire trusted, revision-specific checks and actual independent review evidence there. Never rely on the candidate branch's own checks as sole authority. Repair queue persistence/lease/ack ledger and publisher atomicity before release, then connect these diagnostics to the existing gate with owner-reviewed changes. No second live queue/controller. Protected files not changed in this PR.

## First-party sources
- https://google.github.io/clusterfuzzlite/overview/
- https://github.com/AFLplusplus/LibAFL
- https://playwright.dev/docs/trace-viewer
- https://docs.maestro.dev/get-started/supported-platform/android
- https://github.com/AppiumTestDistribution/appium-device-farm
- https://github.com/ByteDance/Fastbot_Android
- https://github.com/Shopify/toxiproxy
- https://docs.pact.io/
- https://testcontainers.com/
- https://www.promptfoo.dev/docs/red-team/troubleshooting/data-handling/
- https://opentelemetry.io/docs/specs/semconv/gen-ai/
- https://github.com/modelcontextprotocol/inspector
- https://github.com/The-PR-Agent/pr-agent
