# AGENTS.md

## Table of contents

- [Project status](#project-status)
- [Spelling and writing](#spelling-and-writing)
- [Markdown formatting](#markdown-formatting)
- [Authoring voice](#authoring-voice)
- [Commit messages](#commit-messages)
- [Pull requests](#pull-requests)
- [Git workflow](#git-workflow)
- [Local tooling](#local-tooling)
- [Licence headers](#licence-headers)
- [Architecture rules](#architecture-rules)
- [Testing](#testing)
- [Documentation](#documentation)
- [Repository layout](#repository-layout)

## Project status

Afterglow for ReactOS is a [Liminal HQ Labs](https://github.com/liminal-hq-labs) experiment: an unofficial remaster of ReactOS, kept as a series of patches on the ReactOS source. It is **experimental**, so interfaces, file formats and behaviour may change between any two commits. `SPEC.md` is the source of truth for behaviour, and `docs/decisions.md` records why (`AF-n`). This repository is a copy of ReactOS's own history: the upstream tree is large, it is not ours, and most of the rules below are about leaving it alone.

## Spelling and writing

**REQUIREMENT:** Use **Canadian English** in UI strings, comments, commit messages, pull request text and documentation we write: `colour`, `centre`, `behaviour`, `cancelled`, `licence` (noun) and `license` (verb), and `-ize` endings such as `customize`. Keep American spellings where they are part of a name or an upstream identifier. Do not respell ReactOS's own text.

- Use a real em dash (`—`) in prose, never `--`. A command-line flag such as `--check` is not prose.
- Sentence case in the UI and in headings. Title Case for window titles.
- Write tight. No padding, no restating the heading.

## Markdown formatting

**REQUIREMENT:** Do not hard-wrap markdown prose. Write each paragraph or bullet as one line and let the renderer reflow it. This applies to `README.md`, `SPEC.md`, `docs/` and pull request descriptions. Commit message bodies are the one exception: hard-wrap them. ReactOS's own markdown is left as it is.

## Authoring voice

**REQUIREMENT:** Ship the result, not how it was arrived at. Write comments, identifiers, docs and pull request text as the author of the artifact, for the person who meets it later.

- No "this PR", reviewer names or commit hashes in comments or docs. State the fact or the reasoning directly.
- When a comment has been edited more than once, rewrite it as one clean explanation.
- Commit messages and a pull request's `## Test plan` are the exceptions: they are the right place to record why a change happened and how it was checked.

## Commit messages

**Format:** Conventional Commits (`feat`, `fix`, `docs`, `test`, `ci`, `build`, `chore`, `refactor`, `perf`, `style`) with a scope that names the area of the tree: `feat(setup)`, `feat(freeldr)`, `feat(syssetup)`, `build(overlay)`, `ci`.

- The body explains what and why, not how. Use markdown with **bold labels** and no headings. Hard-wrap.
- Backtick every code-level reference (identifiers, paths, config keys, flags, module names). User-facing strings use quotes.
- End with a `Co-Authored-By:` trailer for the model that wrote the change.
- Write the message to a file with a single-quoted heredoc and commit with `git commit -F <file>`, so backticks and `$()` are not expanded. Check the result with `git log -1 --pretty=fuller`.
- Each commit in the patch series is self-contained and touches one area, so it rebases on its own onto the next ReactOS release.

## Pull requests

- **Title:** capitalized, imperative, about 70 characters, no Conventional Commit prefix, outcome-focused.
- **Body:** `## Summary` with flat bullets that open with a **bold lead-in**, then `## Test plan` with `- [x]` or `- [ ]` items naming the commands run. Finish with what was not verified.
- **Labels:** every pull request is labelled when it is opened: one of `enhancement`, `bug`, `documentation`, `testing`, `ci`, `build`, `chore`, plus scope labels (`patch-series`, `freeldr`, `overlay`, `upstream-sync`, `upstream-backport`, `setup-media`, `logon`, `licensing`) where useful.
- Fix a bug with a test that fails before the fix, and state exactly what was and was not run.
- Pull requests go to this repository's default branch. Never open one against `reactos/reactos` from here.

## Git workflow

- `afterglow/0.4.16` is the default branch: the `0.4.16-release` tag plus our commits. Work on topic branches (`feat/`, `fix/`, `docs/`, `chore/`, `ci/`, `build/`). Never commit to the default branch.
- `upstream/0.4.16` mirrors the release tag and is never written to. Never merge `master` or any other upstream line into a topic branch; take upstream fixes by cherry-pick with `-x`, labelled `upstream-backport`.
- **Merge commits only.** No squash and no rebase merges. Branches are deleted on merge. Update a pull request's branch by rebasing it onto the default branch with `--force-with-lease`; never merge the default branch into it.
- CI runs on pull requests to `afterglow/**`, on every push to `afterglow/**` and on manual dispatch; there is no schedule (CI-5).
- **Never** push, tag, publish or dispatch workflows unless asked.
- **Never** run `git add -A` or `git commit -a`, because checkouts may be shared. Stage explicit paths.
- Prefer the `gh` CLI for GitHub work.
- Planning files such as `PLAN.md` stay out of git.
- The full clone is about 0.7 GB with a 0.5 GB working tree, and a build needs far more. Keep the clone and build directories on a disk with room, and put worktrees under `~/source/worktrees/afterglow-for-reactos/<topic>`.

## Local tooling

- **Build:** ReactOS builds with RosBE (gcc 8.4, cmake and ninja). CI builds the boot CD in the toolchain image pinned in `docker/rosbe/IMAGE`, with `scripts/ci-build.sh` and the steps in `.github/workflows/ci.yml`; follow the same steps by hand with `-DENABLE_CCACHE=1` for a warm rebuild.
- **Editor settings:** `.editorconfig` is ReactOS's and stays as it is. Files we author in house folders follow the house style: tabs everywhere except YAML, which uses spaces.
- **C:** ReactOS's `CODING_STYLE.md` and `.clang-format` govern every C change. Do not reformat code we are not changing.
- **Shared CI images** come from [`liminal-hq/.github`](https://github.com/liminal-hq/.github). The RosBE image for this project is built here, in `docker/rosbe/`, and published to `ghcr.io/liminal-hq-labs/afterglow-for-reactos/rosbe` (IMG-1); CI still builds RosBE from pinned inputs until it switches to the image.
- **Dependabot** is off.

## Licence headers

Every source, script, YAML, TOML and SVG file **we add under a house folder** (`assets/`, `scripts/`, `docs/`, `docker/`, `.github/`, and `.hadolint.yaml`) starts with a one-line summary, a blank comment line and the copyright block:

```sh
# One-line summary of the file.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
```

Use `#` comments for shell, YAML and TOML, and an XML comment for SVG. Markdown, JSON and lockfiles don't need one. `scripts/check-headers.sh` enforces it for the house folders only.

ReactOS's own files keep their own headers. A C or resource file we add inside a ReactOS module takes that module's licence (usually GPL-2.0-or-later) and ReactOS's header style, not the house one. `docs/licences/README.md` has the table.

## Architecture rules

- **Smallest patch.** A change to a ReactOS file is the smallest one that does the job, in ReactOS's style. No drive-by cleanups, no reformatting, no renames.
- **Art is rendered, then committed.** Art is rendered from the pinned Afterglow masters by `scripts/sync-art.py` and committed over the ReactOS file; never edit those files by hand. The masters and renderers stay in the Afterglow themes repository; `assets/afterglow/art.toml` pins the commit and lists the files, `assets/afterglow/art-provenance.json` records what was rendered, and CI's `Art` job re-renders and compares (ART-1).
- **Built programs from other Liminal HQ repositories are committed, pinned and checked.** A program built elsewhere, such as the logon screen saver `AGLOGON.SCR`, is committed as the built file inside a ReactOS module folder, pinned by source commit in `assets/afterglow/savers.toml`, and `scripts/check-savers.py --check` (CI's `Savers` job) proves the bytes. The welcome tour `AGPORCH.EXE` and the system information program `afterfetch.exe` are the same kind of file, pinned in `assets/afterglow/apps.toml` and proved by `scripts/check-apps.py --check` (CI's `Apps` job). Never edit the committed file by hand, and the ReactOS build gets no second toolchain (SHELL-21, SHELL-22, SHELL-118, SHELL-126).
- **No ReactOS logo, no endorsement.** Nothing we add uses the ReactOS logo or implies the ReactOS project made it. The name "ReactOS" is used descriptively, and "unofficial" appears wherever a user would otherwise be misled.
- **No Microsoft files.** Nothing in the tree or the build carries a file from a Microsoft product.
- **Upstream stays recognizable.** The default branch is the release tag plus a readable series. A reviewer must be able to see our whole change with `git diff 0.4.16-release..afterglow/0.4.16`.
- **Decision ids have owners.** Decisions are numbered by area (`ART-`, `BOOT-`, `SETUP-`, `IMG-`, `CI-`, `SHELL-`, `REL-`; a sub-decision takes a dot, `ART-2.1`). The flat `AF-` series is closed: `AF-1` to `AF-10` stand and no new `AF-` id is allowed. Reserve a block with `scripts/next-id.sh PREFIX COUNT OWNER` **before writing a plan**; Each block is a file in `docs/ids` (`scripts/check-ids.py --print` lists them), and `next-id.sh` also counts other branches' blocks, so `git fetch` first. `docs/decisions.md` and `CHANGES-AFTERGLOW.md` merge as unions: append new rows at the end of the table (CI-18 to CI-20). A branch from before this change converts with `python3 scripts/check-ids.py migrate` after rebasing.
- **SPEC first.** A change to behaviour, interfaces, settings or defaults updates `SPEC.md` in the same change.

## Testing

- `bash scripts/check-headers.sh` — SPDX headers on the house folders
- `python3 scripts/check-ids.py` — decision ids: no overlapping blocks, no duplicates, nothing outside a block, no new `AF-` id (`--print` lists the blocks) (tests: `python3 -m unittest discover -s scripts/tests`)
- `bash scripts/check-banner.sh` — hero banner rules and text fit (needs `xmllint`, `rsvg-convert`, `python3` and Chromium; `--shots DIR` writes frames to look at)
- `python3 -m unittest discover -s scripts/tests -v` — the art sync tool's unit tests (standard library only)
- `python3 scripts/qemu-shots.py --iso bootcd.iso --out frames --at 5,15,30 --change 3000` — boot a CI ISO headless and capture frames; `--compare REF --frame IMG --region x,y,w,h --max-diff N` counts differing pixels; `--mouse`, `--pointer rel|abs`, `--boot cd|disk` and `--disk` are in `docs/evidence.md`
- `python3 scripts/qemu-install.py --iso bootcd.iso --disk installed.img --out frames` — installs a disc into a disk image by driving Setup, three stages, tied to the ISO's hash (`--fresh` starts again)
- `python3 scripts/frame-tools.py crop|zoom|diff|strip ...` — look at frames: crop, nearest-neighbour zoom, pixel diff with its box, contact strip (Pillow)
- `python3 scripts/check-boot-frames.py run --iso bootcd.iso --out frames` — boots a disc under KVM and checks the menu, logo, LiveCD page and desktop frames against `assets/afterglow/boot-frames.toml` (`check --frames DIR` re-checks, `update --frames DIR [--write]` refreshes the numbers; needs Pillow)
- `python3 scripts/make-fat-disk.py FOLDER disk.img` — a raw disk image with an MBR partition and a FAT32 volume holding FOLDER's files, for `qemu-shots.py --disk` (needs mtools)
- `python3 scripts/check-savers.py --check` — the committed built programs equal `assets/afterglow/savers.toml` (standard library only; tests: `python3 -m unittest discover -s scripts/tests -p 'test_check_savers.py'`)
- `python3 scripts/check-apps.py --check` — the committed welcome tour, `AGPORCH.EXE` and its pictures, and `afterfetch.exe`, equal `assets/afterglow/apps.toml` (standard library only; tests: `python3 -m unittest discover -s scripts/tests -p 'test_check_apps.py'`)
- `python3 scripts/sync-art.py --check` — the committed art equals a fresh render of the pinned masters (needs `rsvg-convert` and the Pillow in `scripts/requirements-art.txt`; CI runs it in a venv)
- `docker run --rm -v "$PWD:/workdir" davidanson/markdownlint-cli2:v0.17.2 README.md AGENTS.md CLAUDE.md SPEC.md CHANGES-AFTERGLOW.md "docs/*.md" docs/licences/README.md "#docs/README.reactos.md" "#docs/CONTRIBUTING.reactos.md"` — our markdown
- `docker run --rm -i -v "$PWD:/repo" -w /repo hadolint/hadolint:v2.14.0 hadolint --config .hadolint.yaml - < docker/rosbe/Dockerfile` — the RosBE image's Dockerfile
- `docker run --rm -v "$PWD:/mnt" -w /mnt koalaman/shellcheck:stable scripts/*.sh docker/rosbe/*.sh` — shell scripts
- `docker run --rm -v "$PWD:/repo" -w /repo rhysd/actionlint` — workflows
- `python3 -m unittest discover -s scripts/tests -p 'test_ci_*.py'` — the scripts that decide what CI runs; `python3 scripts/ci-changes.py --files LIST --cmake-list LIST --explain` shows how a change is classified
- CI's `Build i386 (gcc, Release)` job builds `bootcd.iso` when a change touches the build (see `docs/ci.md`); a change to the source tree is not done until `CI result` passes with that build run, which the `full-build` label or the push build forces.

State exactly what was and was not run when reporting results.

## Documentation

- Update `SPEC.md` when behaviour changes, and add or amend a `docs/decisions.md` entry when a decision is made. A change that alters behaviour without touching the doc that describes it is incomplete.
- `README.md` is for people who want to use or understand the project: short, scannable, no padding. Keep architecture and history out of it, and keep the `> **Status:**` line honest.
- `CLAUDE.md` is a summary of this file. Keep them in sync.

## Repository layout

```text
README.md SPEC.md AGENTS.md CLAUDE.md
assets/        hero banner, and the Afterglow art manifest and provenance and built-programs manifest (`assets/afterglow/`)
docs/          decisions, decision-id ranges, progress, licences, and ReactOS's own README and contribution guide
scripts/       header check, banner check, decision-id check and `next-id.sh`, art sync tool, saver manifest check and their tests, and the RosBE build wrapper
docker/rosbe/  the RosBE CI image: Dockerfile, pinned sources, build and check scripts
.github/       CI workflow, issue and pull request templates, release notes configuration
(everything else is the ReactOS source tree: base/, boot/, dll/, drivers/, ntoskrnl/, sdk/, win32ss/ and so on)
```
