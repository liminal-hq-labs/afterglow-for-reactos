# Progress

A phase log, newest first. Each entry says what is done and what is next, so a fresh agent can resume from this file.

## 2026-12-04 — CI changes gate

### Done

- A `Changes` job classifies a pull request's files with `scripts/ci-changes.py` (a rules table, none, targets or full) and gates `Build i386 (gcc, Release)`; documentation, scripts, art sources, Docker files and workflows skip the build (CI-1, CI-3, CI-4).
- `CI scripts` runs the classifier's and the gate's unit tests. `CI result` (`scripts/ci-gate.py`) is the one check to require: it fails on any failed, cancelled or wrongly skipped job (CI-7).
- Classified the real diffs: the art-sync, id-ranges and image branches all come out as no build.

### Not verified

- The gate and the `Changes` job on GitHub: they have not run yet. Whether a `labeled` re-run reads the new label is untested.
- Targeted builds: every build that runs is still a full build.

### Next

- Create the `full-build` label and, once `CI result` has run green, a ruleset requiring it (the owner).
- Per-module builds, then a boot smoke.

## 2026-12-04 — CI triggers

### Done

- `ci.yml` also runs on every push to `afterglow/**`, so the default branch's cache scope is written and every pull request starts from it (CI-5). Pull requests keep the `afterglow/**` base filter, now with label and ready events (CI-2). Concurrency cancels a pull request's own stale run and queues pushes (CI-6). `docs/ci.md` started.

### Not verified

- That the push run writes caches the next pull request restores: it needs a merge to the default branch first.

### Next

- The `changes` job and the `CI result` gate, then per-module builds and a boot smoke.

## 2026-12-04 — decision-id ranges

### Done

- Ported Quill's decision-id range registry: `docs/id-ranges.toml`, the generated `docs/id-ranges.md`, `scripts/check-ids.py`, `scripts/next-id.sh` and unit tests. Prefixes `ART`, `BOOT`, `SETUP`, `IMG`, `CI`, `SHELL` and `REL`; `AF-1` to `AF-10` are grandfathered and the `AF-` series is closed. Blocks 1 to 9 are reserved for `ART`, `BOOT`, `SETUP`, `IMG` and `CI`.
- CI job `Decision ids` runs the tests and the check.

### Next

- Each plan reserves its block with `scripts/next-id.sh` before it is written.

## 2026-12-04 — repository created

### Done

- `liminal-hq-labs/afterglow-for-reactos` created, public, standalone, seeded with ReactOS's full history. Branches `upstream/0.4.16` and `afterglow/0.4.16` (default) at the `0.4.16-release` tag, and the tag itself.
- Repository settings, topics and labels set as for the other Labs repositories, plus `upstream-sync`, `upstream-backport`, `patch-series`, `freeldr` and `overlay`.
- House files: README, SPEC, AGENTS, CLAUDE, decisions, licences page, hero banner and its checks, issue and pull request templates, and release-notes configuration.
- Upstream workflows, `CODEOWNERS` and funding and labeler files removed (AF-7).
- CI: markdown, headers, hero banner, shellcheck, actionlint, and the `Build i386 (gcc, Release)` job with a pinned toolchain (AF-6, AF-10).

### Not verified

- The build job has not yet produced a `bootcd.iso` in CI; see the next entry for the result.
- Whether the CI-built ISO boots, or how it differs from the official 0.4.16 ISO.

### Next

- Get the build job green, then record how long a cold and a warm build take.
- The measuring spike from the fork plan: build `setuplib`, `syssetup` and FreeLoader on their own, compare two builds, and boot and install the ISO in QEMU.
