# Independent release gate — 2026-12-29

Candidate only, isolated branch. No live hooks, branch rights, server or deployment changed.
GitHub incident #6: PR #5 merged with failing checks. A PR bot or CI check cannot guard
against a principal permitted to bypass it. Keep GitHub as an untrusted candidate mirror;
use a separate self-hosted Git receiver or artifact authority for production.
Do not deploy from GitHub main, tags, candidate refs or arbitrary build artifacts.

## Verified locally
The real bare Git repository test exercises candidate push, missing receipt, FAIL,
expiration, duplicate approval, wrong target ref, writable receipt, symlink receipt,
approved exact update, unapproved next update, forced rollback, deletion,
atomic mixed transaction, and another approved exact update.
Run: python -m unittest discover -s factory/tests -p test_independent_release_hook.py -v

## Before actual installation
- Separate OS accounts: builder gets only restricted Git transport; receiving service and
  reviewer own separate immutable gate/config and authority paths. Builder cannot write
  refs on disk, hooks, approval file, or parent paths. Pin Git and Python executable paths.
- Initialize protected refs under owner control; configure hook outside candidate control.
- Independent reviewer/CI verifies the exact Git commit + artifact digest and writes
  an atomic, short-lived approval of the exact old/new/ref transition. The hook checks
  the trusted file, not candidate-provided status. The hook is NOT a signature verifier
  and the label PASS is trusted only because of that externally enforced authority.
- Production deploys only independently attested artifact bytes, not an arbitrary
  build of approved source. Artifact/signature enforcement and separate-account
  adversarial test are NOT CHECKED. Existing GitHub Actions may still be bypassed.
- Test on a disposable mirror, then owner approves cutover. No new service installed.
- Local Git host has no licence fee but hosting, storage and administration may cost.
