# Decision id ranges

<!-- Generated from docs/id-ranges.toml by `python3 scripts/check-ids.py --write`. Do not edit by hand. -->

Every block of decision ids that a plan or a package has reserved, per prefix. The source of truth is [id-ranges.toml](id-ranges.toml); this page is rendered from it and CI fails when it is stale.

**Before writing a plan, reserve its block:** `scripts/next-id.sh PREFIX COUNT OWNER` finds the next free block after the highest id reserved or used for that prefix, records it here and prints it. Then name the block in the plan. Packages take ids from inside their owner's block; `python3 scripts/check-ids.py` fails on two overlapping blocks, a decision id used twice, or a decision id outside every block. The area prefixes are in [decisions.md](decisions.md#numbering). The legacy `AF-` series is closed: AF-1 to AF-10 stand and no new `AF-` id is allowed.

Status: **reserved** (no rows in `decisions.md` yet), **in use** (some rows are written) or **retired** (the owner is finished and the spare ids stay unused).

## ART

| Range | Owner | Status | Source |
|---|---|---|---|
| ART-1 to ART-9 | Art sync stack | in use | [decisions.md](decisions.md#numbering) |
| ART-10 to ART-12 | art-tooling | in use | [decisions.md](decisions.md#numbering) |
| ART-13 to ART-15 | art-subdir | in use | [id-ranges.toml](id-ranges.toml) |
| ART-16 to ART-17 | copyright-art | in use | [id-ranges.toml](id-ranges.toml) |
| ART-18 to ART-19 | afterglow-style | in use | [id-ranges.toml](id-ranges.toml) |
| ART-20 to ART-21 | desktop-media | in use | [id-ranges.toml](id-ranges.toml) |
| ART-22 to ART-23 | cards | in use | [id-ranges.toml](id-ranges.toml) |

## BOOT

| Range | Owner | Status | Source |
|---|---|---|---|
| BOOT-1 to BOOT-9 | Boot menu and logo stack | in use | [decisions.md](decisions.md#numbering) |
| BOOT-10 to BOOT-18 | boot-menu-stack | in use | [id-ranges.toml](id-ranges.toml) |
| BOOT-19 to BOOT-21 | copyright-art | in use | [id-ranges.toml](id-ranges.toml) |
| BOOT-22 to BOOT-23 | menu-debug | in use | [id-ranges.toml](id-ranges.toml) |

## SETUP

| Range | Owner | Status | Source |
|---|---|---|---|
| SETUP-1 to SETUP-9 | Setup stack | in use | [decisions.md](decisions.md#numbering) |
| SETUP-10 to SETUP-19 | setup-dress | in use | [id-ranges.toml](id-ranges.toml) |
| SETUP-20 to SETUP-24 | appearance-page | in use | [id-ranges.toml](id-ranges.toml) |
| SETUP-25 to SETUP-26 | appearance-fix | in use | [id-ranges.toml](id-ranges.toml) |
| SETUP-27 to SETUP-29 | locale | in use | [id-ranges.toml](id-ranges.toml) |

## IMG

| Range | Owner | Status | Source |
|---|---|---|---|
| IMG-1 to IMG-9 | CI image plan | in use | [decisions.md](decisions.md#numbering) |
| IMG-10 to IMG-11 | image-host-tools | in use | [id-ranges.toml](id-ranges.toml) |

## CI

| Range | Owner | Status | Source |
|---|---|---|---|
| CI-1 to CI-9 | CI workflows and checks | in use | [decisions.md](decisions.md#numbering) |
| CI-10 to CI-12 | qemu-evidence | in use | [decisions.md](decisions.md) |
| CI-13 | ci-gate-fix | in use | [id-ranges.toml](id-ranges.toml) |
| CI-14 to CI-16 | use-rosbe-image | in use | [id-ranges.toml](id-ranges.toml) |
| CI-17 | apt-retry | in use | [id-ranges.toml](id-ranges.toml) |

## SHELL

| Range | Owner | Status | Source |
|---|---|---|---|
| SHELL-1 to SHELL-3 | volume-control | in use | [id-ranges.toml](id-ranges.toml) |
| SHELL-10 to SHELL-18 | desktop-defaults | in use | [id-ranges.toml](id-ranges.toml) |
| SHELL-19 to SHELL-27 | logon-saver | in use | [id-ranges.toml](id-ranges.toml) |
| SHELL-28 to SHELL-31 | desktop-defaults-2 | in use | [id-ranges.toml](id-ranges.toml) |
| SHELL-32 to SHELL-35 | identity-bitmaps | in use | [id-ranges.toml](id-ranges.toml) |
| SHELL-36 to SHELL-40 | start-and-pointers | in use | [id-ranges.toml](id-ranges.toml) |
| SHELL-41 to SHELL-44 | afterglow-style | in use | [id-ranges.toml](id-ranges.toml) |
| SHELL-45 to SHELL-48 | desktop-media | in use | [id-ranges.toml](id-ranges.toml) |
| SHELL-49 to SHELL-54 | cursor-and-fonts | in use | [id-ranges.toml](id-ranges.toml) |
| SHELL-55 to SHELL-58 | showdesk-browser | in use | [id-ranges.toml](id-ranges.toml) |
| SHELL-59 to SHELL-61 | pointer-switch | in use | [id-ranges.toml](id-ranges.toml) |
| SHELL-62 | quiet-defaults | in use | [id-ranges.toml](id-ranges.toml) |
| SHELL-63 to SHELL-64 | cards-felt | in use | [id-ranges.toml](id-ranges.toml) |
| SHELL-65 | display-default | in use | [id-ranges.toml](id-ranges.toml) |

## REL

| Range | Owner | Status | Source |
|---|---|---|---|
| REL-1 to REL-4 | setup-dress | in use | [id-ranges.toml](id-ranges.toml) |
| REL-10 to REL-18 | disc-documents | in use | [decisions.md](decisions.md#numbering) |
| REL-19 to REL-24 | afterglow-copyright | in use | [id-ranges.toml](id-ranges.toml) |
| REL-25 | disc-copyright | in use | [id-ranges.toml](id-ranges.toml) |
| REL-26 to REL-28 | rosapps | in use | [id-ranges.toml](id-ranges.toml) |
| REL-29 | disc-document | in use | [id-ranges.toml](id-ranges.toml) |
| REL-30 | disc-icon | in use | [id-ranges.toml](id-ranges.toml) |

## Grandfathered ids

Ids that `decisions.md` already used outside every block when the registry began. They stay as they are; a new id outside a block is an error.

| Prefix | Numbers |
|---|---|
| AF | 1 to 10 |
