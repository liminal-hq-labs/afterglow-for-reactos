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
- Left out on purpose, by the owner's decision: the Quill saver (`AGQUILL.SCR`), the New Hardware device INF, the regional flag icons (ART-61), the chosen palette on the logon screen (`.DEFAULT`, which every user shares) and graphics adapter work for the v86 demo.
- Work that is decided but waiting (NT6, the next ReactOS release, the write-combined frame buffer and the rest) is listed with its reason in [docs/deferred.md](docs/deferred.md).

## Components

| Part | What |
|---|---|
| The ReactOS tree | Everything at the repository root that is not listed below, as ReactOS ships it at `0.4.16-release`. |
| The patch series | Commits on the default branch after the tag: the boot logo (`ntoskrnl/inbv`) so far. |
| House files | `README.md`, `SPEC.md`, `AGENTS.md`, `CLAUDE.md`, `CHANGES-AFTERGLOW.md` (the GPL notice of changed ReactOS files), `assets/` (including `assets/afterglow/`, the art manifest and provenance, and `savers.toml`, the manifest of built programs), `docs/`, `scripts/`, `docker/` and `.github/`. |
| CI | `.github/workflows/ci.yml`: checks, and the build of `bootcd.iso`. `.github/workflows/rosbe-image.yml`: builds and publishes the RosBE toolchain image from `docker/rosbe/`. |

## Behaviour

### Branches

- `upstream/0.4.16` is a mirror of the `0.4.16-release` tag (commit `822e8647792a2c43f033e3e00ed273d59f163c7b`).
- `afterglow/0.4.16` is the default branch: the tag plus our commits, one commit per area.
- A new ReactOS release gets a new branch (`afterglow/0.4.17`), made by rebasing the series onto the new tag. The old branch is frozen and never force-pushed.

### The build

`Build i386 (gcc, Release)` follows ReactOS's own CI configuration for gcc, i386, Release and DLL version `0x502`:

1. Pull the RosBE toolchain image (gcc 8.4.0, binutils 2.36, cmake 3.17.2, ninja 1.10.0) named by digest in `docker/rosbe/IMAGE`, and run the steps below inside it with `scripts/ci-build.sh`.
2. Configure with `cmake -G Ninja -DCMAKE_TOOLCHAIN_FILE=toolchain-gcc.cmake -DARCH=i386 -DCMAKE_BUILD_TYPE=Release -DDLL_EXPORT_VERSION=0x502 -DENABLE_CCACHE=1`, build with `-k0`, then build the `bootcd` target.
3. Compress the disc with `xz -9e` and upload `bootcd.iso.xz` as one artefact, and `SHA256SUMS` (for `bootcd.iso` and `bootcd.iso.xz`) with `BUILD-INFO.txt` as another, each kept seven days.

The one exception to the optimisation level is `win32ss/user/user32/windows/message.c`, which a GCC Release build compiles with `-O1`, the level of ReactOS's own release build (SHELL-153). At `-O2`, GCC 8.4 miscompiles `IntCallWindowProcW` (SHELL-155): for `WM_GETTEXT`, `LB_GETTEXT` and `CB_GETLBTEXT` to an ANSI window procedure it returns without calling the procedure, so the text comes back empty: an ANSI program that opens `GetSaveFileNameA` with a hook and the 76-byte structure cannot save, and the list boxes of the 16-bit common dialogs draw garbage. With it, both behave as on stock ReactOS. `scripts/tests/test_user32_message_optimisation.py` guards the setting (SHELL-154), and `scripts/guest/saveas.c` checks the behaviour in the guest. `scripts/check-dce.py` reads GCC's dumps for the same fault in another file; the default (Debug) build type compiles and runs with no change of ours (SHELL-156).

CI runs on pull requests to `afterglow/**`, on pushes to `afterglow/**` and by manual dispatch. There is no schedule. The checks always run; the build job runs only when the `Changes` job (`scripts/ci-changes.py`) says the change touches the build, or on a push, a dispatch or the `full-build` label. See [docs/ci.md](docs/ci.md).

### Art

Afterglow art is rendered from the masters in [liminal-hq/afterglow-themes](https://github.com/liminal-hq/afterglow-themes) and committed over the ReactOS file it replaces (ART-1).

- `assets/afterglow/art.toml` is the manifest, edited by hand: the pinned commit, the SHA-256 of its uncompressed tar, and one `[[file]]` entry for each replacement (`from` the art folder and render output, `to` the ReactOS file, `upstream_sha256` of that file at `0.4.16-release`, and the two licences). A row with `new = true` creates a file the tree does not have: it has no `upstream_sha256`, its target must be new and under a ReactOS module folder, and the provenance records it as new (ART-10, ART-11). `python3 scripts/sync-art.py --pin COMMIT` prints the `tar_sha256` for a commit (ART-12).
- `python3 scripts/sync-art.py` fetches and checks the pin, runs Afterglow's own `render.py` for each art folder, requires every output to equal the `SHA256SUMS` Afterglow records, writes the files and then `assets/afterglow/art-provenance.json`. A second run changes nothing. It refuses to overwrite a target that is neither the `0.4.16` file nor the last render, unless `--force` is given.
- A row's `from` may name a file in a subfolder of the art folder; the art folder is the nearest folder above it with a `render.py`, and the rest is the output name, as in `desktop/icons/ico/error.ico` (ART-13).
- `scripts/requirements-art.txt` pins Pillow and numpy by hash (ART-14). numpy is used by the pointer and style renders.
- `python3 scripts/sync-art.py --check` writes nothing and exits 1 if any target or the provenance file differs from a fresh render. It exits 2 when the pin, the tarball or the renderer fails.
- The icon rows are generated, not typed: `python3 scripts/icon-rows.py` writes them into the fenced block at the end of `art.toml` from the pinned `desktop/icons/map.json` and the tree's own `.rc` files, and `--check` fails when the block differs (ART-27). Each row's `module_licence` comes from `assets/afterglow/module-licences.toml` (ART-35).
- `python3 scripts/check-icons.py` requires every icon file of a built module to have a row or an entry in `assets/afterglow/icons-keep.toml` with a reason, and `--budget` holds the icon bytes to +5% in total, +15% per module (or 16 KiB per icon, whichever is more) and 64 KiB per file (ART-29, ART-32).
- The bitmap rows are generated the same way, into a second fenced block of `art.toml`, from the `bitmaps` list of the same map: each entry whose file the icon renderer writes (`desktop/icons/bmp/`) names a module and a resource, and `icon-rows.py` finds its `BITMAP` line in the module's `.rc` files (ART-41). Bitmaps that other art folders render (cards, dialogs, Setup, wallpapers) keep their hand-written rows.
- `python3 scripts/check-bitmaps.py` requires every file named by a `BITMAP` or `AVI` line of a built module to have a row or an entry in `assets/afterglow/bitmaps-keep.toml` with a reason (`owner-kept`, `identity-kept`, `unused`, `legacy`, `not-built` or `removed`; `sweep` is closed). The scan skips the stock `media/themes` style bitmaps and text inside `/* */` comments. `--budget` holds the bitmap bytes to +200% in total, +25% per module (or 256 KiB per file, whichever is more) and 512 KiB per file (ART-42, ART-43, ART-44).
- Icons: 707 `.ico` files (696 generated rows and 11 hand-written ones) take the masters of `desktop/icons` (shell32's folders, drives and file types, the Control Panel applets, the tray, the programs and games, and the system DLLs). Each file holds three uncompressed 32-bit frames at 16, 32 and 48 px and no 4-bit, 8-bit or 256 px frame (ART-28). A file that two icon slots share takes the art of the slot people see, named in a `[[shared]]` entry of `icons-keep.toml` (ART-33). One master may serve several slots through the map's `also` list, and the 30 empty placeholder icons stay empty (ART-34). The Regional Options icon is the violet globe (ART-31) on every language; the Canada, France and UK flag variants are kept in the icon masters, unmapped and unused (ART-61). The rosapps programs' icons are replaced too, since rosapps is on (ART-49). `scripts/check-icons.py` counts 749 icon files in built modules, of which 30 stay empty, and the rest are covered by a row or a keep line.
- `art-provenance.json` is generated and never edited: the source pin, and for each file its path, hashes and licences. It has no dates or paths, so a re-run is byte-identical.
- The manifest has 1,051 `[[file]]` entries: 696 generated icon rows, 83 generated bitmap rows and 272 written by hand. The hand-written ones include the boot logo over `ntoskrnl/inbv/resources/logo.bmp`, the eight Setup and live first-page bitmaps of [Setup art](#setup-art), the twelve logon, About, Shut Down and System Properties bitmaps of [Logon and dialog art](#logon-and-dialog-art), the Start orb, menu banner and Properties previews, fourteen pointers and five message-box icons of [Start menu and pointers](#start-menu-and-pointers), the new Afterglow preview, ten palette previews and ten theme files of the [Appearance page](#appearance-page), the style of the [Visual style](#visual-style), the wallpaper and 16 sounds of [Wallpaper and sounds](#wallpaper-and-sounds), the Show Desktop icon of [Show Desktop icon](#show-desktop-icon), the browser icon over `shell32.dll`'s `res/icons/512.ico`, the 57 card bitmaps of [Cards](#cards), and the disc icon over `boot/bootdata/icon.ico` (the autorun icon) and the Welcome program's `welcome.ico` (REL-30).

### Boot screen

The kernel's boot screen shows Afterglow's 414 x 366 logo (BOOT-1). The boot code is unchanged: it centres the logo by its size, at 113, 23, and the progress frame and bar fall on the logo's index 0 box. The shutdown screen draws the logo at the same place with the "safe to turn off" message 16 px below, at 213, 405 (three constants in `ntoskrnl/inbv/logo.h`). The copyright text, progress frame, rotating line and shutdown message are still the stock bitmaps, shown through the logo's palette. `scripts/check-boot-screen.py` checks this layout from the source tree, and with `--kernel` the logo resources in a built `ntoskrnl.exe` (BOOT-2).

Afterglow's own copyright line is a second bitmap at the bottom right, "Afterglow additions © 2026" over "Liminal HQ" (BOOT-19, ART-17). It is `ntoskrnl/inbv/resources/afterglow_copyright.bmp`, 153 x 26, resource 23, drawn with the same baseline and margin as ReactOS's copyright at the bottom left, at (465, 434). ReactOS's `copyright.bmp` is not changed. `scripts/check-boot-screen.py` checks the layout of both copyright bitmaps (BOOT-20) and, with `--kernel`, the four resources of a built kernel (BOOT-21).

From 20 to 31 December, by the machine's own clock, the boot and shutdown screens show the Christmas logo instead: the same logo with the sun in a red Santa hat, 414 x 366, `ntoskrnl/inbv/resources/logo_xmas.bmp` (resource 19), drawn through its own palette in which index 10, the innermost rose sky arc, is the hat's red (BOOT-24). Outside those dates the plain logo shows. The choice is upstream's `IsXmasTime()` in `bootanim.c`, switched on by `AFTERGLOW_XMAS_LOGO` in `ntoskrnl/include/resource.h` without `REACTOS_FANCY_BOOT`, and it is made at every boot and shutdown, so one disc shows the hat whenever it is booted in the window; deleting the `#define` removes the bitmap and the check (BOOT-25). `check-boot-screen.py` covers the bitmap and, with `--kernel`, resource 19; the `Boot frames` job boots with the guest clock set to 15 June, so CI expects the plain logo whenever it runs (BOOT-26). The hibernate strip `hibernate.bmp` (resource 2), which ReactOS never draws, is Afterglow's "Hibernating..." too (BOOT-27).

### Volume Control

With no saved choice for a mixer, `sndvol32` shows the destination (master) line, and the Properties dialog ticks the same line. A saved choice always wins (SHELL-1). The change sits in `base/applications/sndvol32` and carries no Afterglow names, so it can be offered upstream.

### Boot menu

Setup writes the installed `freeldr.ini` with the default entry (key `ReactOS`) renamed `ReactOS (Afterglow)` and the debug entries named `ReactOS (Afterglow) (Debug)` and so on (BOOT-10, BOOT-22), the minimal menu in a brown selection bar with black text, and a countdown of 10 s reading "Starting ReactOS (Afterglow) in N s" (BOOT-11, BOOT-12). A DBG build keeps upstream's 0 s and `ReactOS_KdSerial` for unattended installs. Text-mode and graphical Setup share the code. `UpdateFreeLoaderIni` is unchanged, so an install onto a disk that already has a `freeldr.ini` adds a plain `ReactOS` entry and keeps the old look (BOOT-14).

The boot CD's `freeldr.ini` (`boot/bootdata/bootcd.ini`) has the same colours, a 3 s countdown reading "Starting the selected entry in N s", and the three main entries named `ReactOS (Afterglow) …`; the debug entries below the separator are named `ReactOS (Afterglow) Setup (Debug)`, `Live (Debug)` and so on, with upstream's options (BOOT-13, BOOT-22). A blank-disk install can also list upstream's `Unknown Operating System` entry for the saved boot sector (BOOT-23).

### Screen savers

The disc's screen savers are Afterglow's own, six programs from [liminal-hq-labs/afterglow-savers](https://github.com/liminal-hq-labs/afterglow-savers) that replace ReactOS's (SHELL-100): `AGCOLLCT.SCR` "Afterglow Collection", `AGCRACK.SCR` "Afterglow Cracktro", `AGINK.SCR` "Afterglow Ink", `AGLOGON.SCR` "Afterglow Logon", `AGMAZE.SCR` "Afterglow Maze" and `AGTWILIT.SCR` "Afterglow Twilight". Each is committed as a built file in a module folder of its own under `base/applications/screensavers/` and installed in `reactos/system32` (SHELL-101); Display Properties lists each under the description string in the file's resources, which `savers.toml` records as `title`. ReactOS's `3dtext` and `logon` savers are not built or installed, and neither are the rosapps ones (REL-27); their source stays in the tree. The screen saver is off by default: `ScreenSaveActive` is `0` and there is no `SCRNSAVE.EXE` until a person picks one. The six files total about 1.1 MB on the disc. The saver repository's Quill saver, `AGQUILL.SCR`, is not shipped.

### Logon screen saver

Winlogon can run a screen saver at the logon screen, with nobody logged on (SHELL-19). When the system has been idle for the screen saver timeout, win32k asks winlogon to start the saver named by `SCRNSAVE.EXE` in `.DEFAULT` (`HKEY_USERS\.DEFAULT`, SYSTEM's own `HKCU`). Winlogon starts it as SYSTEM on `WinSta0\Winlogon`. A start request that queued before the last input is ignored, so a saver the person has just dismissed does not come back (SHELL-20). The logged-on behaviour is unchanged. The logon screen has the Afterglow saver selected (SHELL-25), described below.

The saver for it is `AGLOGON.SCR`, "Afterglow Logon": a separate Liminal HQ program, `Apache-2.0 OR MIT`, written and built in [liminal-hq-labs/afterglow-savers](https://github.com/liminal-hq-labs/afterglow-savers) and committed here as a built file (SHELL-21), like the art but pinned by its source commit (see [docs/savers.md](docs/savers.md)). It draws the Start orb's sun mark wandering a dark sky (the default) or halos rippling from a small sun, chosen by the `Style` setting, and has a settings dialog (`/c`) with a live pane; its settings are kept under `HKEY_USERS\.DEFAULT\Software\Liminal HQ\Afterglow Screensavers` and only an administrator can change them (SHELL-125). The file is 104,960 bytes. It copies only the pixels that changed to the screen (SHELL-132).

- `assets/afterglow/savers.toml` pins the saver repository's `commit` and the SHA-256 of its uncompressed tar, the build `script` and the Rust `toolchain`, and lists each built file: `name`, `to`, `title`, `sha256`, `bytes` and the two licences. The pin is a merged commit of the saver repository's `main` (SHELL-124).
- The file is `base/applications/screensavers/aglogon/AGLOGON.SCR`. Its `CMakeLists.txt` installs it in `reactos/system32` on the boot CD (inside `reactos.cab`) and the live CD, like the other Afterglow savers (SHELL-23). ReactOS's `logon.scr` is not built (SHELL-100).
- `python3 scripts/check-savers.py --check` requires the committed file to equal the manifest's SHA-256 and size, to be named by its `CMakeLists.txt` and to carry its `title`, and the module list to add those folders and no ReactOS saver; CI's `Savers` job runs it (SHELL-22). It does not rebuild.
- `media/inf/syssetup.inf` selects it for the logon screen of an installed system only: its `LogonScreenSaver` section, which `RegisterDlls` in `wizard.c` installs after `RegistrationPhase2` as SYSTEM, once the Default User hive is saved, writes `SCRNSAVE.EXE` (`%11%\AGLOGON.SCR`, REG_SZ), `ScreenSaveActive` `1` and `ScreenSaverIsSecure` `0` into `.DEFAULT`. The timeout is 600 s, `hivedef.inf`'s value. A person's own profile has no saver: `CreateUserHive` in `dll/win32/userenv/registry.c` fills a new profile by copying the live `.DEFAULT` key, so after the copy it deletes `SCRNSAVE.EXE` and sets `ScreenSaveActive` to `0` in the new hive (SHELL-130). The live disc does not select it either, because its live shell runs as SYSTEM with the same profile (SHELL-25).
- `README-AFTERGLOW.txt` names the program, its licence, its source repository and the pinned commit, and the written offer covers it (SHELL-24).
- Display Properties > Screensaver sizes its preview window to the monitor as drawn: `GetPreviewScreenRect` in `dll/cpl/desk/screensaver.c` scales the monitor bitmap's screen rectangle (`MONITOR_*`) by the preview control's size over the bitmap's size, so any saver's `/p` fills the little monitor's screen at any dialog font and at any size of the bitmap (SHELL-117).
- Display Properties > Settings creates its "Less" and "More" labels before the resolution slider, so the slider is drawn over them and its focus rectangle stays whole; the labels' coordinates are ReactOS's (SHELL-144).

### Welcome tour

Afterglow's welcome tour is Porchlight, `AGPORCH.EXE`, window title "Welcome to Afterglow": a short paged tour of what changed and where the settings are, written and built in [liminal-hq-labs/afterglow-porchlight](https://github.com/liminal-hq-labs/afterglow-porchlight) and committed here as a built file, pinned by source commit in `assets/afterglow/apps.toml` (SHELL-118, see [docs/apps.md](docs/apps.md)). `Apache-2.0 OR MIT`, with no ReactOS code in it.

- **Where.** On an installed system the program is in `\Program Files\Afterglow\Porchlight` and its thirteen pictures in `images` under it; the live disc has the same folders under its root (SHELL-120). Setup copies files to a directory that starts with `\` from the root of the installation partition. The ten palette previews are the files Setup's Appearance page shows, copied under the tour's names (SHELL-119).
- **Start menu.** "Welcome to Afterglow" is in the Programs folder, from `afterglow_shortcuts.inf`, which Setup reads when it is on the disc. It always opens the tour. The live disc's Start menu has the same entry as a prebuilt link.
- **First logon.** The default user's `Run` key has `AfterglowPorchlight` (`"%SystemDrive%\Program Files\Afterglow\Porchlight\AGPORCH.EXE" /startup`), so each new user sees the tour at the first logon, and at every logon until they untick "Show this at startup", which deletes the value for them (SHELL-121). With `/startup` the program shows nothing on the live disc (`MiniNT`), in safe mode, or when `HKLM\Software\Liminal HQ\Afterglow Porchlight` `Autostart` is `0`.
- **Switch.** `AFTERGLOW_PORCHLIGHT` = `autostart` (default), `menu` (no `Run` value) or `off` (nothing on the disc) (SHELL-122).
- A remix's `pages*.toml`, `settings.toml` and pictures go in the program's folder; the program reads them there before its own.

### Afterfetch

Afterfetch, `afterfetch.exe`, prints a short system summary beside an Afterglow sun, in the style of neofetch. It is written and built in [liminal-hq-labs/afterfetch](https://github.com/liminal-hq-labs/afterfetch) and committed here as a built file, pinned by source commit in `assets/afterglow/apps.toml` (SHELL-126, see [docs/apps.md](docs/apps.md)). `Apache-2.0 OR MIT`, with no ReactOS code in it.

- **Where.** `afterfetch.exe` and the four shims are in the `system32` folder on an installed system and on the live disc, so every command prompt finds them (SHELL-127). There is no Start menu entry: it is a command-line program.
- **Names.** `neofetch`, `fastfetch`, `screenfetch` and `winfetch` are one-line batch files, `@afterfetch.exe %*`, that run the program with the arguments given, so `neofetch --plain` works and an option the program does not know prints its own message and exits 2 (SHELL-128).
- **Switch.** `AFTERGLOW_AFTERFETCH` = `on` (default) or `off` (nothing on the disc) (SHELL-129).

### Licences on the disc

The boot CD carries the licence and credit texts and an Afterglow readme (REL-10 to REL-13). `LICENSES\` at the disc root holds ReactOS's `COPYING`, `COPYING.LIB`, `COPYING3`, `COPYING3.LIB`, `COPYING.ARM` and `CREDITS`, the third-party list as `THIRD-PARTY.txt`, and Liminal HQ's `LICENSE-APACHE` and `LICENSE-MIT`. `README-AFTERGLOW.txt` and `AFTERGLOW-CHANGES.txt`, a plain-language list of what Afterglow changes (REL-29), sit at the disc root next to ReactOS's `readme.txt` and carries the line "Afterglow additions (C) 2026 Liminal HQ" after a credit to the ReactOS Team (REL-25). The same files are installed in the Windows folder. The live disc's desktop has an "Afterglow Read Me" shortcut. The readme states that the build is unofficial, where to report bugs and where the corresponding source is, with a written offer.

### Setup art

Setup and the live disc's first page use Afterglow's Dusk art (SETUP-10), all rendered by `scripts/sync-art.py` from `desktop/setup`, `desktop/dialogs` and `desktop/logon` at the pin:

- `base/setup/reactos/res/watermark.bmp` and `header.bmp`: the Welcome page's 164 x 400 watermark and the 49 x 49 header mark of `reactos.exe`, the program the live disc's language and start pages belong to.
- `dll/win32/syssetup/resources/watermark.bmp` and `header.bmp`: the same two renders for the second-stage wizard (one render feeds both targets).
- `dll/win32/syssetup/resources/reactos.bmp` (413 x 72 status banner) and `line.bmp` (413 x 5 rule), the second-stage status box and Finish page.
- `base/system/userinit/res/rosbitmap.bmp` and `rosbitmap_mask.bmp`: the 320 x 159 live-disc logo and its alpha mask.

The watermark is 24-bit and replaces the stock 8-bit file in place, with no extra section (SETUP-11). The watermark shows only its first 314 or so rows at 96 DPI, and the art keeps its text above row 300. On a 16-colour VGA fallback the 24-bit watermark bands.

### Logon and dialog art

The logon and status box, the About ReactOS box, the Shut Down and Log Off dialogs and System Properties use Afterglow's art (SHELL-32 to SHELL-35), rendered by `scripts/sync-art.py` from `desktop/dialogs`, `desktop/logon` and `desktop/setup` at the pin. Each file has the stock size and bit depth, and no `.rc`, `.h` or C file changes:

- `dll/win32/msgina/resources/`: `reactos.bmp` and `line.bmp` (the About banner and rule, which keep ReactOS's copyright line), and `dlg_bg.bmp`, `reactos_flag.bmp` and `image_strip.bmp` for Shut Down.
- `dll/win32/shell32/res/bitmaps/`: the same banner and rule for the About box, and `dlg_bg.bmp`, `reactos_flag.bmp` and `image_strip.bmp` for Shut Down and Log Off.
- `dll/cpl/sysdm/resources/rosbitmap.bmp` and `rosbitmap_mask.bmp`: the live-disc logo on System Properties.

The text, links, licence and credits on these screens stay ReactOS's.

### Dialog and toolbar bitmaps

Fifty-four dialog, wizard and toolbar bitmaps that the stock disc draws in ReactOS's style take Afterglow's art (ART-41, ART-45). They are rendered by `scripts/sync-art.py` from `desktop/icons/bmp` at the pin, written into the generated bitmap block of `art.toml` (one hand row, ART-48), and committed over the stock files. Each has the stock size and no `.rc`, `.h` or C file changes; where stock is 4-bit or 8-bit the new file is 24-bit, which the programs load at the screen's depth. One commit per module family keeps each one revertable alone.

- The wizard panels and headers: Found New Hardware (`newdev.dll` 100, 101), Add Hardware (`hdwwiz.cpl` 50, 51), Create Shortcut (`appwiz.cpl` 5002 and its unused twin 5001), the Extract Wizard (`zipfldr.dll` 200, 201) and the certificate wizard and its three pictures (`cryptui.dll` 201 to 203, 205, 206), plus the credential prompt banner (`credui.dll` 200).
- The toolbars and strips: Services (`servman.exe` 10000 to 10008), the image viewer (`shimgvw.dll` 50 to 65), Device Manager (`devmgr.dll` 21, 22), the Security tab's user strip (`aclui.dll` 1001), Task Manager's tray meter ground (`taskmgr.exe` 153) and the Explorer Go button (`browseui.dll` 230, 231).
- The nine strips the old patch could not ship, because stock stores them as `BI_BITFIELDS` and its patcher could not write such a file: `comctl32.dll` 120, 121, 124, 125, 130 and 131 (standard, view and history, 16 and 24 px), `hhctrl.ocx` 1000, 1001 and `ieframe.dll` 1400. The new files are 32-bit `BI_RGB` with straight alpha and 0,0,0,0 for transparent pixels, the form `devmgr.dll` 22 and `browseui.dll` 230 already ship, and QEMU frames show seven of the nine keeping their transparent edges (ART-46).
- The Display Properties monitor (`desk.cpl` 1001) is Afterglow's. The art's background is `(254, 0, 255)` (the renderer moves any art pixel equal to the key one step off it), so `MONITOR_ALPHA` in `dll/cpl/desk/desk.h` keys out `(254, 0, 255)` (ART-47).

### Remaining bitmaps and animations

The sweep is closed (ART-53). The rest of the stock disc's bitmaps and animations take Afterglow's art, with the stock sizes:

- The Explorer toolbar strips (`browseui.dll` 214 to 217, the 24 and 16 px strips Control Panel and My Computer use) and the toolbars of Paint (`iconbar`, `fontstoolbar`), WordPad (`toolbar`, `formatbar`), Media Player (eight buttons) and Sound Recorder (ten buttons), and the Minesweeper board (`faces`, `leds`, `mines`), as generated bitmap rows.
- The boot screen's other bitmaps: the rotating line, the "safe to turn off" message, the two bars, and the text-mode header and footer (`hwksta`, `fwksta`). The progress frame (`progress.bmp`) is the flat stock one, kept by the owner's choice (ART-60). The workstation text-mode screen (an installed system started with `/SOS`) is dusk, in the logo's 16 colours (ART-57); the Live and Setup entries run as a server and draw the server header and footer (`hserver`, `fserver`), the same art with the screen's server colours (ART-58, ART-59). The hibernate strip is BOOT-27's.
- The Remote Desktop Connection header (`mstsc.exe` 1100) and the file copy, move and delete animations of `shell32.dll` (AVI 160, 161, 167, 168 and 164, 169; 272 x 60, RLE8, 10 frames a second). `scripts/sync-art.py` takes `desktop/avi` from `gen_avi.py` (ART-54).

`scripts/check-bitmaps.py --strict` keeps every other bitmap and AVI of a built module in `assets/afterglow/bitmaps-keep.toml` with a reason, so a resource nobody listed is a red check (ART-42). The Welcome program's `title.bmp` (the owner's design), the time-zone map, the language bar's `Bitmap-154.bmp` and `Bitmap-155.bmp`, Explorer's `240.bmp` and Remote Desktop's colour spectrum stay stock by the owner's decision (ART-55), and fourteen small dialog bitmaps with no Afterglow art stay stock as `legacy` (ART-56).

### Start menu and pointers

The Start button, the Start menu's side banner and the Taskbar and Start Menu Properties previews use Afterglow's art (SHELL-36, SHELL-37), as do the standard mouse pointers (SHELL-38) and the message-box icons (SHELL-40), rendered by `scripts/sync-art.py` from `desktop/start`, `desktop/icons` and `desktop/pointers` at the pin. The bitmaps have the stock size, the pointers and icons the stock slot size, and no `.rc`, `.h` or C file changes:

- `base/shell/explorer/res/bmp/143.bmp`: the 25 x 20 Start button orb, replacing the ReactOS flag.
- `base/shell/explorer/res/bmp/158.bmp`: the 21 x 233 Start menu side banner, replacing the "ReactOS" wordmark.
- `base/shell/explorer/res/bmp/145.bmp` to `155.bmp`, `170.bmp`, `171.bmp` and `180.bmp` to `189.bmp`: the 23 previews on the pages of Taskbar and Start Menu Properties. They are 24-bit, where stock has 4-bit and 8-bit files; the dialog loads them at the screen's depth.
- `win32ss/user/user32/resources/ocr_*.cur`: the arrow, text cursor, busy, crosshair, up arrow, four resize pointers, move, unavailable, working, help and link hand (14 files). Each is one 32 x 32 32-bit frame; the busy and working pointers are the static images, not animated. The `pen`, `icon`, `size`, `cdautostart` and `dragobject` pointers and the pointer scheme names stay stock (SHELL-39).
- `win32ss/user/user32/resources/oic_{sample,bang,ques,hand,note}.ico`: the default program icon and the warning, question, error and information icons of message boxes. Each has 16, 32 and 48 px 32-bit frames. The title-bar logo icon `oic_reactos.ico` (group 105) takes the Afterglow mark (ART-30, ART-38).

Dismissing the Start menu with Esc makes the window that was active before it active again, as on Windows; a window the menu starts, or a click on another window, keeps the focus (SHELL-148). `scripts/tests/test_start_menu_reactivate.py` guards it.

### Cards

Solitaire and Spider draw Afterglow's cards (ART-22, SHELL-63). `scripts/sync-art.py` renders 57 bitmaps from `desktop/cards` at the pin and commits them over the stock files in `dll/win32/cards/res/default/`, the default card style that `cards.dll` embeds:

- The 52 faces in the classic style, the Free Cell card (resource 53) and the joker (66): `Clubs_Ace.bmp` to `Spades_King.bmp`, `FreeCard.bmp` and `Joker.bmp`. The classic faces are the shipped style; the horizon and pixel faces stay in the themes repository as alternatives and are not taken (ART-23).
- The sunset card back over `Background_1.bmp` (resource 54, the default back) and the tic-tac-toe `XSign.bmp` and `OSign.bmp` (67, 68). `Background_2.bmp` to `Background_12.bmp`, the other eleven selectable backs, are Afterglow's too (rings, horizon, lantern, moon, ridges, stars, waves, aurora, petals, sail and path), all with no ReactOS logo (ART-53).
- Each bitmap is 72 x 112, the stock size, but 24-bit where stock is 8-bit (24,246 bytes against 9,142). `cards.rc` is unchanged: `cardlib` loads each with `LoadBitmap` and copies it with `BitBlt`, so the depth does not matter. The `[[file]]` rows give `module_licence = "LGPL-2.1-or-later"`, the licence of `cards.dll`.

The table is the dusk felt `#1f2554`, the deepest tone of the card back's sky. `CardWindow::CardWindow` in `sdk/lib/3rdparty/cardlib/cardwindow.cpp` sets it as the base colour, and `cardlib` calculates the empty piles, buttons and highlights from that one colour, so Solitaire and Spider (the programs that link `cardlib`) change together with no change of their own (SHELL-63). A dated notice marks the changed line.

### Pointer shadow

When the pointer shadow setting is on (SHELL-51), `GreSetPointerShape` in `win32ss/gdi/eng/mouse.c` lays a soft black shadow under every 32-bit pointer before the display driver sees it (SHELL-49). The shadow is the pointer's own alpha shifted 3 px right and down, blurred with two 3 x 3 box passes (radius 2) and drawn at 45% opacity; the bitmap grows by 5 px each way, right and below, so the hot spot does not move (SHELL-50). It is done once per shape change, for screens deeper than 8 bits. Pointers that are not 32-bit (monochrome or 16-colour AND/XOR shapes: the stock `pen`, `icon`, `size`, `cdautostart` and `dragobject` pointers, and many applications') get no shadow. The text cursor is shadowed like the rest. The Mouse control panel's "Enable pointer shadow" box works at once: `SPI_SETCURSORSHADOW` makes the next mouse move send the shape again.

### UI font

Dialogs and windows use "Afterglow UI" (SHELL-80, SHELL-81): `MS Shell Dlg` and `MS Shell Dlg 2` map to it in Setup's and the live disc's hives for Latin code pages, and the six `WindowMetrics` fonts name it at `lfHeight` -11. It is Selawik 1.01 scaled by 12/11 and renamed, in three styles (`media/fonts/aglui.ttf`, `agluisb.ttf`, `agluib.ttf`, about 110 KB), under the SIL Open Font License 1.1; `assets/afterglow/fonts.toml` pins its source and `scripts/build-ui-font.py --check` proves the files. It has no Cyrillic, Greek or CJK, which `FontLink` takes from Tahoma and the CJK fonts; the other code pages keep Tahoma. The mapping is read at start-up, so it shows on a fresh install and after a restart. The Tahoma file stays for programs that ask for it. Dialogs are laid out in dialog units, which GDI sizes from the dialog font, so the face is built to measure like Tahoma 8 pt: its horizontal and vertical metrics are condensed to 9/10 and its line height is 13 px at 8 pt, which gives the dialog unit of 6 x 13 px that ReactOS's dialogs, banners and icons are drawn for (SHELL-89, SHELL-90). Every dialog keeps its stock size and fixed-pixel art fills it, while the letters stay as tall as Segoe UI at 9 pt. `scripts/check-dialog-units.py` fails the `Fonts` CI job if the unit or the width of the alphabet drifts from Tahoma's (SHELL-91), and the `Boot frames` check holds the LiveCD dialog in its stock place (SHELL-92).

### Font hinting

Text is hinted lightly by default (SHELL-75 to SHELL-77). `HKCU\Control Panel\Desktop` `AfterglowFontHinting` (`REG_DWORD`: 0 none, 1 light, 2 full) and `AfterglowStemDarkening` (0 or 1) are read when a user logs on; both default to 1. Light hinting snaps glyphs to the pixel grid vertically only (`FT_LOAD_TARGET_LIGHT`), which keeps the widths of an unhinted font, such as the UI font that follows, close to its design; stem darkening thickens thin stems at small sizes. Every glyph load uses one target (`IntGetLoadTarget` in `win32ss/gdi/ntgdi/freetype.c`: text, `GetGlyphOutline` and the character widths), so the extents a program measures equal the glyphs it draws, and the hinting is part of the glyph cache key. Text drawn without smoothing keeps full hinting. A hinted TrueType font such as Tahoma looks as before. A list box (user32's, and comctl32 version 6's) draws an item's text clipped to the item rectangle, not to the width of the text, so glyph ink that passes the advance (Afterglow UI's round digits by one column at 8 pt) is not cut off (SHELL-112).

### Font smoothing

The "Smooth edges of screen fonts" box and the Effects page's method work (SHELL-52). `IntGetFontRenderMode` in `win32ss/gdi/ntgdi/freetype.c` draws text with greyscale anti-aliasing when `FontSmoothing` is on and with hard mono edges when it is off; `ANTIALIASED_QUALITY` and `NONANTIALIASED_QUALITY` fonts keep their own choice and `DRAFT_QUALITY` stays light. New users start with smoothing on and the Standard type (SHELL-53), which is the look text has always had here. Open windows pick a change up when they repaint.

#### ClearType (subpixel) text

Setting `FontSmoothingType` to 2 (the Effects page's "ClearType" entry, or `SPI_SETFONTSMOOTHINGTYPE`) draws text with LCD glyphs, one coverage sample for each of a pixel's red, green and blue parts (SHELL-105 to SHELL-108). It takes effect at once for text drawn afterwards, and the default stays Standard greyscale. FreeType's own LCD technology, Harmony, renders the glyphs, so no filter is configured (`FT_CONFIG_OPTION_SUBPIXEL_RENDERING` is off). `IntGetGlyphRenderMode` chooses LCD for `DEFAULT_QUALITY`, `PROOF_QUALITY` and `CLEARTYPE_QUALITY` fonts when smoothing is on, the text has no rotation or scaling, and the destination is 16, 24 or 32 bits a pixel; `ANTIALIASED_QUALITY`, `DRAFT_QUALITY`, rotated or scaled text and 4 and 8 bit destinations stay greyscale. Advances and extents do not change, because the glyph is loaded with the same target (light hinting by default) in both modes. `LcdBltMask` in `win32ss/gdi/eng/bitblt.c` blends each colour channel with its own coverage; glyphs travel as 24 bpp masks. `FontSmoothingOrientation` is 1 for an RGB panel (the default) and 0 for BGR, which swaps the red and blue samples. `FontSmoothingGamma` (1000 to 2200, default 1400) is the contrast: where the text is lighter than the ground, coverage goes through a curve that thickens it (1000 leaves it as it is); dark text on a light ground is not changed, and greyscale text is not changed by it (SHELL-108). A glyph a font supplies as a bitmap, such as Marlett's menu arrows, is drawn grey in the same path (SHELL-110). The Effects page's entry reads "ClearType" in English (SHELL-111).
Mouse Properties applies a pointer scheme at once (SHELL-59, SHELL-60). `SystemParametersInfo(SPI_SETCURSORS)` reads the 14 values `Arrow`, `Help`, `AppStarting`, `Wait`, `Crosshair`, `IBeam`, `No`, `SizeNS`, `SizeWE`, `SizeNWSE`, `SizeNESW`, `SizeAll`, `UpArrow` and `Hand` of `HKCU\Control Panel\Cursors`. A value that names a `.cur` file loads it at its own size, and an empty value or a file that does not load restores the built-in pointer. Each system cursor is replaced in place, so open windows and the pointer on screen change without a logoff. The same is done when a user logs on (SHELL-61). A value that names an `.ani` file loads an animated pointer (SHELL-67); the `NWPen` slot is not applied.

An animated pointer (an `.ani` file, set through Mouse Properties or `SetSystemCursor`, or any program's own) steps through its frames while it is the pointer on screen (SHELL-67). Each step lasts its rate in jiffies of 1/60 s, in the order of the file's `seq` chunk or the frames as they come, and the sequence restarts each time the pointer changes to it. A hidden pointer keeps its step. The built-in busy and working pointers stay the static images of SHELL-38.

### Visual style

The Afterglow visual style is installed with the stock styles as `Resources\Themes\Afterglow\afterglow.msstyles` (SHELL-41). It is built by afterglow-themes (`desktop/style/render.py`: its generator, then `llvm-rc` and `lld-link /Brepro`) and committed as the built file `media/themes/Afterglow/afterglow.msstyles`, 834,560 bytes, SHA-256 `b260b43b6828a7935546b3a69a61e8b6f33102bb9702573052cd601195413362` (ART-18). The `Art` job installs `llvm lld clang` to rebuild it and requires that sum. Afterglow is the default style (SHELL-42), with the caption sizes and title colours it needs in the user hive (SHELL-43); the four stock styles stay installed.

A themed window's caption buttons are drawn where its current size puts them whenever its frame is painted, so maximizing a window leaves no second set of buttons at the old width and restoring it leaves none missing (SHELL-137). `ThemeHandleNCPaint` in `dll/win32/uxtheme/nonclient.c` recomputes the button rectangles before it paints, because `SetWindowPos` paints the frame before it sends the `WM_WINDOWPOSCHANGED` that used to recompute them. `scripts/tests/test_caption_buttons.py` guards the order (SHELL-138).

A window that is restored, or resized smaller, repaints its whole new frame: no strip of its old client area is left where the new right and bottom sides of the frame are (SHELL-139). `co_WinPosSetWindowPos` in `win32ss/user/ntuser/winpos.c` copies the old pixels it keeps into the new client area only. `scripts/tests/test_restore_frame.py` guards it (SHELL-140).

A menu bar that gains or loses an item is repainted at once: Task Manager's "Windows" menu appears and disappears as the tab changes, and the bar shows the new items without a resize (SHELL-145). `DrawMenuBar` changes the frame without changing the window's size, and `co_WinPosSetWindowPos` copies only the client area for a frame change, so the frame is repainted. `scripts/tests/test_menu_bar_frame.py` guards it (SHELL-146).

Switching the visual style resizes every open window's frame at once: after Display Properties changes from the Classic Theme to the Afterglow style (or back), the caption, the menu bar and the client area of Notepad, Task Manager and every other window already use the new sizes, with no maximize and restore (SHELL-149). `SPI_SETNONCLIENTMETRICS` sends each top-level window a frame change from `UserSystemParametersInfo`, after `InitMetrics` has made the new sizes current. `scripts/tests/test_nc_metrics_order.py` guards the order (SHELL-150).

A window's frame is never painted over a window in front of it. When another process shows a window while a frame is being painted (the welcome tour's frame turning inactive as System Properties opens over it), the frame's DC follows the new window at once: `DceResetActiveDCEs` in `win32ss/user/ntuser/windc.c` updates the visible region of a cache DC in use by another process too, clipped to what that DC could already draw on, through `GDIOBJ_LockObjectEx` in `win32ss/gdi/ntgdi/gdiobj.c` (SHELL-141). `scripts/tests/test_frame_clip.py` guards it (SHELL-142).

Applying a visual style leaves the stacking order of the open windows as it was: the Display Properties dialog that applied it stays in front of Notepad and Task Manager (SHELL-151). Setting a window region (every themed window gets one when the style changes) does not raise the window, as in Windows; `NtUserSetWindowRgn` in `win32ss/user/ntuser/winpos.c` passes `SWP_NOZORDER`. `scripts/tests/test_set_window_rgn_z_order.py` guards it (SHELL-152).

### Appearance page

The second-stage Setup wizard's Appearance page is a gallery (SETUP-50): a large 220 x 199 picture of the chosen palette and mode on the left, with its name in bold above it, and a 3 x 2 grid of 72 x 65 thumbnails on the right, each with its name, then a "Mode:" row with a Dark and a Light radio button under the grid. The grid holds the five Afterglow palettes, Dusk, Ember, Aurora, Graphite and Indigo, then Classic last (SETUP-35, SETUP-36), and its thumbnails follow the chosen mode, so choosing Light shows all five Light palettes at once. The chosen thumbnail has a 3 px gold ring (the highlight colour when high contrast is on) and its name is highlighted while the grid has focus. Dusk dark is the default. Classic has one mode, so its radio buttons are disabled. The page is reachable by keyboard: Alt+P goes to the grid, the arrow keys move through it (Left and Right one thumbnail, Up and Down one row), Home goes to Dusk and End to Classic, none wraps, Alt+D and Alt+L pick the mode, and a click on a thumbnail picks it. The grid is one owner-drawn control, `SetupThemeGallery` in `wizard.c` (SETUP-53), that knows a count, a bitmap and a name for each item and nothing about themes; its window text names the choice ("Ember, 2/6") and it raises the name and selection events (SETUP-54). The pictures are 24-bit bitmaps rendered from the themes' one template, a large and a thumbnail for each palette and mode and for Classic, which is drawn in the same template with the classic colours (SETUP-51, SETUP-52); they total under 1.7 MB and `syssetup.dll` stays under 3 MiB, both checked in CI (SETUP-56). The stock styles Lautus, Lunar and Mizu are not on the page; they stay installed and selectable in Display Properties.

The page selects what the setup INF names, as before (SETUP-36): the classic look when `[Shell] DefaultThemesOff` is `yes` or no file is named, a `.theme` file's own palette and mode, and for a `.msstyles` file the first palette whose theme file names that style, so an answer file that still names `afterglow.msstyles` selects Dusk dark. A file that matches nothing, for example `lautus.msstyles`, selects nothing, the radio buttons and the large picture are empty and no thumbnail is chosen, Next applies nothing and the style `PreprocessUnattend` applied stays. A choice is applied once, when the person presses Next, and only when it differs from what is applied (SETUP-37): switching styles live in a row has crashed `win32k`, and the pictures show the choice at once. Going back to the page keeps the choice and does not apply it twice. An unattended install skips the page.

The strings are the palette names, "Dusk", "Ember", "Aurora", "Graphite" and "Indigo", in all 34 languages, and "&Palette:", "Mode:", "&Dark" and "&Light" in English in all of them (SETUP-38, SETUP-55). The old strip's entries and strings for Lautus, Lunar, Mizu and Afterglow stay in the files, unused.

Ten Afterglow theme files, a palette (Dusk, Ember, Aurora, Graphite, Indigo) in a dark and a light mode (`dusk.theme`, `dusk-light.theme`, and so on), are installed beside the style in `Resources\Themes\Afterglow` (SETUP-30). Each is a Windows-format `.theme` file with CRLF line ends that names the style, one of its colour schemes (`ColorStyle`, for example "Ember Light"), the size, and a wallpaper in `Web\Wallpaper` of the same name. The ten matching 180 x 163 previews are bitmap resources of `syssetup.dll`, `IDB_DUSK` to `IDB_INDIGOLIGHT`, shown by the page (SETUP-31). The dark previews show the palette's dark chrome over the classic window body, as the dark styles draw real windows (ART-40). Their `[Control Panel\Cursors]` section names the scheme "Afterglow Default", the registry's default pointer scheme (SHELL-74); nothing reads that section yet.

Setup applies a theme file through `EnableVisualTheme` (SETUP-32, SETUP-33). From a `.theme` file it reads `[VisualStyles]` `Path`, `ColorStyle` and `Size`, and runs `desk.cpl,,2 /Action:ActivateMSTheme /file:"<style>" /color:"<ColorStyle>" /size:"<Size>"`; `desk.cpl` activates that colour scheme of the style and copies its system colours to the user (a name the style does not have falls back to its first scheme, Dusk). It then writes `Wallpaper` (`REG_SZ`, which userinit expands), `TileWallpaper` and `WallpaperStyle` from `[Control Panel\Desktop]` to the user's desktop settings, which the desktop reads when the user logs on; a value the file lacks is left as it is. Setup's own desktop is not repainted, and the cursor, sound and console sections are not read. A `.msstyles` file or no file works as before: `CustomDefaultThemeFile` in both `unattend.inf` files still names `afterglow.msstyles`, which selects the style's first scheme, Dusk, with no wallpaper written (SETUP-34).

### Wallpaper and sounds

Twenty Afterglow wallpapers, 1024 x 768 24-bit BMPs, are installed in `Web\Wallpaper`: five palettes (Dusk, Ember, Aurora, Graphite, Indigo), each dark and light, smooth and stepped, named as Display Properties shows them (`Dusk.bmp`, `Dusk Light.bmp`, `Dusk Stepped.bmp`, `Dusk Light Stepped.bmp`, and so on; ART-24, REL-32). The default is `Dusk.bmp`, named by `Control Panel\Desktop` `Wallpaper`, with the existing Fill style (SHELL-45). The stock wallpapers are not in the image: `ENABLE_WALLPAPERS` stays OFF. The sound scheme is 16 synthesized WAV files in `reactos\media` (ART-21, SHELL-46) and the "Afterglow" scheme, which `hivedef.inf` selects and maps to 28 events (SHELL-47); 27 of them play a sound where one did before (SHELL-48). "ReactOS Default" and "No sounds" stay in the list.

### Show Desktop icon

The taskbar's Show Desktop button asks for icon 110 in `imageres.dll` and falls back to the Desktop folder's icon in `shell32.dll`. 0.4.16 has no `imageres.dll`, so Afterglow adds one: `dll/win32/imageres` builds a resource-only module (no code, no exports) with one icon group, 110, which is Afterglow's `showdesktop.ico` at 16, 32 and 48 px (SHELL-55, SHELL-56). The disc installs it as `reactos\system32\imageres.dll`, live and installed, and nothing in Explorer or the registry changes.

The "Internet Browser" icon (`shell32.dll` 512 and 239, shown on the installed desktop) is Afterglow's browser icon, the same art as `iexplore.exe`'s (SHELL-57).

### Desktop icons

The desktop hides its icons when `HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced` `HideIcons` is 1 or the policy `HKCU\Software\Microsoft\Windows\CurrentVersion\Policies\Explorer` `NoDesktop` is 1, as on Windows XP and Server 2003; `NoDesktop` also takes away the desktop's context menu (SHELL-135). The shell reads both when it starts and again on every `WM_SETTINGCHANGE`, so `HideIcons` written through `SHGetSetSettings` (which broadcasts) and `NoDesktop` followed by a `"Policy"` setting change take effect at once; a value written with `reg add` alone takes effect at the next shell start, because the shell caches both. Folder windows, the taskbar and the Start menu do not change. A Remix Builder remix can use either value for `desktop.hide_icons`. `scripts/tests/test_desktop_hide_icons.py` guards the sources (SHELL-136).

### Quick Launch

The taskbar has a Quick Launch band to the left of the task buttons, on by default (SHELL-86, SHELL-87). It is `browseui`'s own `CISFBand` over `%APPDATA%\Microsoft\Internet Explorer\Quick Launch`, the band the taskbar's Toolbars menu adds; `rshell.dll` is not shipped. The explorer reads `HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced\ShowQuickLaunch` (a missing value is off, `hivedef.inf` writes 1 for a new profile) and adds the band from a short timer after the tray's first layout, so that the task band already has its width. "Show Quick Launch" in Taskbar Properties writes the same value and adds or removes the band when Apply or OK is pressed, and the Toolbars menu toggles the same band. The folder holds Explorer and Command Prompt on the live disc and also the Applications Manager and the Internet Browser on an installed system; Show Desktop is the tray's end button, not a Quick Launch item (SHELL-44). A band layout is not saved between sessions (`CBandSite` cannot save one), so a band added or removed from the Toolbars menu lasts until the next sign-in.

### Text-mode palette

Text-mode Setup and the full-screen console use Afterglow's 16 colours (SETUP-13): the navy `#121741` background, cream `#fff3de` text and bars, gold `#e89930` progress and bright gold `#ffaa40` highlight, with the rest from Afterglow's Ember console colours. They are the `DefaultPalette[]` table in `drivers/setup/blue/blue.c`, and the attribute registers send each index to its own DAC entry, so all 16 colours are the table's (SETUP-14). The same driver serves the live and installed systems' full-screen console, so those are tinted too; the bugcheck screen is bootvid's and is not. `scripts/tests/test_textmode_palette.py` reads both tables and checks the shown six-bit colours for 4.5:1 text contrast and 3:1 bar contrast (SETUP-15).

### Afterglow version

The disc has its own version, apart from ReactOS's: "Afterglow for ReactOS 0.1.0 alpha 1" (REL-33). It is a pre-release, and the first tag is `v0.1.0-alpha.1`. `AFTERGLOW_VERSION_STR` in `sdk/include/reactos/afterglow.h` is the one place it is set in code, so a bump is a one-line change there (REL-33). It is shown, in English in every language (REL-34), in these places:

- System Properties, General tab: a line "Afterglow 0.1.0 alpha 1" under the ReactOS version and revision, made in `dll/cpl/sysdm/general.c` and not in the dialog templates.
- The About box (winver and the shell's About ReactOS): "Afterglow for ReactOS 0.1.0 alpha 1" as the first line of the text under the copyright line, above any compatibility line the caller passes. The ReactOS version line is unchanged.
- `cmd`'s startup banner, and `ver` after its "Running on" line: "Afterglow for ReactOS 0.1.0 alpha 1 (unofficial, based on ReactOS 0.4.16)".
- `docs/disc/README-AFTERGLOW.txt` and `docs/disc/AFTERGLOW-CHANGES.txt`, in their headings, changed by hand with the header (REL-35).

The boot screen, its bitmap and the boot frame goldens do not carry the version, so the Boot frames check is not affected. ReactOS's own version, name and notices are not changed (REL-20).

### Copyright notices

ReactOS's own copyright text is never removed or edited (REL-20). Where ReactOS shows a copyright line to a user, Afterglow's line follows it (REL-19): "Afterglow additions © 2026 Liminal HQ", or "Afterglow additions (C) 2026 Liminal HQ" in the console, which has no © in its code pages. The line is added in these places and no others (REL-21 to REL-23):

- `cmd`'s startup banner, and `ver` with a switch, after "(C) Copyright 1996-2026 ReactOS Team." The line is English in every language.
- The About box's Authors list, as a third entry after the WINE and ReactOS lines.
- The System Properties credits (Ctrl or Shift and a double click on the logo), as a closing section "Afterglow for ReactOS (unofficial)" and "Liminal HQ".

The holder, the year and both forms are defined in `sdk/include/reactos/afterglow.h`; the credits string in `dll/cpl/sysdm/sysdm.rc` repeats the holder and is changed by hand with it. A ReactOS file we change carries a dated notice and a row in `CHANGES-AFTERGLOW.md` (REL-24).

### Decision ids

Decisions in `docs/decisions.md` are numbered by area prefix (`ART`, `BOOT`, `SETUP`, `IMG`, `CI`, `SHELL`, `REL`), with sub-decisions under a dot. The flat `AF-` series is closed: `AF-1` to `AF-10` are grandfathered and a new `AF-` id fails the check. The folder `docs/ids` records each reserved block and its owner, one file per block, so a new reservation never conflicts with another. `scripts/next-id.sh PREFIX COUNT OWNER` reserves the next free block, also counting the blocks on every other local and remote-tracking branch, and `scripts/check-ids.py` fails on an overlap, a duplicate, an id outside every block or a new `AF-` id; `scripts/check-ids.py --print` lists every block (CI-18, CI-20).

## Interfaces

- **Artefacts:** `bootcd.iso.xz` (the disc, xz-compressed, not zipped) and `afterglow-bootcd-info-<commit>`, containing `SHA256SUMS` and `BUILD-INFO.txt`.
- **Checks:** `Markdown lint`, `Licence headers`, `Hero banner`, `Decision ids`, `Art` (unit tests, the art re-render and the boot screen layout), `Savers` (the committed built programs against `savers.toml`), `Shell scripts`, `Workflows`, `Changes`, `CI scripts`, `Build i386 (gcc, Release)`, `Boot frames` (the built disc booted headless under KVM and checked against `assets/afterglow/boot-frames.toml`) and `CI result`, the one check a ruleset requires.

## Settings and defaults

| Setting | Default | Meaning |
|---|---|---|
| Upstream line | `0.4.16-release` | The ReactOS release the series sits on. |
| Compiler and architecture | gcc, i386 | Matches the 0.4.16 release's primary build. |
| DLL export version | `0x502` | Windows Server 2003 exports, as the release uses. |
| Build type | Release | |
| Balloon tips | On | Tray balloons show unless `EnableBalloonTips` is 0 under `HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced` or the policy `TaskbarNoNotification` is set; a missing value is on (SHELL-71). |
| Info tips | On | Hovering a file or folder in a folder view shows its type, date modified and size; hovering a virtual folder's item shows its registered description. Off when Folder Options' `ShowInfoTip` is 0, which shows no tip (SHELL-73). |
| Pointers | Afterglow's, in every slot | The 14 standard pointers (SHELL-38) and 21 more files for the slots ReactOS draws from its own resources: Handwriting, icon, move, drag and drop, column dividers, the rich edit margin arrow, Paint's six tools, WordPad's zoom and the image viewer's pan (ART-25). |
| Pointer schemes | Afterglow Outline, Afterglow Large | Added beside "Afterglow Default", the default, which is empty and means the built-in Afterglow pointers (SHELL-74). Outline is white with a black edge; Large is 1.5 times the size (48 x 48). Applying one in Mouse Properties switches the pointers at once, the busy and working pointers animate (SHELL-69, SHELL-70, ART-26). |
| Optional files | Wine Gecko 2.40, WineVDM, Droid Sans Fallback | Fetched in the build job by `scripts/fetch-optional.py` from `assets/afterglow/optional.toml` (size and SHA-256 checked) and put on the disc, so Setup's second stage installs Gecko and WineVDM and the live disc has the font (REL-31, CI-21). They are not Liminal HQ's and keep their licences (`docs/licences/README.md`). |
| rosapps | On | `-DENABLE_ROSAPPS=1` in `scripts/ci-build.sh` (REL-26), as on the official disc, without its eight screen savers (REL-27). `ENABLE_ROSTESTS` and `ENABLE_ROSAPPS_TEMPLATES` stay off. |
| Language and keyboard | English (Canada), US | Setup and the live session start there (SETUP-27, SETUP-29); the user interface stays English. 24-hour time and `yyyy-MM-dd` dates follow English (Canada) (SETUP-28). |
| Display mode | 1024 x 768 | 32 bits on the Bochs adapter, `-vga std` in QEMU; the generic VBE adapter takes 1024 x 768 too (SHELL-65). |
| Boot menu timeout | 10 s | The installed menu: `TimeOut` in the `freeldr.ini` Setup writes (BOOT-11). |
| Afterglow commit | `09de123aefacfbc386892c415df2dec4f56a5929` | The afterglow-themes commit the art is rendered from, set in `assets/afterglow/art.toml`. |
| Afterglow savers commit | `e4cb617b3eb8868b25a90938cc92c5f7cdbab648` | The afterglow-savers commit the six `AG*.SCR` savers are built from, set in `assets/afterglow/savers.toml` (SHELL-21). It is the saver repository's `main` (SHELL-124). |
| Welcome tour | `AFTERGLOW_PORCHLIGHT=autostart` | Build switch: `autostart`, `menu` or `off` (SHELL-122). Pinned Porchlight commit `0ab6da2301d840755be7ce60d70b943fd74de6b1` in `assets/afterglow/apps.toml` (SHELL-118). |
| Afterfetch | `AFTERGLOW_AFTERFETCH=on` | Build switch: `on` or `off` (SHELL-129). `afterfetch.exe` and the `neofetch`, `fastfetch`, `screenfetch` and `winfetch` shims in `system32`; pinned Afterfetch commit `5cca3570b46f7c91340bed282f72652df7b17cf2` in `assets/afterglow/apps.toml` (SHELL-126 to SHELL-128). |
| Welcome tour at logon | On for each user, until they untick the box | The `Run` value `AfterglowPorchlight` in the default user's hive (SHELL-121). `HKLM\Software\Liminal HQ\Afterglow Porchlight` `Autostart` = `0` stops it for the machine. |
| Optional components offer | Unset (Setup asks to download a missing add-on) | `HKLM\SOFTWARE\Liminal HQ\Afterglow Setup` `OfferAddons` = `0` makes the second stage of Setup skip a missing Wine Gecko or WineVDM installer without asking; an installer on the disc is installed as usual (SETUP-57). Written by a remix, not by this disc; the kit feature is `addons-switch`. |
| Logon screen saver | `AGLOGON.SCR`, after 600 s idle | Set in `.DEFAULT` by `LogonScreenSaver` in `syssetup.inf` when Setup installs the system (SHELL-25). A user's own profile, new or the first Administrator logon, is cleared of it when the profile is created (SHELL-130); the live disc has none. |
| Screen saver, password on resume | Off | `ScreenSaverIsSecure` is `0` in `hivedef.inf` (SHELL-62). |
| Desktop version text | Off | `DisplayVersion` is `0` in `hivesft.inf` (SHELL-10). Safe mode still shows it. |
| Product name | `ReactOS (Afterglow)` | `ProductName` in `hivesft.inf` (SHELL-11); `winver` and `ver` read it. |
| 3D Text saver text | `Afterglow` | `Text3D` `DisplayString` in `hivedef.inf` (SHELL-12). |
| ISO volume ID and set ID | `Afterglow` | The disc's label, set in `boot/boot_images.cmake` (REL-1). |
| ISO publisher and preparer | `Liminal HQ Labs (unofficial ReactOS remaster)` | Says who built the disc and that it is not ReactOS's own (REL-2). |
| Text-mode palette | Afterglow | The 16 colours in `DefaultPalette[]` of `drivers/setup/blue/blue.c`. |
| Setup art | Afterglow (Dusk) | The Setup and live first-page bitmaps are Afterglow's renders, not ReactOS's. |
| Desktop and console colours | Dusk | Background `9 14 42`, selection `66 57 108`, and the console colour table, written to `HKCU` by `hivedef.inf` (SHELL-28). win32k reads `Control Panel\Colors` whenever it loads the per-user settings (SHELL-97), so the first desktop paint and the "Please wait" box wear them, with no stock blue before the shell. |
| Computer name | `AFTERGLOW-` + 5 characters | The name Setup suggests, from `GenerateComputerName` in `syssetup/wizard.c` (SHELL-29). |
| Bug report link | `https://github.com/liminal-hq-labs/afterglow-for-reactos/issues` | System Properties > Advanced; `BugLink` in `sysdm/advanced.c` (SHELL-30). |
| Pointer shadow | On | `UserPreferencesMask` is `10,20,00,80` in `hivedef.inf` (`UPM_CURSORSHADOW`, `0x2000`); offset 3 px, blur 2, opacity 45% are constants at the top of `mouse.c` (SHELL-50, SHELL-51). |
| UI font | Afterglow UI, -11 (letters like 9 pt, dialog unit 6 x 13 like Tahoma 8 pt) | `WindowMetrics` fonts in `hivedef.inf`, `MS Shell Dlg` in `muifonts.h`, `font.inf` and `livecd.inf` (SHELL-80); the condensing is `condense_numerator` and `condense_denominator` in `assets/afterglow/fonts.toml` (SHELL-89). |
| Font hinting | Light, stem darkening on | `AfterglowFontHinting` and `AfterglowStemDarkening` in `HKCU\Control Panel\Desktop`, absent from the hive so the defaults of `sysparams.c` apply (SHELL-75, SHELL-77). Read at logon. |
| Font smoothing | On, Standard (greyscale) | `FontSmoothing` is `"2"`, `FontSmoothingType` is `1`, `FontSmoothingOrientation` is `1` (RGB) and `FontSmoothingGamma` is `1400` in `hivedef.inf` (SHELL-53, SHELL-109). Type `2` is ClearType (SHELL-106). |
| Installed Read Me | `README-AFTERGLOW.txt` | The desktop shortcut on an installed system, "Afterglow Read Me", in `media/inf/shortcuts.inf` (SHELL-31). |

## Security and privacy

- The toolchain is a prebuilt image pulled by digest, and every source it was built from is checked by hash (IMG-1). This closes the unchecked-download gap AF-10 recorded. The build job has `packages: read` and nothing else added.
- Artefacts contain ReactOS binaries and are kept for seven days, not published.
- Workflows run with a read-only token. Secret scanning and push protection are on.

## Limits

- A cold-ccache build compiles all of ReactOS and is slow; a warm one is much shorter. The toolchain is pulled, not compiled. Changing `docker/rosbe/IMAGE` makes the ccache start cold.
- GitHub keeps 10 GB of caches per repository; the toolchain and ccache stay well inside it.
- Other ReactOS identity stays in wave 1: the same stock bitmaps copied into `appwiz` (`watermark.bmp`), `sysdm` (`rosbitmap.bmp`, `rosbitmap_mask.bmp`), `msgina` and `shell32` (`reactos.bmp`, `line.bmp`), the Setup window icons, `welcome.exe` and the "ReactOS Setup" page strings (SETUP-12).
- The live disc's shell is started by Setup as SYSTEM (`InstallLiveCD` runs `userinit.exe`), so `.DEFAULT` is also its profile, and a saver set there would start on the hidden Winlogon desktop and take the live window's focus. The live disc therefore never selects the saver (SHELL-25). The installed system's logon screen is the one place it runs, and a boot of an installed system has not been run.
