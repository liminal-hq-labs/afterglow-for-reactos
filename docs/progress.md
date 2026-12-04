# Progress

A phase log, newest first. Each entry says what is done and what is next, so a fresh agent can resume from this file.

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
