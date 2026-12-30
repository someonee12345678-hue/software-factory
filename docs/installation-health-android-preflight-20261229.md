# Installation health gate and Android preflight
2026-12-29 Vancouver. Candidate-only. No production deployment or approval.

## Evidence
- [Phone receipt #136](https://github.com/someonee12345678-hue/Workflows/issues/136): bridge Python 3.14.6 and native Termux Python 3.14.11 resolve to different executables. Bridge distribution metadata cannot see pip, cffi, cryptography, Pillow, pydantic-core or rpds-py. Native Python sees pip 26.3.1, cffi 2.1.1, cryptography 51.0.1, Pillow 13.0.0, pydantic-core 2.50.5; rpds-py absent. Metadata visibility is not runtime import compatibility.
- uv native package candidate 0.14.0, absent. apt simulation exit 0 proposes one new uv package and no replacements/removals. pipdeptree apt candidate not found. No apt changes.
- [Native uv isolated stage job #137](https://github.com/someonee12345678-hue/Workflows/issues/137): dispatched; check actual receipt separately. No live installation authorized by this document.

## Protection gate
quality/installation_health.py compares independently collected receipts for all declared pre-existing programs, shared package inventory, platform, and exact candidate runtime, dependency and probe hashes. Both baseline and final health must pass. Missing, unknown, changed, extra or failed records block. Test hashes must describe stable probe definitions and normalized outputs, not volatile timestamps or credentials. All results deny execution and release authority; caller must independently authenticate source, freshness and completeness, and cover unregistered programs and shared files. No health probe or rollback executor implemented here.
- 17 new synthetic health cases passed; with original 17 planner cases, 34/34 on local test workspace.
- Real app health, native package integrity, complete CI, review, activation and rollback NOT CHECKED.
- Never reinterpret a permitted isolated staging add as a permitted shared apt mutation. Shared additions require separately reviewed baseline and change path.
- UNDO: candidate code/tests only; discard the candidate branch additions. Existing releases and production phone services untouched.
