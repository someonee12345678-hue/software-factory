# Factory staged installation and policy intake — 2026-12-29

ID SF-H14 · ASK install all previously passed candidates and evaluate ten unique links (OPA supplied twice).
DID read rules/ledger, compare exact GitHub bytes, install isolated candidate package and test installed imports from outside checkout.
RESULT 17 quality modules, 16 test modules, 2 package initializers; 122 passed, zero failures/errors/skips in targeted installed tests. Native Poppler 3/3 synthetic text pages; native Z3 12/12 expected abstract scenarios. Entire available source unittest discovery 205 attempted: 202 pass, 1 fail (Android-only Tesseract path in Linux), 2 import errors (pytest missing). OCR fidelity and full CI still not cleared. No production authorization.
CHANGED add-only policy checker/test plus this receipt. UNDO discard isolated directory; do not revert unrelated work.
SOURCE exact pinned code c2abf0460ff60249f231372177387e701df439de; main base ab196b9591d2272a867dfa368b2d00bdc5a8fda4; prior source intake reports in docs.
OPEN actual owner's host not attached; existing factory-job #7 open with zero comments when checked; production incident #6; full dependency closure, release and independent audit NOT CHECKED.
NEXT existing runner completes #7 first; then stage the full manifest on actual host with the same checks. No second queue or live activation.

## Source intake (official project repositories opened)

| Project | Role | Decision |
|---|---|---|
| [Pydantic AI](https://github.com/pydantic/pydantic-ai) | Typed model adapters | Candidate; preserve provider-independent contract, NOT installed |
| [LangGraph](https://github.com/langchain-ai/langgraph) | State graph | Candidate adapter, not separate queue; NOT installed |
| [Qdrant](https://github.com/qdrant/qdrant) | Vector search server | Optional backend; exact document identity stays mandatory; NOT installed |
| [HyperFrames](https://github.com/heygen-com/hyperframes) | Programmatic HTML video | Prior candidate; fixed FFmpeg local renderer staged instead; upstream NOT installed |
| [Remotion](https://github.com/remotion-dev/remotion) | React-based video | Reference/optional adapter; upstream notes special licensing, exact applicability NOT CHECKED; NOT installed |
| [LiteLLM](https://github.com/BerriAI/litellm) | Provider gateway | Future optional adapter; do not start gateway; NOT installed |
| [Open Policy Agent](https://github.com/open-policy-agent/opa) | Policy decisions separated from dispatch | Highest-value new design: offline exact-match synthetic-only checker added; OPA binary NOT installed |
| [FastEmbed](https://github.com/qdrant/fastembed) | Local embedding runtime | Benchmark later with Qdrant; model weights and correctness NOT CHECKED; NOT installed |
| [Temporal](https://github.com/temporalio/temporal) | Durable workflow recovery | Reference for recovery; no replacement of existing queue; NOT installed |
| [Hatchet](https://github.com/hatchet-dev/hatchet) | Durable tasks / DAGs | Alternative to Temporal; reference only, don't run both; NOT installed |

Source review not package audit. No package release pins, transitive CVE clearance, or third-party service deployment. No money spent. Direct PyPI binary-only download for pydantic-ai, langgraph, qdrant-client, litellm, fastembed, temporalio, hatchet-sdk returned no matching distribution in this environment. npm registry metadata requests for remotion and hyperframes HTTP 403; direct release HEAD for OPA, Qdrant, Temporal, Hatchet HTTP 403. No external files obtained; no forced install. The user host may differ.

## Policy candidate

Exact pinned policy bytes and tool descriptor digest, externally supplied project/run and data class, explicit resource identity, strict schema, default deny. Rejects cross-project, lookalike resource, tool shadowing, schema change, network/write, non-synthetic data, malformed JSON, policy drift. A POLICY MATCH ONLY is never permission to execute. Argument-to-resource binding, caller identity, operating-system sandbox, actual network isolation and dispatch wiring remain NOT CHECKED. This is not OPA itself, not a new system gate and not a security certification.

## Isolated install manifest

Source ref for all rows c2abf0460ff60249f231372177387e701df439de. Paths at repository root are not all in the same layout: map each exact source to a fresh package directory named factory under an isolated environment. Never install the branch as-is, overwrite live files, run install_factory.sh, change main, or start services. All 35 files compared byte-for-byte to GitHub. Python 3.12.16, existing Pillow 13.0.0, native FFmpeg and Poppler/Z3, no external downloads. Python 3.11 and Android NOT CHECKED.

| Source path | Destination relative to package factory/ | SHA-256 |
|---|---|---|
| `factory/quality/architecture_drift.py` | `quality/architecture_drift.py` | `2936d897e5ce888a862e99ee2cec200a79cdf7caf401e78354a16cd2fcb05827` |
| `factory/quality/dependency_admission.py` | `quality/dependency_admission.py` | `2b3b64dda677fa8b598a9641d2bb0d80a2047c6bbb88dda8fb7a21dd19789185` |
| `factory/quality/document_read_receipts.py` | `quality/document_read_receipts.py` | `65623d48302832f8f67b07839a80f02126b47d2c29664d506cbf865814a3f1ab` |
| `factory/quality/formal_protocol_lab.py` | `quality/formal_protocol_lab.py` | `6e7498b40b52e8a94c9e09b991535cae71a204e19416559f9dab919fe56e5054` |
| `factory/quality/independent_release_hook.py` | `quality/independent_release_hook.py` | `bd4941ca6571a80dd9ff05c8d973bf767c7ddbffa1b007c3d1143aeeb92b4902` |
| `factory/quality/mcp_tool_snapshot.py` | `quality/mcp_tool_snapshot.py` | `5686128945579986433bd71438c33dcb5551d5ce7b55becfed0144d23a5b5a42` |
| `factory/quality/native_pdf_smoke.py` | `quality/native_pdf_smoke.py` | `528bb0faded73f965536aafcf9f929dfa4dc63d5c2ed21bc30333a4d1df61392` |
| `factory/quality/photo_backend_contract.py` | `quality/photo_backend_contract.py` | `c19b9b0606f803c4d9155f7f9fca4c595d91a650b4ed25124bec80801ab3d13e` |
| `factory/quality/photo_workflow.py` | `quality/photo_workflow.py` | `e3213af69bd64881a560d50c57a7c60bd67f578448873a6a70fd55667548f9ef` |
| `factory/quality/portable_build_proof.py` | `quality/portable_build_proof.py` | `26c360da50adcb847cdaf5defcbf6a3a55309cf7fb9342db1c8dc9ab6e0142c8` |
| `factory/quality/sqlite_restore_drill.py` | `quality/sqlite_restore_drill.py` | `897fa302c3d2f0271d0341ef9436670b0f2a539feb3b2361dae26b421c55c806` |
| `factory/quality/stream_replay.py` | `quality/stream_replay.py` | `7956955c4383f31ad12cfac021967ee462308d4d37b4de07a064c2637f3f1803` |
| `factory/quality/typed_source_claims.py` | `quality/typed_source_claims.py` | `6dedabbbbaf14d648c434c099273ac96df7cd709b6873ad9fc431449617c29ad` |
| `factory/quality/voice_input_smoke.py` | `quality/voice_input_smoke.py` | `2caeca8107026d87cf6caac122c5b96686fc7b281a8d19569bba21acdd7a64dd` |
| `factory/tests/test_architecture_drift.py` | `tests/test_architecture_drift.py` | `f0562e05a62331b31546abf8982f7a635a59b766f65b703073836e4fb73eb480` |
| `factory/tests/test_dependency_admission.py` | `tests/test_dependency_admission.py` | `a9ffb16a3d94055edac202fa41dda86805f96af6d171dc18c8a480af01e4761b` |
| `factory/tests/test_document_read_receipts.py` | `tests/test_document_read_receipts.py` | `55abb8b1da6c1684a83382afbc7fefb18962ac20a492986a881c019709a66122` |
| `factory/tests/test_formal_protocol_lab.py` | `tests/test_formal_protocol_lab.py` | `6134ff53102961c9e01ebaa38d669e289abdb4030f482829a3603e17b7b1d1a5` |
| `factory/tests/test_independent_release_hook.py` | `tests/test_independent_release_hook.py` | `561917b464b80454c59c9bd706d1c837c758a4bb28696f7b7a834c58820f12cd` |
| `factory/tests/test_mcp_tool_snapshot.py` | `tests/test_mcp_tool_snapshot.py` | `e8b98ca7accda0dac89e943e84fb0e2cc9fd10ce41af94a8ab1cbfaa8bbbf014` |
| `factory/tests/test_photo_backend_contract.py` | `tests/test_photo_backend_contract.py` | `d95ad2453ef4c8254f09326d235dc32c1aa07de7f7b1d925a6e28893ef699f5a` |
| `factory/tests/test_photo_workflow.py` | `tests/test_photo_workflow.py` | `062c20636ebfd79b4a24405d3a3c45694d34f90e9aa8505b86734b7db38433ba` |
| `factory/tests/test_portable_build_proof.py` | `tests/test_portable_build_proof.py` | `bdd88bf77ba94d2ce3f2da7e5417b6fc5e3d036a045dc685e1b832cfefb8b3d2` |
| `factory/tests/test_sqlite_restore_drill.py` | `tests/test_sqlite_restore_drill.py` | `f37605c00cd1ab5cc47ce0cbae5321bbfaf1a7cb5b7acbb5ca8bd032c237df4a` |
| `factory/tests/test_stream_replay.py` | `tests/test_stream_replay.py` | `e31d141abf7eac0701324038c1821b9171528120a9a611baebbfef69a99fd03d` |
| `factory/tests/test_typed_source_claims.py` | `tests/test_typed_source_claims.py` | `b3aacbc05dffaba0844b56356ce2edea7cb66697cf72df3518ca15c11ab6288f` |
| `factory/tests/test_voice_input_smoke.py` | `tests/test_voice_input_smoke.py` | `b74a92c94ca54a1e482457137dbcf53b3f454f81f22216767de65c0dc71b027e` |
| `quality/caption_timeline.py` | `quality/caption_timeline.py` | `003258db1cc324013037386803760ef1d3805f056d4d4d435a576b2a7c2a3641` |
| `quality/video_storyboard.py` | `quality/video_storyboard.py` | `a4ed31cd4fe7f65fedb941aba04ff25995d58bea97fb98cebdaa795612e92716` |
| `tests/test_caption_timeline.py` | `tests/test_caption_timeline.py` | `181885b2b829d2b9551433cb8d02c1d0e09b3be457911f8bb67e4b796a44829b` |
| `tests/test_video_storyboard.py` | `tests/test_video_storyboard.py` | `dd81dc4b2de1010b03780cef34f714464c015be1ab70982ab0bcdbdf5fe74ed8` |
| `quality/tool_policy.py` | `quality/tool_policy.py` | `0b3b008fddd6dfd247dc9261d0ac189bc934ab52f7f01b6a266356d333ce58c8` |
| `tests/test_tool_policy.py` | `tests/test_tool_policy.py` | `9dc8bc4aa608b880e72dd3e74b757010b0968ffd623a8d1d54925a5433d8f8a5` |
| `__init__.py` | `__init__.py` | `50d059eb8d62b88bfb9277409b4ca1e145a0cb949e8dc777102061531790a36a` |
| `tests/__init__.py` | `tests/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

## Host procedure

Only after current #7's own pinned task completes and an independently authorized runner can identify its actual host: new isolated directory/venv; validate exact source hashes; copy only manifest; verify imports from staged location; run all 16 test modules (122 targeted tests on this host), then synthetic native PDF and Z3 checks if installed. Any failure, skip or unknown is explicitly recorded. Keep disabled from production, no credentials or real case/media inputs, no external spend. Do not treat a passing sandbox as a green full release. Record actual host type, source ref, hashes, Python version and all results; rollback by removing that isolated candidate only. Independent reviewer, release gate #6 and full CI remain necessary. The local receipt is not server proof.
