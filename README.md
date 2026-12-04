# Afterglow for ReactOS

<p align="center"><img src="assets/hero.svg" alt="Afterglow for ReactOS — an unofficial remaster of ReactOS, built from the source with a patch series" width="100%"></p>

<p align="center">
  <a href="https://github.com/liminal-hq-labs/afterglow-for-reactos/actions/workflows/ci.yml"><img src="https://github.com/liminal-hq-labs/afterglow-for-reactos/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <img src="https://img.shields.io/badge/status-experimental-a3e635" alt="Status: experimental">
  <img src="https://img.shields.io/badge/ReactOS-0.4.16-ff7a45" alt="Built on ReactOS 0.4.16">
</p>

> **Unofficial.** Afterglow for ReactOS™ is a remaster by Liminal HQ Labs, built from the ReactOS source. It is not made, endorsed or supported by the ReactOS project, and ReactOS is a trademark of the ReactOS Project. Report problems here, not to the ReactOS project, unless they also happen on the official ReactOS.

The [ReactOS](https://reactos.org/) source tree at the `0.4.16-release` tag, with a series of patches that turn it into Afterglow for ReactOS: a boot loader, Setup and desktop that look and start the way Liminal HQ's [Afterglow](https://github.com/liminal-hq/afterglow-themes) theme does from the first screen, not after a restart. Today the patch series is empty and this repository builds the stock 0.4.16 boot CD, so there is a way to build it before anything changes.

> **Status:** experimental. The default branch is the ReactOS 0.4.16 release plus house files, and CI builds `bootcd.iso`. There are no patches and no releases yet. The ISO that people install today comes from [reactos-liminal](https://github.com/liminal-hq-labs/reactos-liminal), which patches the official ISO after the fact; this repository is where that work is meant to move to.

## What it's for

- Making Setup, the boot menu and the first boot Afterglow from the start, which a patch to the finished ISO cannot do.
- One source of truth for the remaster: the patch series is the diff from the ReactOS release, and the repository is the corresponding source for the ISO.
- A build anyone can reproduce in CI, with the toolchain pinned.

## Get a build

The CI workflow builds the boot CD with the same gcc 8.4 toolchain ReactOS's own CI uses:

1. Open **Actions → CI** and run it on the default branch, or look at any pull request's checks.
2. Download the `afterglow-bootcd-<commit>` artefact from the run. It holds `bootcd.iso`, `SHA256SUMS` and `BUILD-INFO.txt`, and is kept for seven days.

The first run on a cold cache compiles the toolchain and takes a long time. Later runs reuse it. To build on your own machine, follow ReactOS's [INSTALL](INSTALL) and the building section of [ReactOS's README](docs/README.reactos.md): RosBE, then `ninja bootcd` from a build directory.

## Branches

| Branch | What it is |
|---|---|
| `afterglow/0.4.16` | The default branch: the `0.4.16-release` tag plus our commits. Work goes through pull requests. |
| `upstream/0.4.16` | A mirror of the `0.4.16-release` tag. Nobody writes to it. |

## Documentation

- [SPEC.md](SPEC.md) — what this repository is and how it is built
- [docs/decisions.md](docs/decisions.md) — decisions and why (`AF-n`)
- [docs/progress.md](docs/progress.md) — what is done and what is next
- [docs/licences/README.md](docs/licences/README.md) — which licence covers what
- [AGENTS.md](AGENTS.md) — contributor and agent rules
- [docs/README.reactos.md](docs/README.reactos.md) — ReactOS's own README, unchanged

## Contributing

Issues and pull requests are welcome. The house rules are in [AGENTS.md](AGENTS.md). ReactOS's own contribution guide is kept as [docs/CONTRIBUTING.reactos.md](docs/CONTRIBUTING.reactos.md); it describes the ReactOS project's process and does not apply here.

## Part of Liminal HQ Labs

Afterglow for ReactOS is a [Liminal HQ Labs](https://github.com/liminal-hq-labs) experiment. Experiments from Liminal HQ — early, rough and open. If it proves itself, it [graduates](https://github.com/liminal-hq-labs/.github/blob/main/docs/labs-charter.md#graduation).

## Licence

ReactOS is licensed under the GNU General Public License and other licences, module by module; see [COPYING](COPYING) and each module's own notices, and [CREDITS](CREDITS) for the people who wrote it. Nothing here changes that. Files Liminal HQ added that are not part of ReactOS (this documentation, the scripts, the CI workflows and the art) are licensed under either of the [Apache License, Version 2.0](docs/licences/LICENSE-APACHE) or the [MIT licence](docs/licences/LICENSE-MIT), at your option. A change to a ReactOS file takes that file's licence.
