# Afterglow for ReactOS

<p align="center"><img src="assets/hero.svg" alt="Afterglow for ReactOS — an unofficial remaster of ReactOS, built from the source with a patch series" width="100%"></p>

<p align="center">
  <a href="https://github.com/liminal-hq-labs/afterglow-for-reactos/actions/workflows/ci.yml"><img src="https://github.com/liminal-hq-labs/afterglow-for-reactos/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <img src="https://img.shields.io/badge/status-experimental-a3e635" alt="Status: experimental">
  <img src="https://img.shields.io/badge/ReactOS-0.4.16-ff7a45" alt="Built on ReactOS 0.4.16">
</p>

> **Unofficial.** Afterglow for ReactOS™ is a remaster by Liminal HQ Labs, built from the ReactOS source. It is not made, endorsed or supported by the ReactOS project, and ReactOS is a trademark of the ReactOS Project. Report problems here, not to the ReactOS project, unless they also happen on the official ReactOS.

The [ReactOS](https://reactos.org/) source tree at the `0.4.16-release` tag, with a series of patches that turn it into Afterglow for ReactOS: a boot loader, Setup and desktop that look and start the way Liminal HQ's [Afterglow](https://github.com/liminal-hq/afterglow-themes) theme does from the first screen, not after a restart. The patches so far cover the boot menu and logo, Setup, the desktop look, fonts, pointers and wallpapers; [CHANGES-AFTERGLOW.md](CHANGES-AFTERGLOW.md) lists them.

> **Status:** experimental. The default branch is the ReactOS 0.4.16 release plus our patches, and CI builds `bootcd.iso`. There are no releases yet. The ISO that people install today comes from [reactos-liminal](https://github.com/liminal-hq-labs/reactos-liminal), which patches the official ISO after the fact; this repository is where that work is meant to move to.

## Screenshots

Real frames from the disc in QEMU at 1024 × 768, cropped, never mocked up. Several were taken on local builds of changes that have since merged; each caption says which. None shows an installed system on real hardware.

![The Appearance page of Afterglow's Setup: a large preview of the Dusk dark desktop on the left, a grid of six palette thumbnails (Dusk, Ember, Aurora, Graphite, Indigo, Classic) with Dusk selected on the right, and a Dark and Light choice with Dark chosen](docs/images/afterglow-setup-appearance-page.png)

*The Appearance page of graphical Setup on a default install, with nothing pressed: the palette gallery with Dusk dark chosen and its large preview. Taken on the CI build of the merge of #114 (the default branch's disc). It does not show Setup applying the choice.*

![Display Properties on the Afterglow desktop: the Background tab listing the Afterglow wallpapers with Dusk selected, over the dusk wallpaper, with the Start button and taskbar at the bottom](docs/images/afterglow-display-properties-afterglow-ui.png)

*The Dusk (dark) desktop with Display Properties on the Background tab, set in Afterglow UI, the interface font, with the Afterglow icons and taskbar Quick Launch. Taken on the CI build of the merge of #114, live disc. Only the Background tab was looked at.*

![The Start menu at 2 times size, with an "Afterglow" banner down its left edge and the items Programs, Documents, Settings, Search, Help and Support, Run and Shut Down](docs/images/afterglow-start-menu-afterglow-ui-2x.png)

*The Start menu enlarged to twice its size, with the Afterglow banner, Afterglow UI text and the Afterglow icon set. Taken on the CI build of the merge of #114, live disc. The scale is 2×; the menu's own items are unchanged ReactOS ones.*

![Two pointers enlarged six times on a dark desktop: the white Outline arrow with a black edge on the left and the navy Default arrow with a gold rim on the right](docs/images/afterglow-pointer-outline-and-default-6x.png)

*The pointer after choosing the "Afterglow Outline" scheme in Mouse Properties and pressing Apply (left), then back to "Afterglow Default" (right), enlarged six times with nearest-neighbour scaling. Local build of the theme-picker change (#81). The Large scheme is not shown here.*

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
