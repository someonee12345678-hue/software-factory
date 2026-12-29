# Offline staging, MCP and host blockers — 2026-12-29

ID SF-H15 · ASK install passing components, trace actual factory pointer, evaluate 29 links (24 distinct).
DID checked current rulebook, ledger, factory rules, factory README, installer and GitHub lane; traced Opencode issues 721, 699, 750, and 621; staged pinned local candidate via new offline installer, ran real MCP SDK and portable diagnostics.
RESULT 19 quality modules + 18 tests + 2 initializers (39 files, 165349 bytes) staged fresh; 134/134 tests actually run on installed copy, zero skips/errors/failures. 12/12 additional portable source-checkout diagnostics. Native MCP SDK 1.29.0, negotiated 2025-11-25, real stdio initialize/list/call/list, exact answer, bad input refused, schema unchanged. SDK emitted an incomplete lifespan field warning; no production gateway certified.
CHANGED add-only installer and tests, portable diagnostics, real MCP smoke/test, manifests v2/v3 and this report. UNDO discard isolated candidates only. Main, live processes and protected files unchanged.
SOURCE code pin 8efd7615c7f0ca8a1a0e37126932af6bebe8c9cf; exact manifest v3 SHA-256 2a180c5568c4711bf305fd388c58754eca19108a2492c5ff2e632330f9dcb945.
OPEN actual user's phone/server access NOT CHECKED; existing job #7 still open, only prior assistant continuation comment; full available suite 229 attempted, 226 pass, 1 Android Tesseract path fail, 2 pytest import errors. Prior OCR character accuracy failed. Bubblewrap present but isolation blocked by host. No release.
NEXT stage offline manifest on authorized actual host after #7's own pinned job; independent full CI, release incident #6 and actual host checks required.

## Found pointers and why the original installation was not completed

- [Opencode #721](https://github.com/someonee12345678-hue/Opencode-/issues/721): existing Factory v2 design lives on phone under ~/factory_v2/DESIGN.md; GitHub sandbox first and phone proot-distro fallback. The latest comment explicitly says Hermes does not take jobs (Dec 27). Do not dispatch to Hermes against that decision.
- [Opencode #699](https://github.com/someonee12345678-hue/Opencode-/issues/699): open issue documents missing factory GitHub-access wiring in the panel/phone installer. Latest main panel/app.py inspected, no FACTORY_GITHUB_TOKEN reference found. This supports a probable intake blocker, not a measurement of live configuration. No credentials were read.
- [Opencode #750](https://github.com/someonee12345678-hue/Opencode-/issues/750): planned remote MCP gateway to phone remains open and latest comment confirms Hermes not taking jobs. Endpoint deployment not evidenced.
- [Opencode #621](https://github.com/someonee12345678-hue/Opencode-/issues/621): earlier factory phone lane and GitHub polling work, closed; design is not proof of current actual process.
- Standalone factory README points to ~/factory/install_factory.sh, which kills/retire old handoff and is NOT suitable for additive staging. Its GitHub lane reads open labeled issue bodies, not comments, routes generic jobs, creates drafts only after evidence. No proof it performs host installation. Only the ChatGPT Linux execution environment was attached; no authorized phone/remote host connection exposed.
- **Workaround:** no package download required for our source. Offline installer reads trusted exact source snapshot and independently pinned manifest, rejects traversal, symlinks, duplicate destinations, changed bytes, existing target, or invalid schema. Copies only new files, no execution or activation; separate test run verifies installed copy. Source mapping resolves old nested factory/quality paths vs canonical quality paths. Receipt is not authority. This is not a security sandbox.

## New source intake

10 previous distinct links are already recorded in docs/staged-install-and-policy-20261229.md: Pydantic AI, LangGraph, Qdrant, HyperFrames, Remotion, LiteLLM, OPA, FastEmbed, Temporal, Hatchet. No duplicate services.

| Additional source | Role | Decision |
|---|---|---|
| [mcp-proxy](https://github.com/sparfenyuk/mcp-proxy) | stdio/HTTP bridge | Prefer one protocol bridge; actual local SDK round trip now works; upstream package not installed |
| [Lasso MCP Gateway](https://github.com/lasso-security/mcp-gateway) | plugin policy gateway | Reference for one gate, competing with AgentGateway |
| [Invariant guardrails](https://invariantlabs.ai/blog/guardrails) | guardrail concepts | Research reference; no production injection certification |
| [Invariant](https://github.com/invariantlabs-ai/invariant) | agent security checks | Candidate negative tests; no cloud or service deployed |
| [ToolHive](https://github.com/stacklok/toolhive) | managed MCP runtime | Optional server-side reference; requires container infrastructure for its local runtime; not installed |
| [AgentGateway](https://github.com/agentgateway/agentgateway) | agent/MCP proxy | Strong future unified gateway candidate; no second proxy |
| [Solo.io](https://www.solo.io/) | gateway ecosystem | Reference, not separate service |
| [Bubblewrap](https://github.com/containers/bubblewrap) | Linux isolation primitives | v0.12.0 already installed; actual unshare-all test failed NETLINK_ROUTE socket Operation not permitted. Do not relax isolation or use privileged workaround |
| [gVisor](https://github.com/gvisor/gvisor) | container application kernel | Server fallback candidate, runsc absent, not installed |
| [Arch Gateway](https://arch-gateway.com/explore) | routing | Exact page inaccessible, NOT CHECKED; no unofficial fork installed |
| [Apache APISIX](https://github.com/apache/apisix) | API/AI gateway | Alternative gateway, not another service |
| [AgentOps website](https://www.agentops.ai/) | observed agent telemetry | Reference, no account or upload |
| [AgentOps SDK](https://github.com/AgentOps-AI/agentops) | agent traces and costs | Optional local-redacted telemetry adapter; not installed |
| [Helicone](https://github.com/Helicone/helicone) | LLM observability | Reference for receipts, no external logs or server |

13 new supplied pages opened, one inaccessible. All 24 unique links retained across the two reports. Current package/license/advisory/closure verification NOT CHECKED. Binary-only PyPI downloads mcp-proxy, agentops, pytest each no matching distribution with zero retries; release URL HEAD tests for ToolHive, AgentGateway, gVisor, APISIX, Lasso, Invariant, Helicone all HTTP 403. No packages obtained. No duplicate runtime launched or paid spend. No attempt to bypass host isolation controls.

## Verification

- The 11 offline-staging tests cover corruption, pin, path escapes, duplicate keys, duplicate destination, illegal destination, symlink source/intermediate/target, non-execution and no overwrite.
- Real MCP smoke uses already installed SDK (not a downloaded third-party service), fixed synthetic stdio child, no network, no legal data and no exposed port. Actual invalid-value error tested. No remote gateway, authorization or resource sandbox claim.
- 12 portable diagnostics: five Publisher checks, six webhook checks, actual host Tesseract launch. They cover the functionality behind the two pytest-only test files and nonportable Android path, without changing the original checks or claiming that pytest passed. Tesseract OCR fidelity, Android and full release still NOT CHECKED/FAIL as previously recorded.
- Full 229 attempted, 226 pass; 1 fail, 2 errors. Targeted installed manifest 134 pass; source portable diagnostics 12 pass.
- Offline candidate independently staged in ChatGPT Linux workspace, Python 3.12.16; actual owner server NOT CHECKED.

## Host installation handoff within existing factory

Source snapshot at pin 8efd7615c7f0ca8a1a0e37126932af6bebe8c9cf. Manifest [docs/offline-stage-manifest-v3.json](offline-stage-manifest-v3.json) (separate commit af7fe31bc533cbfde039dfaefe022271a9286f1e) hash above, no self-reference. Source snapshot contains 39 explicit source paths. Trusted runner verifies installer/checker and manifest against reviewed pins; then invokes quality/offline_stage.py with trusted absolute local source root, a new absolute target outside source, local manifest path, and separately verified digest. Run manifest test modules from the staged package (not original checkout), record actual imports, all results including skips, and actual host type. The optional portable diagnostic tests require full source checkout, not part of the staged subset. Do not execute untrusted source, install new dependencies blindly, start a second queue, replace live software, or turn on a remote gateway. Host #7 staging is not confirmed by this report. Keep original job and its pin unchanged. Full activation requires independent review and green original checks.
