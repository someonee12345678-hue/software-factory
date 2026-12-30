# Installation manager: uv and pipdeptree admission
2026-12-29 Vancouver. Candidate branch; no production authorization.

## Selection
- [Astral uv](https://github.com/astral-sh/uv), [PyPI](https://pypi.org/project/uv/): preferred Python resolver and isolated installer. Use exact target interpreter, pinned artifact hashes, offline wheelhouse, no source builds at install, no automatic Python downloads, fresh environment only. Resolve in a separate admitted stage, then verify exact lock using the existing quality/installation_manager.py. Do not accept arbitrary requirements URLs, config files, paths or options from agents. No global sync, system pip install or automatic Python upgrades.
- [pipdeptree](https://github.com/tox-dev/pipdeptree): optional independent dependency graph inspector, explicit interpreter, structured JSON and reverse edges; warnings/conflicts must block admission. Not an installer. Keep it in a separate tooling environment; do not install into existing Hermes or Factory environments. Version and artifact admission, JSON schema and actual independent graph agreement remain NOT CHECKED. uv pip tree --invert and uv pip check provide first-party fallback, not independent validation.
- [Termux native uv recipe](https://github.com/termux/termux-packages/blob/master/packages/uv/build.sh): official Termux repository has a native build recipe (0.14.0 when inspected). [Upstream target discussion](https://github.com/astral-sh/uv/issues/14574) and [support policy](https://docs.astral.sh/uv/reference/policies/platforms/) distinguish Android from Linux arm64. Do not install generic Linux binary on Android. Recipe existence does not prove package availability on the owner's device.

## Real offline proof
Local Linux x86-64, uv 0.13.15, synthetic distributions only; 5/5 unittest controls passed (7.825s). Reproduce with python tools/install/test_uv_isolation.py; absent uv is a skip and NOT CHECKED, not PASS.
- Dry run changes neither test environment.
- Separate environments hold mutually incompatible versions; reverse tree identifies dependent; uv pip check passes on new environment.
- Inconsistent lock, incorrect artifact hash, and unavailable wheel each fail without changing candidate or existing package inventory.
- Existing environment package list is compared after each case. This is not a runtime check of real Hermes or other programs, nor a proof of filesystem or OS isolation.

## Next admission gates
1. Read-only Termux check: resolve interpreter mismatch already observed; query actual installed uv and apt candidate; simulate exact native package addition with no upgrades/removals. Keep shared system state unchanged until approval and baseline.
2. Verify approved uv binary/runtime and pipdeptree artifacts in sandbox; repeat offline controls on Android using target interpreter. Compare machine-readable pipdeptree graph against independent metadata observations and uv check; reject missing dependencies, unknown edges, conflicting versions and incomplete graph.
3. Integrate with one Factory queue and existing planner. Add per-program lock, runtime/native dependency records and before/after health tests, egress and filesystem sandbox, approval and reversible activation. No package manager is a security sandbox. No claim that the complete manager is integrated or live.
4. Keep release incident #6 open; no protected files, live services, shared packages or production routing touched. Rollback for this addition is removal of the two candidate branch files; no phone changes occurred.
