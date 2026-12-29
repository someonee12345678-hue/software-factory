# Portable factory stack — candidate decision record, 2026-12-29

Objective: eliminate GitHub as a single point of release authority, preserve the
existing Factory queue and APIs, and make each release independently reproducible.
No new accounts, services, keys, paid compute, or live settings. Synthetic data only.
All 21 URLs screened at project pages/README/docs level; previous entries retained.
Selection is a design decision, not measured superiority, licence clearance, or deployment.

| Source | Decision / feature | Fit / limitation |
|---|---|---|
| https://github.com/woodpecker-ci/woodpecker | SELECT first self-hosted CI adapter; previously recorded | Execute checks for existing queue; no second authoritative intake |
| https://github.com/concourse/concourse | REFERENCE explicit resource inputs and outputs, containerized tasks | Duplicates scheduler; avoid deploying alongside Woodpecker |
| https://github.com/jenkinsci/jenkins | BACKUP mature automation/plugin ecosystem | Java/plugin maintenance; not preferred first install |
| https://github.com/dagger/dagger | SELECT portable build recipe/engine candidate | Local and CI parity; engine/runtime integration NOT CHECKED |
| https://buildbot.net/ | REFERENCE distributed build-worker reporting | Overlapping scheduling; no separate master now |
| https://zuul-ci.org/ | SELECT exact integration and cross-project dependency gating principle | Implement exact-base check now; multi-repo transaction still NOT CHECKED |
| https://radicle.dev/ | EXPERIMENT peer-replicated Git backup | Official platform list excludes Android; no private project broadcast |
| https://github.com/git-bug/git-bug | REFERENCE offline issues and conflict history | GPL-3.0 project; no imported code; current queue stays authoritative |
| https://dagger.io/ | SELECT same Dagger engine; not a second service | Cloud offering optional, not used |
| https://earthly.dev/ | REFERENCE centralized policy enforcement; site currently focuses on Lunar | Build-tool availability and commercial terms NOT CHECKED; no subscription |
| https://nixos.org/ | SELECT pinned, reproducible build environments and rollback | Separate Linux worker; Nix does not by itself guarantee identical outputs |
| https://github.com/radicle-dev | EXPERIMENT same Radicle project, upstream discovery | Not a separate dependency |
| https://github.com/jj-vcs/jj | REFERENCE experimental Git-compatible worker history | No replacement of production Git or approval history |
| https://forgejo.org/ | SELECT authoritative self-hosted Git candidate; previously recorded | Actual admin/access, storage, and independent release enforcement NOT CHECKED |
| https://forgejo.org/docs/v17.0/admin/actions/registration/ | BACKUP Forgejo-compatible runner registration | Don't enable both CI engines by default; no registration credentials handled |
| https://docs.github.com/en/actions/reference/runners/self-hosted-runners | BACKUP existing GitHub workflow compute | GitHub remains control plane; does not fix private branch bypass; pricing NOT CHECKED |
| https://docs.docker.com/engine/install/ | SELECT optional Linux worker runtime | No Docker socket to candidate jobs; rootless/VM isolation and egress restrictions must be tested |
| https://fly.io/ | DEFER remote VM alternative | Usage-priced compute; no paid spend |
| https://termius.com/ | REFERENCE phone-friendly SSH/SFTP and host inventory | Android app exists; do not collect credentials or use cloud sync by default |
| https://workingcopy.app/ | REFERENCE offline Git UI, review and conflict resolution | iOS only; borrow interaction concepts, not code or interface |
| https://holzschu.github.io/a-Shell_iOS/ | REFERENCE mobile terminal/files/WASM | iOS only; Termux remains phone runtime |

## Chosen architecture and contract

One logical factory queue -> one candidate job -> frozen recipe / exact integration tree
-> disposable worker -> checks and artifact -> independent second release verification
-> external authority -> previous exact-transition pre-receive hook -> immutable release.

- GitHub stays as a collaboration mirror / optional worker trigger, not trusted release
  authority. Forgejo is the proposed private authoritative Git service. Initial cutover
  needs a separate verified host and explicit rights; never silently repoint.
- Woodpecker is the preferred CI adapter. Dagger is a possible runner-local build
  implementation, not a scheduler beside Woodpecker. Nix pins compiler and package inputs
  if supported. Start with existing local worker and use portable contracts before adding
  services. No runner registration, Docker installation, host or database change yet.
- The existing one queue owns lease, idempotency, cancel, timeout, retry, uncertainty,
  and terminal state. CI cannot generate independent jobs via arbitrary repo pushes.
- A protected release requires exact base, candidate commit, candidate tree, recipe hash,
  explicit required tests, two authorized distinct worker identities and matching artifact
  bytes. A changed base requires rebuild and fresh evidence. Double-build only release
  candidates, not every conversational or drafting job.
- Plain code decides; no AI is allowed to waive failed, skipped, stale or missing evidence.
- A runner name in JSON is NOT authentication. Receipts must arrive through independently
  authenticated channels controlled by distinct principals; candidate jobs cannot edit
  the policy, recipe, test suite, independent receipt store or release authority.
- Inspections are point-in-time. The final hook must recheck the exact Git transition,
  and deployment independently verify the authorized artifact digest. Current proof
  module emits no ticket, signs nothing, and always returns release_authorized=false.
- Build with denied egress, no secrets, no privileged containers/host socket, non-root,
  bounded CPU/memory/process/disk/time and ephemeral workspace. Docker alone is not a
  strong untrusted code isolation boundary; real VM/sandbox validation is pending.
- Record dependency graph and actual resolved toolchain inputs; pinned recipe hash alone
  does not prove the runner executed the recipe. Preserve evidence and artifacts locally.
- Backup: encrypted private Git bundles plus separately encrypted issue/workflow/queue
  records, followed by restore drills. Git mirroring alone is NOT backup. No Radicle
  publication or issue replication by default.
- Phone is GUI control, local lightweight worker and recovery, not a privileged runner;
  retain existing Termux and FolderWatch. No extra login or app required.

## Failsafes (candidate; not wired into live system)
| Failure | Detection | Safe takeover |
|---|---|---|
| GitHub fees/outage | health check/queue timeout | preserve job, route to local or approved Forgejo worker; no release |
| CI/worker offline | missing or stale receipt | wait for distinct approved worker, never manufacture PASS |
| Base ref changes | exact first-parent check | discard candidate evidence, rebuild |
| Artifact differences | independent byte hash | hold and investigate nondeterminism |
| Authority offline | no current exact-transition ticket | release blocked |
| Backup restore fails | hash or state mismatch in drill | keep current known-good store, hold cutover |
| Host unavailable | no trusted runner isolation proof | continue safe offline development only |

## Implemented and tested now
`factory/quality/portable_build_proof.py`: stdlib offline assessment for the exact Git
integration commit against current protected base; canonical policy hash; pinned recipe
digest; required unit/integration/negative/security test results; distinct named runner
and adapter/run IDs; age limit; observed SHA-256 and byte size of separate regular artifact
files; same-file/symlink/malformed/oversized rejection. No candidate code is run. It
rechecks base after hashing. Approval generation is deliberately NOT wired.

Run on a disposable source tree:
`python -m unittest factory.tests.test_portable_build_proof`

Ten test groups PASS in local synthetic Git repository: exact tree and two independently
generated Git archive outputs; failed/skipped/missing/extra checks; identity/policy
mismatch; stale/future/reversed time; changed bytes; same inode/symlink/empty; moved
base; wrong tree/parent; malformed JSON; malformed objects. Fixtures share the same
machine and account, so production independent runner authentication is NOT CHECKED.
Local evidence is not actual Dagger, Woodpecker, Nix or Forgejo execution.
Full pytest suite and demo remain NOT CHECKED for this branch. Not a green release.

## Next acceptance gate
Run the same immutable job in actual isolated Linux workers via chosen adapters; measure
successful completion and resource cost; attack wrong runner, policy edits, stale
results, replay, worker loss, partial output, concurrent merge and artifact substitution.
Perform encrypted restore drill; external reviewer validates exact source/artifact.
Only then wire authenticated evidence to release authority and protect the deployment
source. No live cutover until that independent gate and external review pass.

UNDO: no main/live changes; discard isolated candidate branch only after review;
previous release-hook commits remain recoverable in Git history.
