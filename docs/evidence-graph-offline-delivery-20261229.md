# Evidence graph and portable offline candidate v4 — 2026-12-29

ID SF-H16 · ASK install passing components, evaluate 16 supplied links (14 distinct).
DID read updated rules/ledger, checked existing issue #7 and actual attached environment, reviewed upstream sources, implemented a bounded evidence DAG and tested a standalone offline package from its actual installed copy.
RESULT 20 quality modules, 19 test modules, 2 initializers, 41 files / 174424 source bytes. 148/148 installed candidate tests PASS (0 failures/errors/skips), including 14 new graph tests and 100 order permutations. Existing target refused on repeat; receipt unchanged. Entire available source suite 243 attempted, 240 pass, one Android Tesseract path fail and two pytest import errors. No new upstream binaries installed. Actual owner phone/server access and Android execution NOT CHECKED.
CHANGED add-only evidence graph/test, manifest v4, inspectable bundle launcher and this record. UNDO remove fresh isolated candidate only, never alter previous live installation.
SOURCE code pin 01bc230ceff9dbdf88b29e924df7c2cb4443a02a; manifest commit 4baac29456735940f720c17a02e1ef1c9724c8dd; launcher commit 8720d86c4ec56fab685e12872a08665c68442336.
OPEN #7 no real host receipt; #699 missing phone GitHub access, #750 remote gateway open, #721 latest note Hermes doesn't take jobs; full CI and release incident #6 remain unresolved.
NEXT authorized host stage v4 using exact offline bundle, run on-host tests, keep disabled; no automatic merge or production activation.

## Source register (all 14 distinct supplied URLs)

| Source | Role / decision |
|---|---|
| [Graph of Thoughts code](https://github.com/spcl/graph-of-thoughts) | Reasoning Lab experimental graph of model outputs; keep alternative branches; upstream not installed |
| [Graph of Thoughts paper](https://arxiv.org/abs/2308.09687) | Graph dependencies, arbitrary aggregation; abstract checked, not independent performance replication |
| [LangGraph Studio docs](https://docs.langchain.com/oss/python/langgraph/studio) | Visual agent debugging, reference for Threadline's X-ray; not deployed |
| [LangGraph](https://github.com/langchain-ai/langgraph) | Previously registered state graph/orchestration alternative; no second queue |
| [GPT Researcher](https://github.com/assafelovic/gpt-researcher) | Dedicated research worker architecture; no autonomous internet/model calls, no package installed |
| [Memgraph Lab](https://memgraph.com/lab) | Visual graph exploration; interface reference |
| [Memgraph DB](https://github.com/memgraph/memgraph) | Graph store candidate; no extra server installed |
| [Graphiti](https://github.com/getzep/graphiti) | Time-aware graph memory; upstream documents optional embedded Relate backend (Python 3.11+), investigate for phone rather than adding server; not installed |
| [Sigstore](https://www.sigstore.dev/) | Official [documentation](https://docs.sigstore.dev/) checked for identity signing and transparency logs; no signing, no public upload, no tool installed |
| [in-toto Witness](https://github.com/in-toto/witness) | Build provenance and attestation reference; not installed |
| [immudb docs](https://immudb.io/docs/) | Verifiable change history design reference |
| [immudb code](https://github.com/codenotary/immudb) | Alternative immutable database, not installed; keep current local storage |
| [LangGraph Studio announcement](https://www.langchain.com/blog/langgraph-studio-the-first-agent-ide) | Historical interface reference, no copied UI |
| [immudb database docs](https://immudb.io/docs/immudb/) | Database verification concepts; no server added |

Registry tests: isolated PyPI binary-only download for graph-of-thoughts, graphiti-core, gpt-researcher, sigstore all no matching distribution here. Direct release HEAD for Memgraph, Witness, immudb, Cosign HTTP 403. No packages obtained or unsafe bypass attempted. No fresh package/closure/license security certification; no paid services or external writes of research data.

## Evidence graph design and proof

Exact case/scope, typed SOURCE/PASSAGE/CLAIM/WORK IDs, bounded DAG, deterministic topological traversal, payload hashes and recursively bound dependency hashes. Reject missing parents, cycles, wrong scope, reverse-layer dependency, duplicate IDs, wrong old checkpoint. New snapshots cannot silently replace old trusted roots. Amended document invalidates its dependent passages, claims and reports, but not similarly named neighboring document. Rebuild order deterministic, removed descendants marked stale. 100 input/dependency ordering permutations reproduce the root. A hash proves only identity relative to a trusted prior checkpoint, not authenticity or semantics. No raw thought/scratchpad exposure, no LLM calls, no actual legal data, no storage migration, no release approval. Graph is evidence-dependency testing, NOT complete implementation of GoT, Sigstore, Witness, Graphiti or immudb.

## Offline delivery

Bundle filename: SoftwareFactory_Offline_Candidate_v4.pyz (75745 bytes). SHA-256 af5491e135cebc8e42d065525ba7cd45a64ec0b995603bd5c2d5848030373762. Manifest SHA-256 012c8c21995cb39b9d6843a3944257a584aa651640873fec9da5fc91806485db. Manifest [offline-stage-manifest-v4.json](offline-stage-manifest-v4.json). Launcher is in quality/offline_bundle_launcher_v4.py, separate from staged code. Artifact created and verified locally; saved for owner download. Exact local bundle tested by running with fresh target using existing Python 3.12.16 / installed optional tools. 148 tests, zero skips, no release authorization. Duplicate target failed and preserved receipt. No registry downloads, no network server, no credentials, no live overwrite. Default new path inside ~/factory-candidates; will not overwrite existing directories. Optional missing dependencies on phone may cause failures/skips; the launcher treats even skips as BLOCK. A separate trusted checksum or signature must be checked before running; bundle self-check is not signer authentication. Actual Android and user's server NOT CHECKED. No production install claimed.
