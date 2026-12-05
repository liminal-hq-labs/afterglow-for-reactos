# CLAUDE.md

A summary of [AGENTS.md](AGENTS.md), which is canonical. Keep the two in sync.

## What this is

Afterglow for ReactOS is a Liminal HQ Labs experiment: an unofficial remaster of ReactOS, kept as a series of patches on the ReactOS 0.4.16 release. Experimental, so anything may change. Behaviour lives in `SPEC.md`, decisions in `docs/decisions.md` (`AF-n`). The tree is ReactOS's own history; leave it alone unless a change is the point.

## Rules to remember

- **Canadian English.** Real em dashes. Sentence case. No hard-wrapped markdown prose. Ship the result, not the journey: no "this PR" or reviewer names in code or docs.
- **Conventional Commits** with an area scope (`feat(setup)`, `feat(freeldr)`, `build(overlay)`, `ci`). Body in markdown with bold labels and no headings, hard-wrapped, written to a file and committed with `git commit -F`. End with a `Co-Authored-By` trailer for your own model. One area per commit, so each rebases onto the next ReactOS release.
- **Git.** The default branch is `afterglow/0.4.16` (the `0.4.16-release` tag plus our commits). `upstream/0.4.16` is a mirror nobody writes to. Topic branches, merge commits only, branches deleted on merge, PR branches updated by rebase with `--force-with-lease`. Never push, tag, publish or dispatch workflows unless asked. Never `git add -A` or `git commit -a`. Never open a pull request against `reactos/reactos` from here. `PLAN.md` stays out of git. Every PR is labelled when opened.
- **Smallest patch.** Change ReactOS files minimally and in ReactOS's style (`CODING_STYLE.md`, `.clang-format`). No drive-by cleanups or reformatting.
- **Names and art.** No ReactOS logo, "unofficial" wherever a user could be misled, no Microsoft files. Art is rendered from the pinned Afterglow masters by `scripts/sync-art.py` and committed over the ReactOS file; never edit those files by hand. Built programs from other Liminal HQ repositories (the logon saver `AGLOGON.SCR`) are committed as built files, pinned in `assets/afterglow/savers.toml` (the welcome tour `AGPORCH.EXE` and `afterfetch.exe` in `apps.toml`) and proven by `scripts/check-savers.py --check` (`scripts/check-apps.py --check`); no second toolchain in the ReactOS build.
- **Headers.** SPDX header on every source, script, YAML, TOML and SVG file under `assets/`, `scripts/`, `docs/`, `docker/` and `.github/` (and `.hadolint.yaml`) (`Apache-2.0 OR MIT`, `(c) Copyright 2026 Liminal HQ, Scott Morris`). A file inside a ReactOS module takes that module's licence.
- **CI.** One job per check; the build job (`Build i386 (gcc, Release)`) makes `bootcd.iso` and runs only when `Changes` says the change touches the build (label `full-build` forces it); `CI result` is the one required check. Runs on pull requests to `afterglow/**`, pushes to `afterglow/**` and manual dispatch; no schedule. Dependabot is off.
- **Disk.** The build needs room: keep the clone, build directories and caches on a big disk, and worktrees under `~/source/worktrees/afterglow-for-reactos/`.
- **Decision ids.** By area prefix (`ART-`, `BOOT-`, `SETUP-`, `IMG-`, `CI-`, `SHELL-`, `REL-`, sub-decisions `ART-2.1`); the `AF-` series is closed (AF-1 to AF-10 only). Reserve a block with `scripts/next-id.sh PREFIX COUNT OWNER` before writing a plan; it writes a file in `docs/ids` and counts other branches' blocks, so `git fetch` first. The ledgers `docs/decisions.md` and `CHANGES-AFTERGLOW.md` merge as unions, so append rows at the end. An old branch converts with `scripts/check-ids.py migrate` (CI-18 to CI-20).
- **Docs.** Update `SPEC.md` and `docs/decisions.md` in the same change as the behaviour.

## Commands

```sh
bash scripts/check-headers.sh
python3 scripts/check-ids.py
bash scripts/check-banner.sh        # add --shots /tmp/shots for review frames
python3 -m unittest discover -s scripts/tests -v
python3 scripts/check-savers.py --check  # committed built programs equal savers.toml
python3 scripts/check-apps.py --check    # the welcome tour and afterfetch equal apps.toml
python3 scripts/sync-art.py --check  # needs rsvg-convert and the pinned Pillow
docker run --rm -v "$PWD:/mnt" -w /mnt koalaman/shellcheck:stable scripts/*.sh docker/rosbe/*.sh
docker run --rm -v "$PWD:/repo" -w /repo rhysd/actionlint
docker run --rm -v "$PWD:/workdir" davidanson/markdownlint-cli2:v0.17.2 README.md AGENTS.md CLAUDE.md SPEC.md CHANGES-AFTERGLOW.md "docs/*.md" docs/licences/README.md "#docs/README.reactos.md" "#docs/CONTRIBUTING.reactos.md"
```
