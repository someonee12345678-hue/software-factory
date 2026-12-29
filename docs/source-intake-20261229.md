# Source intake — 2026-12-29
Official project pages / READMEs screened; not a dependency installation or licence/security
audit. Duplicates collapsed. All vendor performance and production suitability NOT CHECKED.
Do not install speculative packages just because a link was supplied.

| Source | Decision / control to evaluate |
|---|---|
| https://github.com/Azure-Samples/Legacy-Modernization-Agents | Modernization parity regression, not automatic Rust rewrite |
| https://github.com/restatedev/restate | Durable execution, idempotent retry; evaluate existing queue first |
| https://runreveal.com/faq | Structured local security receipts; don't send private logs |
| https://github.com/MrChadMWood/rustflow | Research only; requires external scheduling/compute |
| https://github.com/yunis-du/actflow | Research embedded event-driven workflow; no installation |
| https://v2.tauri.app/ | Candidate Rust GUI shell, Android compile/runtime NOT CHECKED |
| https://capacitorjs.com/ | Alternative web-native wrapper |
| https://expo.dev/ | Alternative React Native tooling; cloud costs/terms NOT CHECKED |
| https://github.com/emilkowalski/vaul | Unmaintained per README; avoid new dependency |
| https://konstaui.com/ | Mobile UI reference |
| https://docs.swmansion.com/react-native-reanimated/ | UI animation if React Native chosen |
| https://docs.swmansion.com/react-native-gesture-handler/ | Gesture behavior if React Native chosen |
| https://github.com/neondatabase/electric | Postgres sync read path; defer for phone-local architecture |
| https://github.com/powersync-ja/powersync-js | Evaluate offline sync only if required |
| https://github.com/rocicorp/mono | Explore sync architecture; no new backend |
| https://github.com/garden-co/jazz | Collaborative local-first data; evaluate privacy |
| https://automerge.org/ | CRDT reference; never merge legal facts or approvals automatically |
| https://yjs.dev/ | Collaborative UI only, not authority |
| https://github.com/loro-dev/loro | CRDT alternative |
| https://github.com/automerge/automerge | Implementation reference, same project as site |
| https://github.com/bytecodealliance/wasmtime | Capability sandbox candidate; filesystem/network deny and limits required |
| https://docs.rs/wasm-sandbox/latest/wasm_sandbox/ | Research only; library security NOT CHECKED |
| https://github.com/screenpipe/screenpipe | Defer continuous screen capture; privacy/consent risk |
| https://github.com/KarSri7694/Ambient-AI | Research only; no passive capture enabled |
| https://github.com/LowEntropyAI/awesome-proactive-ai | Discovery list only |
| https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue | Merge queues aren't a replacement for authoritative branch restrictions |
| https://docs.mergify.com/merge-protections/auto-merge/ | Research; no additional automation until authority separated |
| https://kodiakhq.com/ | Same; no bot as security boundary |
| https://github.com/bors-ng/bors-ng | Deprecated per README; do not adopt |
| https://github.com/pascalgn/automerge-action | Automation, not enforcement; defer |
| https://github.com/googleapis/release-please | Version/release notes only; independent evidence still required |
| https://goreleaser.com/ | Packaging for Go if needed |
| https://github.com/axodotdev/cargo-dist | Rust packaging candidate |
| https://forgejo.org/ | Preferred self-hosted Git candidate; server not installed |
| https://woodpecker-ci.org/ | CI candidate; retain existing queue |
| https://github.com/go-gitea/gitea | Alternative Git forge |
| https://github.com/woodpecker-ci/woodpecker | Implementation reference |
| https://github.com/forgejo | Organization source discovery |
| https://www.min.io/ | Object storage defer; licence/deployment NOT CHECKED |
| https://garagehq.deuxfleurs.fr/ | Alternative object storage defer |

Implemented now: isolated exact-transition Git release gate and actual synthetic Git
push tests. Other entries are research/adoption candidates only. No migration,
database replacement, capture, sandbox or new dependency added.
