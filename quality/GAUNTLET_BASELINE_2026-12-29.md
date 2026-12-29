# Quality baseline — 2026-12-29

Source fixed to software-factory main merge commit 0b8e9e6aa991e3c2a4476b290b41d47065ad5678 plus the proposed additive diagnostics in this PR. Exact source files fetched from GitHub; synthetic fixtures in temporary directories. Local environment Python 3.12; no production job or customer data.

- PR #2 merged at 14:46:19 UTC with zero submitted GitHub reviews and failed Actions runs 52543998221 and 52544724062; main run 52544736659 also failed. Job steps are empty/unavailable, connector logs return BlobNotFound; direct browser access to run is denied (403). Exact CI cause NOT CHECKED. Merge commit author is owner account, committer web-flow; no proof which actor or mechanism initiated merge. APCCS has a separate repo-local gate, not evidence of enforcement here.
- Local selected unittest classes: 16/16 PASS (previous PR evidence, original property lab, new reference preflight); full pytest NOT CHECKED because pytest is unavailable here. Mock demo PASS with two packaged synthetic jobs and a failed-then-successful retry. Not a production build.
- Gauntlet: 50 named checks: 38 PASS, 12 FAIL; 15,360 deterministic receipt-property subcases (five fixed seeds, 3,072 per seed); no native coverage claims. All 12 candidate structural preflight cases PASS, existing publisher used on same 12 cases passes 7, fails 5. New preflight is not wired to production; this is a reference against the same authored cases, not an independent result.
- Loopback HTTP consumer contract: 8/9 PASS, rejects bad signature/duplicate/malformed JSON; wrong JSON text type accepted (FAIL).
- Playwright package discovered; chromium launcher exists but real binary is missing. Browser NOT CHECKED, Android hardware NOT CHECKED, Rust native fuzz NOT CHECKED. No tools installed or paid usage activated.

## Fix order
1. P0 queue: duplicate IDs accepted; corrupt state silently initializes empty; persistence fault swallowed; pop removes job before acknowledgement so process death loses it; webhook replay after restart accepted. Add atomic durable intake + leased running/ack state to the existing queue; persist dedupe and record explicit corruption; synthetic kill tests.
2. P0 publish: truthy string proof, meaningless rollback object, blank/null contents accepted, invalid second file leaves first file published. Validate whole candidate before any write and use staging + atomic release manifest/switch; verify actual rollback bytes and independent test evidence; single production publish path.
3. P0 policy: dot-prefixed protected path can bypass prefix check; truthy string proof accepted. Canonicalize changed paths against actual diff and require exact boolean proof before policy evaluation.
4. P0 HTTP: type-check text before enqueue; idempotence survives restarts, invalid input never consumes ID; bound request size/time.
5. P0 release governance: no more assuming green from merged state. Existing server must consume a trusted checker outside candidate, honor STOP, high risk owner tap, independent audit and exact head. Until enforced, do not claim release readiness.

Record 50 + 9 deterministic top-level checks, not 59 independent production tests. 13 distinct observed contract failures across suites. Do not turn a discovered failure into an expected passing assertion or delete the case. Fix it, then rerun the same harness and independent blinded corpus. UNDO: revert this additive PR via a new reviewed PR; prior source and production configuration unaffected.
