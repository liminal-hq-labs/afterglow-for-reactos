# Licences

Which licence covers what in this repository.

| What | Licence | Where to read it |
|---|---|---|
| ReactOS: everything that came from the ReactOS tree | GPL-2.0-or-later for most modules, LGPL, MIT, BSD and others for particular modules and imported code | [COPYING](../../COPYING), [COPYING.LIB](../../COPYING.LIB), [COPYING3](../../COPYING3), [COPYING.ARM](../../COPYING.ARM), the header of each file, and [CREDITS](../../CREDITS) |
| Files Liminal HQ added that are not ReactOS code: documentation, scripts, CI workflows, the hero banner and other art | `Apache-2.0 OR MIT`, at your option | [LICENSE-APACHE](LICENSE-APACHE) and [LICENSE-MIT](LICENSE-MIT) in this folder |
| Afterglow art committed over ReactOS resource files (listed in `assets/afterglow/art-provenance.json`) | `Apache-2.0 OR MIT`, from liminal-hq/afterglow-themes at the pinned commit, and as part of a ReactOS module also under that module's licence | [The provenance file](../../assets/afterglow/art-provenance.json) |
| Programs built in other Liminal HQ repositories and committed as built files (`assets/afterglow/savers.toml` lists them; today `AGLOGON.SCR`, the logon screen saver) | `Apache-2.0 OR MIT`, from liminal-hq-labs/afterglow-savers at the pinned commit; they contain no ReactOS code and are separate programs on the same disc | [The manifest](../../assets/afterglow/savers.toml) and [savers.md](../savers.md) |
| A change Liminal HQ makes to a ReactOS file, and a C or resource file added inside a ReactOS module | The licence of that file or module, usually GPL-2.0-or-later | The file's own header |

The licence texts for ReactOS stay where ReactOS keeps them; none are moved or edited. The two Liminal HQ licence texts live here, not at the top level, so they cannot be mistaken for the licence of the ReactOS tree.

## Unofficial and the ReactOS name

Afterglow for ReactOS is an unofficial remaster. It is not made, endorsed or supported by the ReactOS project, and ReactOS is a trademark of the ReactOS Project. The name "ReactOS" is used descriptively, and no ReactOS logo appears in anything Liminal HQ adds. See [AF-5 in the decisions](../decisions.md).

## On the disc

The boot CD carries these texts in `LICENSES\` at its root and in the Windows folder of an installed system, with `README-AFTERGLOW.txt` (its source is [docs/disc/README-AFTERGLOW.txt](../disc/README-AFTERGLOW.txt)), which names the corresponding source and makes the written offer. See REL-10 to REL-13 in the [decisions](../decisions.md).
