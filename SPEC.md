# Afterglow for ReactOS specification

## Purpose

Afterglow for ReactOS is an unofficial remaster of ReactOS. This repository holds the ReactOS source at the `0.4.16-release` tag plus a series of patches, and builds the boot CD from it in CI. The patches move work that [reactos-liminal](https://github.com/liminal-hq-labs/reactos-liminal) now does to the finished ISO (boot menu, boot logo, Setup, theme defaults) into the source, so the system is Afterglow from the first screen and the repository is the corresponding source for what it ships.

## Users and scenarios

- A contributor who changes Setup, the boot loader or the theme defaults and wants a build to check it.
- Whoever builds the Afterglow ISO and needs the patch set that produced it, as the source to publish with it.
- Someone comparing the remaster with ReactOS and wanting to see exactly what differs.

## Non-goals

- Not a ReactOS fork in the project sense: no new features or fixes for ReactOS itself are developed here. Generic fixes go to the ReactOS project as pull requests from a personal fork.
- No tracking of ReactOS `master`. The line moves only to the next release tag.
- No release for end users from this repository. The user-facing disc stays with reactos-liminal until the patches have moved.

## Components

| Part | What |
|---|---|
| The ReactOS tree | Everything at the repository root that is not listed below, as ReactOS ships it at `0.4.16-release`. |
| The patch series | Commits on the default branch after the tag. Empty so far. |
| House files | `README.md`, `SPEC.md`, `AGENTS.md`, `CLAUDE.md`, `assets/`, `docs/`, `scripts/` and `.github/`. |
| CI | `.github/workflows/ci.yml`: checks, and the build of `bootcd.iso`. |

## Behaviour

### Branches

- `upstream/0.4.16` is a mirror of the `0.4.16-release` tag (commit `822e8647792a2c43f033e3e00ed273d59f163c7b`).
- `afterglow/0.4.16` is the default branch: the tag plus our commits, one commit per area.
- A new ReactOS release gets a new branch (`afterglow/0.4.17`), made by rebasing the series onto the new tag. The old branch is frozen and never force-pushed.

### The build

`Build i386 (gcc, Release)` follows ReactOS's own CI configuration for gcc, i386, Release and DLL version `0x502`:

1. Build the RosBE toolchain (gcc 8.4.0, binutils 2.36, cmake 3.17.2, ninja 1.10.0) with `scripts/ci-rosbe.sh`, from pinned inputs, and cache it.
2. Configure with `cmake -G Ninja -DCMAKE_TOOLCHAIN_FILE=toolchain-gcc.cmake -DARCH=i386 -DCMAKE_BUILD_TYPE=Release -DDLL_EXPORT_VERSION=0x502 -DENABLE_CCACHE=1`, build with `-k0`, then build the `bootcd` target.
3. Upload `bootcd.iso`, `SHA256SUMS` and `BUILD-INFO.txt` as one artefact, kept seven days.

CI runs on pull requests to `afterglow/**`, on pushes to `afterglow/**` and by manual dispatch. There is no schedule. The checks always run; the build job runs only when the `Changes` job (`scripts/ci-changes.py`) says the change touches the build, or on a push, a dispatch or the `full-build` label. See [docs/ci.md](docs/ci.md).

### Decision ids

Decisions in `docs/decisions.md` are numbered by area prefix (`ART`, `BOOT`, `SETUP`, `IMG`, `CI`, `SHELL`, `REL`), with sub-decisions under a dot. The flat `AF-` series is closed: `AF-1` to `AF-10` are grandfathered and a new `AF-` id fails the check. `docs/id-ranges.toml` records each reserved block and its owner, and `docs/id-ranges.md` is generated from it. `scripts/next-id.sh PREFIX COUNT OWNER` reserves the next free block, and `scripts/check-ids.py` fails on an overlap, a duplicate, an id outside every block, a new `AF-` id or a stale `id-ranges.md`.

## Interfaces

- **Artefact:** `afterglow-bootcd-<commit>`, containing `bootcd.iso`, `SHA256SUMS` and `BUILD-INFO.txt`.
- **Checks:** `Markdown lint`, `Licence headers`, `Hero banner`, `Decision ids`, `Shell scripts`, `Workflows`, `Changes`, `CI scripts`, `Build i386 (gcc, Release)` and `CI result`, the one check a ruleset requires.

## Settings and defaults

| Setting | Default | Meaning |
|---|---|---|
| Upstream line | `0.4.16-release` | The ReactOS release the series sits on. |
| Compiler and architecture | gcc, i386 | Matches the 0.4.16 release's primary build. |
| DLL export version | `0x502` | Windows Server 2003 exports, as the release uses. |
| Build type | Release | |

## Security and privacy

- The build downloads GNU, mingw-w64, flex and ninja sources without checking their hashes (AF-10). The RosBE build script and the two Git clones it makes are pinned.
- Artefacts contain ReactOS binaries and are kept for seven days, not published.
- Workflows run with a read-only token. Secret scanning and push protection are on.

## Limits

- A cold-cache build compiles the toolchain and can take most of the three hours the job allows; a warm one is much shorter.
- GitHub keeps 10 GB of caches per repository; the toolchain and ccache stay well inside it.
