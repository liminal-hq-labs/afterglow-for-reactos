# Licences

Which licence covers what in this repository.

| What | Licence | Where to read it |
|---|---|---|
| ReactOS: everything that came from the ReactOS tree | GPL-2.0-or-later for most modules, LGPL, MIT, BSD and others for particular modules and imported code | [COPYING](../../COPYING), [COPYING.LIB](../../COPYING.LIB), [COPYING3](../../COPYING3), [COPYING.ARM](../../COPYING.ARM), the header of each file, and [CREDITS](../../CREDITS) |
| Files Liminal HQ added that are not ReactOS code: documentation, scripts, CI workflows, the hero banner and other art | `Apache-2.0 OR MIT`, at your option | [LICENSE-APACHE](LICENSE-APACHE) and [LICENSE-MIT](LICENSE-MIT) in this folder |
| Afterglow art committed over ReactOS resource files (listed in `assets/afterglow/art-provenance.json`) | `Apache-2.0 OR MIT`, from liminal-hq/afterglow-themes at the pinned commit, and as part of a ReactOS module also under that module's licence | [The provenance file](../../assets/afterglow/art-provenance.json) |
| Programs built in other Liminal HQ repositories and committed as built files (`assets/afterglow/savers.toml` lists them; today the six Afterglow screen savers, `AG*.SCR`, among them `AGLOGON.SCR`, the logon screen saver) | `Apache-2.0 OR MIT`, from liminal-hq-labs/afterglow-savers at the pinned commit; they contain no ReactOS code and are separate programs on the same disc | [The manifest](../../assets/afterglow/savers.toml) and [savers.md](../savers.md) |
| The welcome tour, `AGPORCH.EXE` and its three pointer pictures, committed as built files (`assets/afterglow/apps.toml` lists them) | `Apache-2.0 OR MIT`, from liminal-hq-labs/afterglow-porchlight at the pinned commit; they contain no ReactOS code and are a separate program on the same disc | [The manifest](../../assets/afterglow/apps.toml) and [apps.md](../apps.md) |
| The system information program, `afterfetch.exe`, committed as a built file (`assets/afterglow/apps.toml` lists it), and the four batch shims that run it, `neofetch.cmd`, `fastfetch.cmd`, `screenfetch.cmd` and `winfetch.cmd`, written here | `Apache-2.0 OR MIT`, from liminal-hq-labs/afterfetch at the pinned commit; they contain no ReactOS code and are a separate program on the same disc | [The manifest](../../assets/afterglow/apps.toml) and [apps.md](../apps.md) |
| Files the disc takes from outside the tree and does not change: Wine Gecko 2.40, WineVDM and the Droid fallback font (`assets/afterglow/optional.toml`) | Their own: the licence column of the manifest names each; see [Optional files](#optional-files) | The manifest, `scripts/fetch-optional.py` |
| The UI font, `media/fonts/aglui.ttf`, `agluisb.ttf` and `agluib.ttf` ("Afterglow UI"), made by `scripts/build-ui-font.py` from Microsoft's Selawik 1.01 as `assets/afterglow/fonts.toml` pins it | SIL Open Font License 1.1, Copyright (c) 2015 Microsoft Corporation, modified 2026 Liminal HQ (an SPDX header cannot go in a font file). Selawik has a Reserved Font Name, so the modified font does not use it | [OFL.txt](../../media/fonts/doc/AfterglowUI/OFL.txt), on the disc in the `LICENSES` folder and the Windows folder |
| A change Liminal HQ makes to a ReactOS file, and a C or resource file added inside a ReactOS module | The licence of that file or module, usually GPL-2.0-or-later | The file's own header |

The licence texts for ReactOS stay where ReactOS keeps them; none are moved or edited. The two Liminal HQ licence texts live here, not at the top level, so they cannot be mistaken for the licence of the ReactOS tree.

## Optional files

ReactOS's build looks in `modules/optional` for files it does not ship, and the official disc has them. Afterglow's CI fetches four of them, checks their size and SHA-256 against `assets/afterglow/optional.toml` and puts them on the disc (REL-31, CI-21). Nothing of ReactOS changes. They are not Liminal HQ's, and each stays under its own licence.

| File | Licence | Source | Checked or assumed |
|---|---|---|---|
| `wine_gecko-2.40-x86.msi`, installed by Setup's second stage | The Mozilla code is MPL-2.0 with the licences of its bundled libraries; Wine's glue is LGPL-2.1-or-later | `https://dl.winehq.org/wine/wine-gecko/2.40/wine-mozilla-2.40-src.tar.bz2` | Checked: the package's author is "The Wine Project", its `LICENSE` file points to `toolkit/content/license.html` for the licences of the code (that page is inside `omni.ja` and was not read), and its SHA-1 equals the value `dll/cpl/appwiz/addons.c` checks. Assumed: the MPL, LGPL and other licence mix |
| `winevdm_setup.exe`, installed by Setup's second stage | GPL-2.0 (upstream's `LICENSE`, as GitHub reports it) | `https://github.com/otya128/winevdm` | Checked: the upstream repository's licence file. Assumed: that this installer, an Inno Setup program of 3,304,645 bytes, was built from that source; the commit is not named in the file |
| `DroidSansFallback.ttf` and `NOTICE_for_Droid_Font.txt` | Apache-2.0 | The Android Open Source Project | Checked: the notice file names the Apache licence and the Android project. Assumed: that the font file is the AOSP one |

The written offer in `README-AFTERGLOW.txt` names the Gecko and WineVDM sources.

## Unofficial and the ReactOS name

Afterglow for ReactOS is an unofficial remaster. It is not made, endorsed or supported by the ReactOS project, and ReactOS is a trademark of the ReactOS Project. The name "ReactOS" is used descriptively, and no ReactOS logo appears in anything Liminal HQ adds. See [AF-5 in the decisions](../decisions.md).

## On the disc

The boot CD carries these texts in `LICENSES\` at its root and in the Windows folder of an installed system, with `README-AFTERGLOW.txt` (its source is [docs/disc/README-AFTERGLOW.txt](../disc/README-AFTERGLOW.txt)), which names the corresponding source and makes the written offer. See REL-10 to REL-13 in the [decisions](../decisions.md).
