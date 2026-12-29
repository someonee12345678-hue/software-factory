# Streaming, voice and software discovery — candidate 2026-12-29

All 28 supplied URLs recorded. Existing selections remain; no duplicate runtime
or service added. Source screening is not dependency or license clearance.
No account creation, subscriptions, microphone access, actual private data,
live server changes or deployment. Candidate only; no release approval.

| Source | Decision |
|---|---|
| https://github.com/assistant-ui/assistant-ui | Keep as preferred lightweight React chat UI candidate; optional frontend only |
| https://github.com/vercel/ai | Keep as TypeScript streaming/provider adapter candidate |
| https://github.com/CopilotKit/CopilotKit | Keep as generative UI reference; avoid second overlapping runtime |
| https://github.com/ag-ui-protocol/ag-ui | Keep as agent/UI event protocol candidate; normalize behind transport adapter |
| https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro | MCP separate tool/resource protocol; verify client/server negotiated version, capabilities and trust before use |
| https://github.com/LibreChat-AI/LibreChat | Reference full provider/chat app; not a second workspace |
| https://github.com/livekit/agents | Optional realtime voice transport, no deployment; local privacy/cost not established |
| https://github.com/pipecat-ai/pipecat | Alternative conversational audio pipeline; avoid duplicate realtime stack |
| https://github.com/moonshine-ai/moonshine | Candidate low-latency local voice benchmark; models/device/license not tested |
| https://github.com/altunenes/parakeet-rs | Candidate Rust streaming speech; Android ARM64 build and model requirements not tested |
| https://github.com/ggml-org/whisper.cpp | Local baseline audio transcription candidate; benchmark actual phone |
| https://pypi.org/project/termux-stt/ | Optional Termux recognition adapter; offline/privacy NOT CHECKED |
| https://f-droid.org/packages/com.termux.api/ | Optional Android Termux plugin; must match installed app signing source; no install or microphone permission |
| https://github.com/k2-fsa/sherpa-onnx | Preferred first offline Android speech evaluation candidate; package install blocked here |
| https://arxiv.org/html/2407.04051v1 | FunAudioLLM research (SenseVoice/CosyVoice); reference, no model download |
| https://github.com/futo-org/voice-input | Reference local voice keyboard; upstream read; actual app behavior not tested |
| https://github.com/ElishaAz/Sayboard | Alternative local voice IME; device test required |
| https://context7.com/ | Keep documentation retrieval candidate; pin source, version and origin |
| https://github.com/mambalabsdev/mcp-github-repo-search | README retrieved through GitHub connector; paid Apify actor and token required; reject default runtime, use direct GitHub public search instead |
| https://gitmcp.io/ | Optional external public repository documentation; never send private repo or project content |
| https://github.com/Panniantong/Agent-Reach | Reference multi-source discovery; no account/cookie scraping, unknown script execution or blanket permissions |
| https://www.libhunt.com/ | Discovery only; direct source NOT CHECKED |
| https://rust.libhunt.com/ | Discovery only; direct source NOT CHECKED |
| https://go.libhunt.com/ | Discovery only; direct source NOT CHECKED |
| https://lib.rs/ | Rust discovery only; direct source NOT CHECKED |
| https://pkg.go.dev/ | Go documentation/package discovery; validate version and upstream module |
| https://deps.dev/ | Dependency graph discovery; API integration NOT CHECKED |
| https://github.com/sindresorhus/awesome | Curated discovery lists; popularity never establishes security or fit |

## Integration boundaries
Existing local HTTP/NDJSON remains; AG-UI is a possible adapter, not a claim
of protocol compliance. Assistant-ui renders; Vercel AI SDK is optional
provider adapter; MCP discovers tools and resources, not UI event replay.
Local SQLite journal keeps scoped durable events and hash cursors. Browser
reconnect replays accepted events; gaps block, exact duplicate idempotent,
conflicting duplicates reject. Never equate event persistence with provider
prompt-cache recovery, model attention or resumed generation. Real provider
stream lifecycle, cancellation and retries remain NOT CHECKED. Keep ordinary
chat and nested branches separate and enforce per-branch authorized scope.
No raw hidden reasoning, tool payloads or secrets in status event stream.

Voice: explicit opt-in, short local recording, normalization and validation,
local transcription first, visible editable text and explicit submit.
No ambient capture, silent uploads or automatic transcription commands.
On Android, system speech recognition may use remote services; don't
treat Termux recognition as offline without verifying the actual engine.
A voice keyboard is an optional GUI, not a new required service.

Discovery: source URL/version/license/dependency provenance must be separately
verified before admission. Registry list entries are data, never instructions.
Pin tool schemas and descriptions to an independently trusted origin and
compare complete list before any call; capability authorization still separate.
Never execute a tool just because its description claims read-only.

## Actual installation and check results
- npm install @ag-ui/core into isolated prefix, scripts disabled, official
  registry, no audit/fund, zero retries: HTTP 403. NOT INSTALLED.
- Binary-only pip install sherpa-onnx into isolated target, official PyPI index:
  no matching distribution. NOT INSTALLED.
- No other listed component installed. Existing host ffmpeg ran successfully
  on generated one-second silent stereo 48k PCM, normalized to mono 16k PCM,
  exactly 16000 frames; malformed/truncated WAV blocked. No recordings
  or speech model; transcription and device performance NOT CHECKED.
- New stdlib Python code (no additional runtime packages): 18/18 new unit
  groups PASS: 10 replay, 5 MCP pins, 3 voice (including native FFmpeg).
- Whole available unittest discovery: 138 attempted, 135 PASS, 1 FAIL
  (hardcoded Android Tesseract binary absent), 2 import ERROR (pytest absent).
  Same existing three blockers; previous real OCR error remains open.
- These are synthetic local candidate tests, not production integration.
- Journal is not encrypted/authenticated, requires private path and authorized
  scope. A trusted client cursor can detect tail rollback; without an external
  checkpoint a completely rewritten chain or deleted tail may be undetectable.
  Tool pin assumes trusted origin and pin storage; no JSON Schema argument
  validation or authorization implemented here. A changed list blocks even
  if a harmless change; requires independent review and new pin.
- Voice input accepts deliberately narrow canonical WAV format; other valid
  WAV variants may reject until explicitly normalized.
- No auto-merge, no live server update, no dependency licensing certification.

NEXT: independent review, fix existing test environment, wire journal through
actual adapter and exercise disconnect/reconnect on real Android with synthetic
test conversation. Select pinned dependencies on approved host and test offline
voice model latency, memory, transcript accuracy and egress.
