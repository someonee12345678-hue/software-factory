# Experimental factory quality lab

This is a separate owner-run diagnostic, not a new intake lane or merge gate.
Run `python -m factory.core.quality_lab` from the directory containing the
factory package. It uses no provider API, external job, secret, or network
request. It checks presence of selected tools, runs deterministic property tests
against the exact-head PR receipt inspector, and tries a fixed dependency-free
Rust compilation when a real compiler is already installed. Missing tooling
returns NOT CHECKED; a failed check never returns green. Compiler smoke success
does not prove that a real project built, and PR receipts do not constitute
independent review or merge approval.

The optional rust-smoke kit is the basis of a native build job. Use an approved
toolchain, lockfile, isolated runner, offline compile and exact revision receipts.
The cargo-fuzz example requires preprovisioned dependencies and has not been run.
Do not execute outside code on a host without real filesystem/network isolation.
LibAFL and ClusterFuzzLite are future per-project integrations, not installed.
Rex/Ladybird have separate build profiles and are not connected.

The existing Python MVP continues to produce mock artifacts for its demo. The
pipeline now labels the proof scope and reports independent review as NOT CHECKED
instead of inventing a passing review. An explicit native language or unknown
quality profile is refused before generation; upstream intake propagation and
native job integration are still pending. Never release mock artifacts as builds.

Sources: https://rust-fuzz.github.io/book/cargo-fuzz.html
https://github.com/AFLplusplus/LibAFL
https://google.github.io/clusterfuzzlite/overview/
https://ladybird.org/posts/adopting-rust/
