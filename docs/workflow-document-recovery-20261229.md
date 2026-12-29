# Workflow, document fidelity and recovery — candidate update 2026-12-29

45 supplied URLs: first 21 are identical to the previous round and already registered
in [portable factory stack](portable-factory-stack-20261229.md). Keep their decisions.
Of remaining 24, RunReveal, Restate and Vaul are also in
[source intake](source-intake-20261229.md). All 24 screened via official page/model
card or GitHub README (Flowgate direct README via connector after web failure).
References are not installations, dependency approvals or independent performance tests.
No third-party code, model weights, real case material, keys, or accounts used.

| Source | Decision / feature | Important limit |
|---|---|---|
| https://github.com/tauri-apps/create-tauri-app | SELECT scaffold for future Rust GUI | Existing Threadline frontend workflow stays; Android build NOT CHECKED |
| https://github.com/benbjohnson/litestream | SELECT SQLite durability/replication principles | Actual replication backend not installed; no cloud upload; restore necessary |
| https://github.com/pocketbase/pocketbase | REFERENCE compact realtime backend | Competes with existing local store/API; no second database |
| https://github.com/jeremychone-channel/rust-axum-course | REFERENCE learning and service organization | Tutorial, not production security or licence validation |
| https://github.com/tokio-rs/axum | SELECT Rust HTTP framework candidate | New API must preserve old contracts; no rewrite yet |
| https://runreveal.com/faq | EXISTING local security telemetry reference | No external sensitive logs |
| https://github.com/restatedev/restate | EXISTING durable execution/retry reference | No second workflow authority; idempotency across real external effects untested |
| https://github.com/windmill-labs/windmill | REFERENCE visual jobs/scripts and inspection | Competes with existing queue; don't deploy another scheduler |
| https://github.com/emilkowalski/vaul | EXISTING unmaintained drawer reference | Avoid new dependency |
| https://github.com/xyflow/xyflow | SELECT visual graph UI candidate | Graph view must not change execution authority |
| https://github.com/ibelick/motion-primitives | REFERENCE transitions and progressive disclosure | Respect reduced motion; not needed in service runtime |
| https://github.com/malikad778/flowgate | EXPERIMENT immutable flow versions, durable waits/approval, Rust+SQLite | Direct README read; claimed SSRF and signatures NOT CHECKED |
| https://github.com/tinyhumansai/tinyflows | EXPERIMENT Rust agentic workflow | Runtime maturity/security NOT CHECKED |
| https://bj-qizhi.github.io/trigix/ | REFERENCE governed workflow and desktop automation | Platform fit/security NOT CHECKED |
| https://github.com/sayiir | EXPERIMENT workflow-engine organization | Specific implementation/runtime version NOT CHECKED |
| https://github.com/openworkflowdev/openworkflow | REFERENCE durable resumable TypeScript workflow | No second queue or Node/Bun server |
| https://github.com/greatv/oar-ocr | SELECT Rust OCR experiment, native layout/ONNX/Candle options | Code Apache-2.0 per README; model-specific licences, Android memory/speed NOT CHECKED |
| https://github.com/run-llama/liteparse | SELECT first local text/PDF parsing experiment | Spatial text and optional OCR; complex layouts may fail; no cloud fallback with case data |
| https://huggingface.co/zai-org/GLM-OCR | EXPERIMENT alternate local reader | Model MIT, layout Apache-2.0 per card; actual weights/runtime NOT CHECKED |
| https://github.com/PaddlePaddle/PaddleOCR | SELECT complementary OCR/layout benchmark candidate | Actual accuracy and Android performance NOT CHECKED |
| https://github.com/datalab-to/surya | EXPERIMENT reading order/layout/tables | Code Apache-2.0, weights modified OpenRAIL-M with conditions per README; verify intended use |
| https://github.com/opendatalab/MinerU | EXPERIMENT complex PDFs, formulas and tables | Repository reports Apache-derived licence with extra conditions; review before adoption |
| https://huggingface.co/lightonai/LightOnOCR-3-4B | EXPERIMENT independent document model | Card Apache-2.0; size/device feasibility NOT CHECKED |
| https://huggingface.co/deepseek-ai/DeepSeek-OCR-2 | EXPERIMENT local vision/document reading | Card Apache-2.0; no legal data to DeepSeek service or unapproved route, no remote custom code |

## Strongest combination
Retain existing single factory queue, release authority and two-runner evidence proof.
For Rust migration prefer Tauri frontend shell + Axum HTTP with reviewed parity tests,
not a simultaneous rewrite of storage, workflow and UI. Use XYFlow for an optional
workflow map and expandable diagnostics; GUI never overrides software gates.
Borrow immutable versioning and resume/pause semantics from Flowgate/Restate; existing
queue remains single authority. Database migration must first pass independent restore,
migration/rollback and duplicate-event tests.

Document pipeline: trusted original -> trusted renderer/page count -> local PDF text
extraction -> local OCR/layout if needed -> independent reader -> exact comparison and
human reference when needed -> provenance -> legal claim gates. No default cloud OCR,
no automatic promotion from parser success, no silent truncation. Keep original
and separate immutable extracted versions; reader agreement does NOT prove correctness.
OAR-OCR, LiteParse and PaddleOCR are first experiments, not established winners. Benchmark
all eight OCR/parse candidates on the same new synthetic gold corpus; include French,
English, near-duplicate docs, negations, dates, currency, paragraph order, tables,
scans, multi-column, missing pages, adversarial text, and low-quality images.
Measure exact critical-field fidelity, page coverage, false acceptance, time, memory,
offline capability and cost. Include known wrong and identical-wrong reader pair.
Never use average character accuracy to override a single material mismatch.
Do not upload private material for a benchmark.

## Newly implemented, offline only
- factory/quality/document_read_receipts.py: original hash, ordered render hashes,
  exact page number/count, two asserted engine/run identities, exact text SHA,
  nonempty extraction, independent supplied reference comparison and literal
  codepoint quote slice. Disagreement/failed/truncated/bad evidence blocks.
  Matching readers alone return AGREEMENT ONLY; matching reference returns
  MATCHES SUPPLIED REFERENCE, never release authorization. Authenticating readers,
  renderer completeness, reference authenticity and legal meaning stay NOT CHECKED.
  Blank pages intentionally require separate human adjudication. Size bounds are
  conservative candidate defaults. No parser is called and no data is uploaded.
- factory/quality/sqlite_restore_drill.py: SQLite online backup API to private temporary
  directory, includes committed WAL changes, copies into separate restore file,
  integrity and foreign-key checks plus SHA-256 and metadata; no overwriting source,
  replication, encryption or actual session restoration. Temp files removed.
  Trust of host and expected manifest must be established separately. Source paths
  are trusted local inputs; an adversarial filesystem is not a supported deployment.
  Separate application-level replay, encrypted backup, recovery deadlines under
  heavy writes, and live production restore remain NOT CHECKED.

## Observed tests (synthetic local copy of known prior source plus branch changes)
- New tests: 9 document groups, 5 SQLite restore groups PASS.
- Combined new + previous release/build gate groups: 25/25 PASS.
- unittest discovery: 108 attempted, 105 passed, 1 FAIL (hard-coded Android-specific
  Tesseract path unavailable here), 2 import ERROR (pytest missing in both Python
  interpreters). This is not full pytest; pytest-only functions are not counted.
- Existing gauntlet: 50/50; 15,360 deterministic fuzz cases; no release authorization.
- Existing real loopback HTTP contract: 9/9.
- Offline mock demo: two packaged synthetic jobs with one fingerprint-aware retry;
  initial invocation lacked config, reran using a newly created mock-only fixture
  with host execution disabled. No real provider.
- Real host Tesseract smoke: 1/2 exact. TEST passes; TEST 123 read as TEST 12s.
  Actual OCR failure remains open; Android, new OCR candidates and live integration
  NOT CHECKED. Never disable this failing test or rely on OCR return code.
- No independent reviewer ran this batch. Full pytest, live deployment and
  release authorization remain blocked. Branch review is required.

## Failsafe plan
| Failure | Detect | Safe response |
|---|---|---|
| Local parser ambiguous or incomplete | receipt mismatch / missing render / blank | hold page, retain original, human adjudication |
| Readers share same mistake | independent reference / gold tests | block questionable text; never grant verified from agreement |
| WAL accidentally excluded or corrupt | actual restore drill and known record query | retain previous snapshot, halt database migration |
| Invalid backup / foreign key | integrity, FK, expected hash | refuse restore; no overwrite |
| Workflow updated mid-run | immutable version binding (planned) | keep old run version, fail closed on mismatch |
| New dependency fails or provider offline | test/receipt unavailable | keep existing queue and local workflow; no automatic upload |

NEXT: actual isolated reader benchmarks with pinned model revisions, independent
renderer and reference receipts; encrypted backup + application restore drill;
authenticated distinct runner and deployment authority. Keep legal engine separate.
UNDO: candidate-only branch; no main/live changes. Revert candidate add-only commits
on branch if ordered; do not delete older records.
