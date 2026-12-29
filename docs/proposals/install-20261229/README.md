# Install and keep the tested candidate on GitHub

29 Dec 2026. Not live: the workflow only installs and tests a copy.
For issue #7; release incident #6 stays open.

## Why the runs failed
All 13 runs of "Factory release checks" were refused before a machine started: 0 steps, no runner. GitHub's note on job 162614506228 is "The job was not started because recent account payments have failed or your spending limit needs to be increased." The logs are missing (404) because no job ever ran.

## What would still have failed
On Python 3.12 with the workflow's own commands, `main` at ab196b9 fails its test step:

1. `tests/conftest.py` put `factory/` itself on the import path, so `factory/queue.py` hid Python's own `queue` and the tests couldn't load. Repaired on this branch.
2. `test_high_risk_path_escalates` expected the review message for `security/`, which has been fully protected since a2f5691. The branch tests both rules: `security/` is protected, and another high-risk path needs the other company's review.
3. `test_real_tesseract_binary_exists` accepted only the phone's path. It now uses the same lookup as the program and still fails when Tesseract is missing.

With those, the whole step passes in a rehearsal: 128 tests, the demo and the receipt check. GitHub's own run: NOT CHECKED. `factory-release.yml` now adds the one line that installs Tesseract there.

## Approved
The owner said yes on 29 Dec 2026 to `.github/workflows/factory-install.yml`, `.github/workflows/factory-release.yml` and `tools/install/`, with one exception for CVE-2026-137940. The start button appears once they are on `main`.

## How it meets the list
| Asked for | How |
|---|---|
| Manual activation | Start button only, on `main`, from the owner's account. Bots that use that account can press it too. |
| Pinned versions and checksums | Actions by commit; packages by version and SHA-256; the candidate by commit and manifest SHA-256 |
| Isolated execution | A fresh machine; tests and fuzzing run with no network, no keys and an empty environment |
| Dependencies and licences | pip-audit and a licence list; an unknown licence stops the job |
| Security, fuzz, regression | bandit (serious findings only), 20,000 damaged manifests, 148 tests with no skips allowed |
| Receipts | `install-receipt.json` and `SHA256SUMS` |
| Storage that lasts | A numbered GitHub release that holds the bundle and its packages |
| Rollback | Releases are never replaced; go back by using an earlier number. No live system is touched. |
| Independent gate | A second fresh machine reinstalls from the kept files and tests again. It is not a second person or company. |
| Cost | 16 minutes at most per run, one run at a time, no paid services |

## Open
- **Pillow 13.0.0** is the newest version and has one known hole with no fix: CVE-2026-137940, a crash in ImageMath. Nothing in the candidate uses ImageMath. The owner allowed this one hole. The workflow stops if the candidate ever uses ImageMath, and any other hole still stops it.
- mcp moved from 1.29.0 to 1.30.0, because 1.29.0 has five known holes that 1.30.0 fixes. All 148 tests pass with 1.30.0.
- `retrieval_eval` (14 tests) is newer than manifest v4, so this installs without it.
- The repository is public since 29 Dec 2026, so `main` can now be locked. Until it is, a red pull request can still be merged (#6).
