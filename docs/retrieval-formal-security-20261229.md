# Retrieval, formal checks and security — candidate update 2026-12-29

21 supplied links screened via official project pages, model/repository documentation.
LiteParse and Litestream are already in workflow-document-recovery-20261229.md.
No duplicate runtime introduced. Research selection is NOT runtime or licence clearance.
Never send real case files to an external AI, remote parser, tunnel or benchmark.

| Source | Decision / ability | Limitation |
|---|---|---|
| https://github.com/docling-project/docling | SELECT complex local document parsing, structured layout/table extraction benchmark | Dependencies/models and device costs NOT CHECKED; no installation |
| https://github.com/run-llama/liteparse | EXISTING fast local PDF spatial parsing | Keep previous evaluation; no duplicate parser server |
| https://github.com/khoj-ai/khoj | REFERENCE personal retrieval/memory and local model connection | Competing full workspace; no extra index/automatic cloud route |
| https://github.com/onyx-dot-app/onyx | REFERENCE enterprise search/connectors and access control | Multiple services compete with phone-local design; no deployment |
| https://github.com/illuin-tech/colpali | SELECT experimental image-page retrieval by late interaction | Code MIT per README; each model/licence/compute separate, untested |
| https://github.com/AnswerDotAI/byaldi | EXPERIMENT convenience wrapper around ColPali-family retrieval | README pre-release, uncompressed indexes; defer direct dependency |
| https://www.answer.ai/ | RESEARCH lab/library discovery | Organization, not a package |
| https://github.com/xberg-io/xberg | SELECT Rust document-extraction adapter experiment | Official PyPI package; install attempt could not find distributions here |
| https://github.com/benbjohnson/litestream | EXISTING SQLite replication/restore candidate | Existing local restore drill remains; encrypted destination needed |
| https://github.com/FiloSottile/age | SELECT encrypted archive/backup candidate | No key generation, secrets or actual encryption run; never invent crypto |
| https://github.com/getsops/sops | SELECT encrypted configuration/secret lifecycle candidate | Separate from database archive encryption; no secret access or config change |
| https://github.com/cloudflare/cloudflared | DEFER optional access tunnel | Adds network exposure/trust; no tunnel opened; access, origin, retention and terms NOT CHECKED |
| https://github.com/chronotope/chrono | SELECT Rust date/time candidate | Use explicit ISO formats; business/legal date meaning separately reviewed |
| https://github.com/time-rs/time | ALTERNATIVE date/time crate | Avoid two overlapping time libraries by default |
| https://github.com/chronotope/chrono-tz | COMPLEMENT Chrono using IANA zone database | Pin tzdata, detect DST ambiguity/nonexistence; no automatic court deadline |
| https://github.com/paupino/rust-decimal | SELECT exact fixed precision arithmetic | No floating-point currency or implicit rounding |
| https://github.com/alexpusch/rust-magic-patterns | REFERENCE async/stream patterns and isolated integration tests | Root README inaccessible; individual upstream example docs indexed; not a dependency |
| https://github.com/BurntSushi/regexp | REJECT obsolete repository: README explicitly says do not use | Use maintained Rust https://github.com/rust-lang/regex instead, test bounded inputs |
| https://github.com/ggml-org/llama.cpp | SELECT local inference experiment | No model downloaded; model licensing, memory, context and Android behavior NOT CHECKED |
| https://github.com/dottxt-ai/outlines | SELECT constrained/typed model-result design | Structured output does not prove factual meaning; engine integration NOT CHECKED |
| https://z3prover.github.io/ | SELECT formal protocol checks | Native installed Z3 verified on synthetic bounded models; not a proof of actual application |

## Technology composition
Trusted originals -> local parser (Poppler baseline; Docling/Xberg/LiteParse candidates)
-> immutable pages and text runs -> lexical exact-ID retrieval + optional visual ColPali
-> provenance receipts -> strictly typed structured output -> deterministic typed source
gate -> legal meaning/authority/date review -> independent release. ColPali and lexical
retrieval are complementary; scores never establish correct identity or support.
Khoj and Onyx contribute retrieval, permissions and UI concepts, not a second data
store. Byaldi is optional convenience, not additional distinct search capability.
Keep Rust choices behind existing adapters; Python stdlib remains default for candidate.
Age/SOPS handle different encryption jobs; neither is deployed or used on genuine data.
Do not open Cloudflare Tunnel; phone-local loopback is default.
Pin actual model weight revisions, toolchain, dependencies, index and rule versions
before real evaluation. No automatic provider or dependency substitution.

## Actual installation/testing attempt
Isolated binary-only pip target installs for pytest, z3-solver and xberg using
official PyPI index, no retries/paid service, each returned "No matching distribution
found" / no available versions. No successful new install; no attempt to circumvent
network restrictions. Other dependencies were screened but not installed.
The host already provides native libz3.so.4 and Poppler; use these experimentally.
No Rust compiler present in this workspace, no real server adapter, no deployment.

## Newly implemented
1. `factory/quality/typed_source_claims.py`: strict UTF-8 JSON, duplicate key/ID,
   scope/document/version/page/hash and character-offset binding, exact quote,
   strict CAD integer cents, ISO calendar date, UTC instant. No inferred date,
   ambiguous local timezone, rounding, partial typed literal, Unicode substitutions
   or false "verified" label. Fixed bounds (512 claims, 1 MiB output, 8 MiB packet).
   Conservative token separators intentionally reject ambiguous punctuation until
   reviewed. Text/source authentication and semantic support NOT CHECKED.
2. `factory/quality/formal_protocol_lab.py`: optional native Z3 through stdlib ctypes,
   fixed synthetic models only in short-lived limited child processes. Seven-step
   state machine and independently expressed temporal oracle over action traces:
   current source/artifact proof, fresh review bound to exact proof epoch, STOP.
   12 solver scenarios PASS on installed Z3 4.13.3.0. The strict model has no
   violating trace within the bound and a reachable valid release. Deliberately
   weakened models produce concrete counterexamples, and every SAT witness is
   independently replayed by Python. Initial single-check mutation expectation
   failed for source, artifact and review presence; analysis showed review-epoch
   binding makes them redundant *within this model*. Refined independent temporal
   oracle and added compound mutations: source+review, artifact+review, and
   review+epoch each expose a violation. Preserve redundant checks in actual
   software; never infer implementation security from model redundancy. No
   unbounded proof, concurrency/distributed authentication model, or binding
   to actual release code. Never permit release based on this diagnostic.
3. `factory/quality/native_pdf_smoke.py`: original three-page synthetic PDF with
   similar IDs, amounts, negation, version; calls installed Poppler using a
   disposable directory and time limits. 3/3 page content matched after whitespace
   normalization, observed 3 pages, pdftotext 25.03.0. Not exact quotes or scans.

## Regression results
Local copy of previously inspected source plus isolated branch code:
- Eight typed-claim groups and four formal-lab unit groups: 12/12 PASS.
- Combined prior and new hardening: 37/37 PASS.
- Native Z3: 12/12 expected results; SAT witness replay succeeds.
- Native Poppler synthetic PDF: 3/3 PASS (whitespace-normalized).
- Existing gauntlet 50/50, 15,360 fuzz cases; loopback HTTP contract 9/9.
- Unittest discovery: 120 attempted, 117 passed, one FAIL (Android Tesseract path),
  two import ERROR (pytest unavailable); pytest-only functions not counted.
- Previous actual OCR error TEST 123 -> TEST 12s remains open. No new OCR model run.
- No credentials, no real cases, no source or model download, no inference spending.
- Full pytest, actual Android, native Z3 production integration, real parser
  quality, reviewer identity and release authorization remain NOT CHECKED.
- Build/approval/release/live server unchanged. Independent external review required.

## Failsafes
| Failure | Detection | Safe response |
|---|---|---|
| Duplicate or invalid JSON | strict parser and caps | reject whole response |
| Wrong similar file/page or truncated value | exact scope/hash/offset/type comparison | block; retain source |
| Ambiguous date, currency or timezone | deterministic typed parser | leave unchecked, request review |
| Search/index/visual retrieval outage | no evidence | keep exact lookup and local source selection |
| Solver unavailable, timeout, malformed response | explicit NOT CHECKED | no authority, preserve existing gate |
| Stale review / STOP / artifact change | formal counterexample + real release controls | require new release evidence |
| Backup/config encryption unavailable | no authenticated archive/restore | keep private local originals; never upload |
| Tunnel unexpected egress | deny by default | local loopback only |

NEXT: pinned local reader benchmark with independent reference and counters; authenticated
worker evidence integration; encrypted backup restore on approved host; use the formal
model to generate real implementation test sequences rather than claiming certification.
UNDO: additions on isolated branch only. No live state to reverse.
