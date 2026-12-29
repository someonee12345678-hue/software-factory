# Agent verification and UI intake — 2026-12-29
Status: candidate, not production certification. No external packages installed, no new paid service, no real transcripts sent.

## Agent reference screening
README/source claims are NOT independently reproduced. Adopt controls, not whole agents.
| Reference | Decision |
|---|---|
| [agent-session-audit](https://github.com/bydradev/agent-session-audit) | Inspect observable receipts only; do not upload full project transcript to its external service. |
| [agent-witness](https://github.com/rioX432/agent-witness) | Direct/observed/inferred provenance and gaps; not proof of correctness. |
| [VerifyLoop](https://github.com/alebgl77/VerifyLoop) | External verifier, stop on no progress, fixed policy; no self-green. |
| [typed-loop](https://github.com/LeonTing1010/typed-loop) | Typed state, bounded progress and external exit status. |
| [agent-loop](https://github.com/ohitslaurence/agent-loop) | Reject model-emitted completion promises as release proof. |
| [agentdiff](https://github.com/sunilmallya/agentdiff) | Link commits to observable provenance; no private reasoning or transcript capture. |
| [ToolReplay](https://github.com/brandynfisher/ToolReplay) | Compare recorded tool envelopes; replay is not a new tool execution. |
| [proof-loop](https://github.com/LeoStehlik/proof-loop) | Freeze acceptance before building; separate verifier. |
| [reticle](https://github.com/reticlehq/reticle) | Real GUI outcome should be pass/fail/can't tell; run only on owned synthetic test device. |
| [consensus-rnd](https://github.com/ChronoAIProject/consensus-rnd) | Independent initial verdicts; agreement alone does not establish truth. |
| [keep-going](https://github.com/hanzhangzzz/keep-going) | Explicit bounded continuation; no unsolicited network sharing. |
| [Reddit thread](https://www.reddit.com/r/LLMDevs/comments/1y03x7p/built_a_strict_verification_loop_to_stop_coding/) and [topic](https://github.com/topics/agent-verification) | Discovery only; NOT CHECKED as implementations. |

Implemented in this candidate: durable claims, no replay after ambiguous side effects, atomic local manifest, typed positive and negative exit receipts tied to frozen criteria/head/artifact, hash-linked tool observation validator, strict path and boolean checks. Acceptance/trace verification is a pure utility, NOT YET wired to authenticated external verifier or an executing tool proxy; a shape PASS never authorizes release. Actual tool execution, memory behavior and real UI remain unverified.

## Interface references and adoption policy
| Reference | Candidate role / current status |
|---|---|
| [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp) | First-party README checked; isolate a synthetic browser profile, disable telemetry where supported; NOT installed. |
| [Impeccable](https://github.com/pbakaus/impeccable), [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | README examined; design critique only, never acceptance authority. |
| [Base UI](https://base-ui.com/), [React Aria](https://react-aria.adobe.com/), [shadcn](https://ui.shadcn.com/) | Prefer accessible primitives and inspect source; no automatic framework dependency. |
| [React Bits](https://github.com/DavidHDev/react-bits), [Magic UI](https://github.com/magicuidesign/magicui), [Animate UI](https://github.com/imskyleen/animate-ui), [Motion Primitives](https://github.com/ibelick/motion-primitives) | README examined; examples only; license conditions must be verified before copying (React Bits / Animate UI note Commons Clause). |
| [Penpot](https://penpot.app/), [Motion](https://motion.dev/) | Official sources examined; optional design and restrained motion, not required dependency. |
| [Aceternity](https://ui.aceternity.com/), [21st](https://21st.dev/), [Figma](https://www.figma.com/), [v0](https://v0.app/), [Subframe](https://www.subframe.com/), [Unicorn Studio](https://www.unicorn.studio/), [Spline](https://spline.design/), [Paper](https://paper.design/), [React Three Fiber](https://github.com/pmndrs/react-three-fiber), [Rive](https://rive.app/), [Theatre](https://github.com/theatre-js/theatre), [GSAP](https://gsap.com/), [Lenis](https://github.com/darkroomengineering/lenis), [Mobbin](https://mobbin.com/), [Context7](https://context7.com/), [Shadertoy](https://www.shadertoy.com/), [Codrops](https://tympanus.net/codrops/) | NOT CHECKED individually; reference queue, not shipped code. Context7 is docs/retrieval, not a GUI library. |

## Mandatory future UI acceptance (owned fixtures only; NOT CHECKED)
- 360 and 390 CSS-pixel phone viewports, landscape, keyboard open: no off-screen controls or horizontal overflow.
- Every visible enabled control performs its declared action; verify resulting state, not just a screenshot.
- Keyboard focus, screen reader labels, equivalent operation without gesture, contrast and 44px preferred touch targets; reduced motion.
- Clean baseline screenshots and explicit approvals for intentional differences; measured on phone/browser, not substitutes.
- No secret or real conversation in screenshots or tool logs. Local sanitized receipts retain hashes, schema version and results; no private model scratchpad.
- Fail closed on missing checks, missing devices, unresolved external side effects or stale evidence. No expensive animation until profiling supports it.

## Remaining blockers
Existing CI was red on the prior merged revisions. This candidate cannot certify branch protection, external runner, actual Android/browser, provider interoperability, OCR or watched-file crash ordering, host execution isolation, phone bridge lock/ack protocol, or GitHub draft evidence enforcement.
