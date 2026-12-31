# Factory automatic catalogue staging (queue #7)

This is not a second queue or permanent service. It executes isolated staging work
for the existing Factory GitHub issue #7. The original manual runner is unchanged.
No live activation; release incident #6 remains open.

## Admission
- An append-only manifest under admissions/ is triggered by a main push.
- After initial protected approval, the existing owner-authenticated connector may
  post a new comment on issue #7 with first line FACTORY_ADMISSION_V1, then a JSON
  array of 1-3 reviewed manifests. Ordinary comments and comments from other users
  do not stage anything. Edited comments are not accepted. The event snapshot and
  normalized manifest are the exact inputs. Never put keys or case data here.
- Each entry contains schema=1, package, numeric stable version, official PyPI
  release URL, import module, probe (import-only or z3-sat-unsat) and locks
  (name/version/sha256 for every wheel including dependencies). See z3-solver example.
- Unknown fields, missing locks, duplicate IDs within a batch, non-owner comment,
  existing manual version pins, deleted/changed records and oversized batches fail closed.
- A manual dispatch with an exact checked-in ID remains a recovery path. For a
  failed or interrupted issue job, rerun its original Actions run; do not blindly
  repost it. Separate owner comments are distinct events, not deduplicated across
  history; issue receipts are the record of which IDs already ran.
- The queue must be open and an open STOP issue prevents stage planning.

## Execution
Two independent standard public Linux runners per candidate; max two concurrently
within a run, three candidates per event, ten minutes per runner. Downloads are
binary-only, exact hash pins; installed packages are audited and run offline as a
separate unprivileged user without new privileges. Each gets its own environment.
Unknown dependencies, vulnerabilities and failed controls stop the candidate.
Import/ownership is a basic smoke test, not a comprehensive functional test.
Z3 also has a synthetic SAT/UNSAT test. No native Android claim.
No arbitrary command from the comment is interpreted. The stage has only
contents:read and no secret input. This is defense in depth, not a hardened
container boundary. Separate events can overlap; each needs its own isolated runner.

## Receipts and limits
A separate trusted receipt job independently verifies ZIP checksums, pinned wheel
bytes, paired copies, audit and dependency results without executing output. It then
creates an unpublished draft release containing the verified original ZIPs and matrix,
checks its draft status and asset digests, and writes the result to #7. Missing or
failed pair/archive blocks completion; partial drafts stay visible. The staging jobs
have no release-write permission. Only the trusted receipt job uses contents:write
for draft creation; no publish or activation command is present. Independent review,
full integration and live release remain separate gates. Draft archives remain in the
repository independently of the 30-day Actions artifact retention.
GitHub suppresses most workflow events produced with its own GITHUB_TOKEN; use the
existing owner-authorized connector comment or merge event, not new secrets. The
repo is public at planning time; if made private, stop and verify free usage first.
Do not bypass incident #6 or auto-merge prerequisites.

UNDO: revert only this protected automation proposal; old manual staging and all
earlier saved receipts remain unchanged. If a candidate is blocked, keep its entry
and the failure artifact/issue comment. Do not activate or delete the live system.

## Reviewed larger wheel manifests and fixed native pilot
Checked-in, reviewed wheel admissions support up to 64 pins. Owner-comment
admissions remain capped at 32. Existing size, batch, audit and offline limits
are unchanged. Larger manifests are not automatically admitted from comments.
The OPA 1.23.3 Linux amd64 static pilot is a separate fixed worker of queue #7,
triggered only by addition of its exact reviewed manifest on main. PRs run
unit controls only. Two independent runs check the official binary and checksum
asset hashes, scan known Go vulnerabilities with pinned govulncheck, then run
offline non-root policy controls. A separate job verifies the archives and
unpublished release bytes. This is not an Android install, a general native
installer, or a full security assessment (Go binary scanning cannot cover
every possible weakness). Other native candidates require separate reviewed
pins. No live program is launched, no server runs, no vulnerability waived.
