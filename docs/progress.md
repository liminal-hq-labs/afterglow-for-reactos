# Progress

A phase log, newest first. Each entry says what is done and what is next, so a fresh agent can resume from this file.

## 2026-12-08 — merge batch: the second polish batch

### Done

Merged on `afterglow/0.4.16` since the polish pass (pull request numbers):

- **Boot and Setup art:** the text-mode header and footer of the server editions (`hserver`, `fserver`) draw Afterglow's art, which the Live and Setup entries use (#116; ART-58, ART-59; themes #89). The flat boot progress bar is back, because the owner prefers it to the rounded caps of the pill frame (#117; ART-60).
- **Afterfetch on the disc:** `afterfetch.exe` and the `neofetch`, `fastfetch`, `screenfetch` and `winfetch` shims are in `system32` on an installed system and on the live disc, pinned like the tour (#119; SHELL-126 to SHELL-129; afterfetch #3 added a picture of its real output to that repository's README).
- **Screen savers:** a new user profile starts with no screen saver, because every profile had inherited the logon saver from `.DEFAULT` (#120; SHELL-130, SHELL-131), and the fork pins the faster logon saver, which copies only the pixels that changed (#121; SHELL-132; savers #12). Its guest CPU at 1024 × 768 falls from 8.9 to 1.8 per cent (sun mark) and from 63.8 to 6.4 per cent (halo ripples). Savers #10 added screenshots of the four savers and of Display Properties.
- **Desktop and Setup switches:** the desktop hides its icons when `HideIcons` or the `NoDesktop` policy is set (#125; SHELL-135, SHELL-136), and Setup skips a missing add-on quietly when `OfferAddons` is 0, which a remix writes (#126; SETUP-57, SETUP-58).
- **Drawing bugs the owner found in VirtualBox:** caption buttons redraw at the window's new size, so a maximized themed window no longer shows two sets and a double-click restore no longer shows none (#127; SHELL-137, SHELL-138). A restored window repaints the whole frame, so the white strip on its right and bottom sides is gone (#128; SHELL-139, SHELL-140). A window's frame is clipped to the windows in front of it across processes, so the tour's dark caption no longer draws over System Properties (#129; SHELL-141, SHELL-142).
- **Documents:** the README screenshots retaken on the current disc (#118), the regional flag icons recorded as unused (#123; ART-61; themes #90), the deferred and parked work in one list, `docs/deferred.md` (#124), and the design-language page in the themes repository (themes #91).

### Seen on screen (QEMU frames in the diary, folders 47 to 60)

The server header in text mode (47), the logon saver v2 in a guest at two styles (48), the merged disc with the flat bar, the six-saver list, Quick Launch and the Appearance gallery (49), Afterfetch and its shims on a fresh install and on the live disc (50), the logon saver's guest cost before and after (50), a second user with no saver while the logon screen still runs one (51), the fast pin on the merged disc (52), the icon and language samples (53, 54), the desktop with icons hidden by each setting, live and after a restart (55), the add-ons prompt spike and the `OfferAddons` cases (56, 57), the caption buttons before and after (58), the restored frame before and after, pixel-checked (59), and the tour's frame over System Properties, before and after, on a test-only build that widens the race (60). Folders 61 and 62 do not exist.

### Not verified

- VirtualBox with any of the fixes (QEMU reproduced the caption and restore bugs, so no scratch VirtualBox machine was made), real hardware and SMP.
- The cross-process frame clip (#129) has limited evidence: the race was reproduced only with a test-only build that holds the tour's frame paint for 3 s. The stock disc did not show it under QEMU in three runs, and no other window pair was run.
- `OfferAddons`: what Yes does, a remix built by the Remix Builder engine itself (the discs were patched by hand with the same files), and a failed installer with the value 0.
- `HideIcons` and `NoDesktop` across a log-off, and the Windows "Show Desktop Icons" menu item, which is not added.
- The faster saver on other adapters, Intel hosts and real hardware; the server header's Setup (Screen Debug) page.

### Owner decisions made

- The regional flag icons stay unused: Regional Options keeps the globe (ART-31, ART-61).
- The screen saver is off by default for new profiles; the logon screen still runs the logon saver (SHELL-130).
- The flat boot progress bar replaces the pill frame (ART-60).
- `OfferAddons` is a switch, yes (2026-12-07; SETUP-57).
- No decision about Quill is recorded for this batch; the Quill saver stays out (5 December).

### Open and next

- **#122, frame-buffer write-combining, on hold.** The owner tried it in VirtualBox and saw no visible difference in a side-by-side. The gain under QEMU/KVM (69 ms to 0.4 ms for a 1024 × 768 copy) is unconfirmed outside the builder's setup. Next step: a Proxmox or QEMU/KVM test.
- **#130, the warning icon's room beside its text:** open; its builder is running.
- **Porchlight:** a builder is fixing the theme-swatch click; it is running.
- **Remix Builder** is its own repository, `liminal-hq-labs/remix-builder`, with its own session; this fork only supplies the switches it writes (`HideIcons`, `OfferAddons`, `AFTERGLOW_*`).
- **Upstreaming:** the `HideIcons` and `NoDesktop` fix, the caption button repaint, the restore-frame copy region and the cross-process visible region update are upstream ReactOS bugs. The owner decides; no pull request against `reactos/reactos` is opened from here.
- **Next:** the Proxmox test for #122, a look at the "never seen in a frame" list in `docs/deferred.md`, and the owner's next pass in VirtualBox on the newest disc.

## 2026-12-05 — merge batch: the polish pass

### Done

Merged on `afterglow/0.4.16` since the first batch (pull request numbers):

- **Type and dialog units:** Afterglow UI, a renamed and scaled Selawik, is the dialog and window font (#86), light hinting is applied at every glyph load path and read at logon (#83), and it measures like Tahoma 8 pt so the dialog unit is 6 × 13 and banners fill their dialogs again (#91). Real subpixel text is selectable and off by default: `FontSmoothingType` 2 draws FreeType's Harmony LCD glyphs and blends them per channel, with an RGB or BGR order and a gamma (#100; #47 made the smoothing setting count at all). List boxes no longer clip the last glyph of an item (#101), and the Applications Manager's download text is readable again (#99).
- **Cold-boot colours:** the system colours load in win32k so the first paint is Dusk rather than stock blue (#96), and the stock-blue rule starts at the LiveCD page (#84).
- **Shell and pointers:** animated `.ani` pointers animate (#64), Apply in Mouse Properties switches the pointers live (#49), the Outline and Large schemes (#71), info tips in the folder view (#79), a bordered popup draws all four sides of its frame (#85), 30 px title bars (#53), and Quick Launch is on the taskbar by default with its box in Taskbar Properties working (#90).
- **Icons:** the generated icon rows and the coverage gate (#92), 368 icon files landed (#93), the Console applet and Explorer icons the generated rows had skipped (#106), the four rosapps program icons (#105), and the remaining 324 icons with the approved sheets, 696 rows in all (#109). Icon bytes fall about 5 per cent.
- **Bitmaps and animations:** the bitmap row generator and its coverage gate (#104), 55 dialog, wizard and toolbar bitmaps including the nine `BI_BITFIELDS` strips (#107), and the remaining bitmaps and AVIs: Explorer, Paint, WordPad, Media Player and Sound Recorder toolbars, card backs, the Minesweeper board, the Remote Desktop header, the boot and text-mode bitmaps and the copy and delete animations (#113). The sweep is closed: `check-bitmaps.py --strict` passes, and four owner-kept files stay stock.
- **Appearance page:** the Afterglow palettes with a Dark or Light choice (#75), the previews drawn with cream window bodies (#98, #103) and then at the gallery's two sizes (#108), and the page itself as a large picture beside a 3 × 2 grid of thumbnails with arrow-key and mouse selection (#111).
- **Welcome tour:** Porchlight is installed under `\Program Files\Afterglow\Porchlight`, has a Start menu entry, and opens at each new user's first logon through a `Run` value in the default user's hive; it stays closed on the live disc and in safe mode (#112).
- **Screen savers:** the six Afterglow savers (Collection, Cracktro, Ink, Logon, Maze, Twilight) are on the disc and ReactOS's `3dtext` and `logon` are off it; the Quill saver is left out by the owner's decision (#97). The saver preview scales to the monitor as drawn (#102).
- **Boot screen:** the sun wears a Santa hat from 20 to 31 December by the machine's clock, every year, and is plain otherwise (#110).
- **Disc and tooling:** the QEMU tool allows two runs at once (#95), takes `--rtc` and an install helper (#67), the CI boots the built disc and checks its frames (#76), Wine Gecko, WineVDM and the Droid font ship on the disc (#63), rosapps is on with its screensavers out (#56), the disc document (#58), the disc icon for autorun and Welcome (#60), the cards (#55), the browser icon (#51), the debug boot entries (#44), the Appearance scroll fix (#45) and the decision-id blocks, one file each (#61).
- **Evidence:** QEMU frames of the desktop, Setup, Start menu and pointers (#94).

### Seen on screen (QEMU frames in the diary, folders 31 to 46)

Subpixel text in the guest, the cold-boot sequence from logo to desktop, the icon sweep in the desktop, Control Panel, Start menu and Details view, dialog units before and after, the owner's VirtualBox run, cream-body previews, all six savers in Display Properties, text clipping before and after, the logon saver v2 at two resolutions, the bitmap sweep's toolbars and wizards, the gallery by keyboard and mouse, Porchlight over four logons and from the Start menu, the Christmas logo at both edges of the window, and the remaining toolbars, card backs, board and animations.

### Not verified

VirtualBox and real hardware beyond the owner's single run, sound, the Display Properties monitor (held back and since replaced, not yet seen on the newest disc), the saver at a logon screen on the installed system with the v2 logon saver, subpixel text on a physical panel, Spider, the Media Player pause button and the pressed and enabled faces of the Sound Recorder buttons.

### Open and next

- **Savers repository:** `main` is `e71ce48` (the logon saver v2 is merged); the fork's pin is still at the older commit and a pull request to move it, with a guest-proof build, is in progress.
- **Themes repository:** `main` is `b69e6c8`, all art approved and merged.
- **Server header:** a text-mode header for the server editions (`hserver`, `fserver`) is being drawn and its builder is running.
- **Screenshots to take again:** the README's screenshots, and the `afterfetch` screenshot with a neutral hostname.
- **Porchlight in CI:** the Wine job for Porchlight may become gating later.
- **Owner questions:** the community files for the organisation, and whether the welcome tour is named `AFTERGLOW_WELCOME` or `AFTERGLOW_PORCHLIGHT`.

## 2026-12-04 — merge batch: from the foundation to a default Afterglow look

### Done

Merged on `afterglow/0.4.16` (pull request numbers):

- **Build and process:** the CI builds in the pinned RosBE image (#19; a cold-cache build about 21 minutes, a warm one a few minutes; the disc uploads as one `bootcd.iso.xz`), the `m4` fix (#20), the tiers and the `CI result` gate (#6, #7, #18), the apt retry (#39), the checkout-only job guard (#25), the QEMU capture tool (#17), the decision-id registry (#2, #29), the art sync with new-file rows and subfolder outputs (#3, #27, #32) and the evidence doc fix (#33).
- **Boot:** the Afterglow boot logo (#9) and Afterglow's copyright line beside ReactOS's on the boot screen (#40), the disc menu and Setup's installed menu (#11, #10).
- **Setup and disc:** Setup and live first-page art, the ISO label and the text-mode palette (#21 to #23), the Appearance page with Afterglow as the fifth, pre-selected entry (#38), the licence texts and Afterglow readme on the disc (#16).
- **Desktop:** the version text off and the product name (#15), Volume Control's master line (#13), console and desktop colours, the computer name, the Read Me and bug link (#30), the logon, About, Shut Down and System Properties art (#31), the Start orb, previews, pointers and message-box icons (#37), the Afterglow style as the default (#41), the Dusk wallpaper and the sound scheme (#42).
- **Copyright:** Afterglow's line beside ReactOS's in the `cmd` banner, `ver`, the About box and System Properties (#26).
- **Logon saver:** winlogon can run a saver on the logon desktop (#28), `AGLOGON.SCR` is on the disc as a pinned prebuilt file (#34), and installed systems select it for the logon screen only (#35), after a live-disc test showed the first version made the live window lose focus.

### Seen on screen (QEMU frames in the diary)

The boot splash with both copyright lines, the Afterglow disc menu, the LiveCD page with the Afterglow banner and the Afterglow style, and the live disc keeping focus past the saver timeout.

### Not verified

The installed system (its boot menu, Setup's graphical pages, the first logon), the saver at a logon screen, the Appearance page, the About box's copyright line, the wallpaper and the sounds.

### Next

An install run in QEMU to see the installed system, the remaining art that needs a design (title-bar icon, welcome banner, Logon saver bitmap), the icon families, cards and remaining logos, moving the pin when the saver repository's pull requests merge, and the owner's decisions listed in `Documents/Liminal HQ/Decisions for the owner.md`.

## 2026-12-04 — Text-mode Setup palette

### Done

- `drivers/setup/blue/blue.c`: `DefaultPalette[]` is Afterglow's 16 colours and the 16 attribute registers are `0x00` to `0x0F`. Only the two tables changed. Decisions SETUP-13 to SETUP-15.
- `scripts/tests/test_textmode_palette.py` reads both tables and checks the registers, the entry count and the contrast of the seven pairs Setup draws. It fails on the stock file (registers not the identity, reboot bar 1.8:1, red on cream 3.6:1) and passes now.

### Not verified

- The driver was not built or run. The palette on screen, and QEMU's six-bit expansion, are unproven until a boot of the CI artefact.

### Next

- With the ISO: boot "Setup (Text Mode)" and compare the background with index 1, the text with index 7 and a file-copy frame with index 14, within 3 per channel.

## 2026-12-04 — ISO label and publisher

### Done

- `boot/boot_images.cmake`: the volume ID and set ID are `Afterglow`, and the publisher and preparer are `Liminal HQ Labs (unofficial ReactOS remaster)`, for `bootcd`, `bootcdregtest` and `livecd`. Decisions REL-1 and REL-2.

### Not verified

- No ISO was built. The strings reach `mkisofs` through a `VERBATIM` command and the stock publisher already had a space, but the parentheses are unproven until CI builds.

### Next

- With the ISO: `isoinfo -d -i bootcd.iso` for the four fields, a live boot and a text-mode Setup start.

## 2026-12-04 — Setup and live first-page art

### Done

- Eight `[[file]]` rows in `assets/afterglow/art.toml` and the renders committed over the Setup, `syssetup` and `userinit` bitmaps, each equal to Afterglow's `SHA256SUMS`; `art-provenance.json` regenerated. No resource script, header or C file changed. Decisions SETUP-10 to SETUP-12.
- Sizes as planned: watermarks 196,854 bytes (164 x 400, 24-bit), headers 7,306, status banner 89,334, rule 6,254, live logo 152,694 and mask 51,958.

### Not verified

- Nothing was built or booted. The resources in `reactos.exe`, `syssetup.dll` and `userinit.exe` are unchecked until CI builds the branch, and the second-stage pages need an install to be seen.

### Next

- With the ISO: read RT_BITMAP 100, 101, 106 and 107 of `syssetup.dll`, 100 and 101 of `reactos.exe` and `userinit.exe`'s two, and boot the live disc to see the language and start pages.

## 2026-12-04 — art tool places new files

### Done

- `scripts/sync-art.py` takes a `new = true` row that creates a file the tree does not have, with refusals for a missing target without `new`, an existing target with it, a target outside the ReactOS module folders and a git-ignored target. `--pin COMMIT` prints the tar SHA-256 for a commit. Decisions ART-10 to ART-12. Unit tests cover each case with a fake tarball.
- The afterglow-themes pin moved to `d2ad3503ab61` (PR #66). The logo render is byte-identical, and the provenance changed only in its `source` block.

### Not verified

- No `new = true` row is in the manifest yet, so the path is tested only against the fake tree.

### Next

- The rows that add the Start `.bmp` files and the style module use `new = true`.

## 2026-12-04 — the build runs in the RosBE image

### Done

- `docker/rosbe/IMAGE` pins the republished image (m4 added, host-tools check passed; tags `sha-8f3e903` and `latest`): `ghcr.io/liminal-hq-labs/afterglow-for-reactos/rosbe@sha256:fd8aa3a2e9b8abf3b3d802bd02ac36c5ee8884d96957cc1211c81d22dc88148d`.
- The first build in the image (run 47279035927) failed because `m4` was missing, which bison and flex need. The pin moved to the republished image, which adds `m4` and a host-tools check (IMG-10, IMG-11).
- `scripts/ci-build.sh` runs pull, configure, build, bootcd, ccache statistics and tool versions in the image with `docker run`. `ci.yml`'s build job no longer builds RosBE: the restore, build and save steps and the CPU-family key are gone, the ccache key holds the digest, and `scripts/ci-rosbe.sh` is deleted (AF-10 superseded). The job has `packages: read`.
- The disc is uploaded as `bootcd.iso.xz` alone (`archive: false`), the sums and build info as a second artefact (CI-14 to CI-16). `ci-changes.py` treats `docker/rosbe/IMAGE` as a build input, with tests.

### Not verified

- The job has not run in the image yet. Unproven until CI runs: that the runner's uid can write the mounted workspace, that RosBE.sh needs nothing in `HOME`, that ccache finds its directory and hits across runs, that `RosBE.sh` takes the piped command as before, and the pull time.
- The login to ghcr.io stays warning-only: the package is public, so the pull works without it.

### Next

- Read the first run: pull time, build time, ccache statistics, the `.xz` size and `BUILD-INFO.txt`. Run it twice for a warm figure.

## 2026-12-04 — CI empty-job guard

### Done

- `scripts/tests/test_ci_gate.py` fails when a job in `ci.yml` has no step beyond `actions/checkout` (CI-8). `AFTERGLOW_CI_WORKFLOW` runs the tests against another copy of the workflow. It fails on the default branch's `art` job and passes with the restored steps.

## 2026-12-04 — licences and readme on the disc

### Done

- `boot/bootdata/CMakeLists.txt` puts the licence and credit texts in `LICENSES\` at the boot CD root and in the Windows folder, with `docs/disc/README-AFTERGLOW.txt` beside ReactOS's `readme.txt`. The live disc's desktop shortcut is now "Afterglow Read Me". Decisions REL-10 to REL-13.
- Checked: the `add_cd_file` calls expand to the expected disc and cab lists in a scripted CMake run.

### Not verified

- A full build. The ISO has not been inspected for `LICENSES\`, the installed files or the shortcut, and Setup has not been run from it.
- The written offer's wording is the owner's to confirm.

### Next

- Inspect the CI ISO with `isoinfo` or `7z`. Then the autorun icon and welcome banner, which need art.

## 2026-12-04 — Afterglow boot logo

### Done

- The logo entry in `assets/afterglow/art.toml`, and `ntoskrnl/inbv/resources/logo.bmp` rendered over the stock bitmap (11,302 bytes, SHA-256 `1180132b…`, equal to Afterglow's `SHA256SUMS`), with `art-provenance.json` regenerated.
- The three shutdown-screen constants in `ntoskrnl/inbv/logo.h`: logo at 113, 23, message at 213, 405. No other ReactOS source changed.
- `scripts/check-boot-screen.py` and its unit tests: the layout from the source tree, and with `--kernel` the RT_BITMAP 5 and 13 resources of a built kernel. The `Art` job runs the layout check, and the build job runs the kernel check after `Build` (BOOT-2).
- The `Art` job had only a checkout step in the merged art-sync change; its install, unit test and `--check` steps are now in it.
- `CHANGES-AFTERGLOW.md` starts the GPL 2(a) notice with the two changed files (BOOT-3). Decisions BOOT-1 to BOOT-3.
- Model screenshots from `--shots` match the planner's `model-shutdown-proposed.png` exactly and `model-boot.png` apart from the progress bar fill.

### Not verified

- No kernel was built or booted here (no toolchain). The resource ids, the RLE path and the shutdown screen at run time are unproven until CI builds the branch and the ISO is booted.
- The `Art` job and the kernel step have not run on GitHub.

### Next

- When the pull request has an ISO: run `check-boot-screen.py --kernel` on its `ntoskrnl.exe` and boot it in QEMU; try the shutdown screen with `acpi=off`.
- The other boot-screen bitmaps (copyright, shutdown message, `/SOS` header) stay stock until Afterglow draws them; each is one `[[file]]` row.
- A stock-logo kernel as a second target needs the stock bitmap kept somewhere.

## 2026-12-04 — image gets m4, and a host-tools check

### Done

- `docker/rosbe/Dockerfile`: `m4` added to the runtime stage (IMG-10). The first CI build in the image (PR #19, run 47279035927) failed because bison and flex could not run it.
- `docker/rosbe/smoke-check.sh`: `m4 --version`, and bison and flex each generate code from a tiny grammar that is compiled with `$CC` and run (IMG-11). The test text was run in a plain `ubuntu:24.04` container with bison, flex, m4 and gcc: both pass, and flex fails with "exec of /usr/bin/m4 failed" when `m4` is removed.
- `.github/workflows/rosbe-image.yml`: a step before the push configures the checkout for i386 Release in the new image and builds `host-tools` only, printing the first failing command.

### Not verified

- The image has not been rebuilt, and the new workflow step has never run. Whether `host-tools` builds in the time expected, and whether a read-write mount of the checkout is all it needs, shows on the first run.
- `m4` is in the pinned snapshot (candidate 1.4.19-4build1); the image itself was not built with it.

### Next

- Merge, let the workflow publish a new image, put its digest in `docker/rosbe/IMAGE` on PR #19 and rerun its CI.

## 2026-12-04 — installed boot menu

### Done

- `base/setup/lib/bootsup.c` and `base/setup/lib/utils/bldrsup.c`: Setup renames the default `ReactOS` entry to `ReactOS (Afterglow)` (same key and slot), with a 10 s countdown and the brown selection bar (BOOT-10 to BOOT-12). Reserved `BOOT-10` to `BOOT-18`; `BOOT-15` to `BOOT-18` are spare.
- `boot/bootdata/bootcd.ini`: the same colours and countdown on the boot CD, and the three main entries named `ReactOS (Afterglow)` (BOOT-13).

### Not verified

- The change has not been compiled or booted; CI builds it. The `freeldr.ini` Setup writes, the countdown text and the colours are unchecked until an install is run.

### Next

- A check of the menus in the built ISO.

## 2026-12-04 — desktop defaults, config only

### Done

- `boot/bootdata/hivesft.inf`: `DisplayVersion` 1 to 0 (SHELL-10) and `ProductName` "ReactOS (Afterglow)" (SHELL-11). `boot/bootdata/hivedef.inf`: `Text3D` `DisplayString` "Afterglow" (SHELL-12). Ids SHELL-10 to SHELL-18 are reserved; SHELL-13 to SHELL-18 are free.
- Checked against the tree: `ntuser.c` reads `DisplayVersion`; no code parses `ProductName`.

### Not verified

- Nothing was built or booted: that the desktop corner is clear, that `winver` and `ver` read "ReactOS (Afterglow)" and that the INFs still compile into the hives are for the CI build and a boot to show.

### Not done

- Wallpaper, sound scheme, desktop and console colours and scheme names need art or the style stack. They stay with the stack E plan (E2, E4 to E6).

### Next

- Boot the CI ISO and look at the first desktop, `winver` and `ver`.

## 2026-12-04 — Volume Control shows the master line

### Done

- `base/applications/sndvol32/dialog.c` and `sndvol32.c`: with no saved line choice, the destination (master) line is shown in the window and ticked in Properties (SHELL-1, CORE-18285). The `else` of `ReadLineConfig` now decides by `Line->dwLineID == LineID`; a saved choice is untouched.

### Not verified

- Not compiled or run here. Whether the live environment loads the AC'97 driver is unknown.
- `CHANGES-AFTERGLOW.md` does not exist on this branch (PR #9 creates it), so no row was added.

### Next

- Add the two `CHANGES-AFTERGLOW.md` rows (`dialog.c`, `sndvol32.c`) once PR #9 has merged.
- QEMU with `-device AC97`: Start, Run, `sndvol32`, expect one "Master Volume" line.

## 2026-12-04 — frame capture tool

### Done

- `scripts/qemu-shots.py` and its tests in `scripts/tests/test_qemu_shots.py` (a fake QEMU stands in for the real one). How to use it is in [evidence.md](evidence.md). Decisions CI-10 to CI-12.
- Run against the stock fork ISO (`a66bbc8`) for 90 seconds with KVM: it caught the boot menu, the splash fade-in, the mode switch, the "Please wait" dialog and the LiveCD welcome page. The frames and a README are in the Evidence folder, outside git.

### Not verified

- Keys (`--keys`) were exercised only against the fake QEMU, not a real guest. Runs without KVM (TCG) and the `--vmem-mb` cap with other settings were not tried.
- Setup and the LiveCD desktop past the welcome page.

### Next

- Run it on the first ISO with Afterglow art and use `--compare` on the boot logo region against the render.
- Decide whether CI should run a short capture and attach the frames to the build artefact.

## 2026-12-04 — RosBE image written

### Done

- `docker/rosbe/`: Dockerfile (two stages), `sources.lock` with every input hashed, `build-toolchain.sh`, `smoke-check.sh`, README and source offer. Decisions IMG-1 to IMG-5.
- `.github/workflows/rosbe-image.yml`: lint, build, smoke check, then publish to `ghcr.io/liminal-hq-labs/afterglow-for-reactos/rosbe`. A `Dockerfile` job in CI runs hadolint, shellcheck covers `docker/rosbe/*.sh`, and actionlint is pinned.
- `scripts/check-headers.sh` checks `docker/`, Dockerfiles and `.hadolint.yaml`.
- Checked locally: hadolint, shellcheck, actionlint, `check-headers.sh`, and `build-toolchain.sh --fetch-only` (all nine tarballs and both Git pins match).

### Not verified

- The image has not been built. Timings, size, the library scan, the SEH assembly check and whether the toolchain builds on Ubuntu 22.04 with generic flags are all unproven until the first publish.
- Whether `RosBE.sh` runs with `/opt/rosbe` read-only, and whether ReactOS's host tools compile with the 24.04 host compiler (gcc 13).

### Next

- Merge, let the workflow publish, then set the package to public and record the publish time and image size here.
- Switch CI to the image by digest and retire `scripts/ci-rosbe.sh` (AF-6 and AF-10 are superseded then).

## 2026-12-04 — art sync tool

### Done

- `scripts/sync-art.py`, its manifest `assets/afterglow/art.toml` (the pin, no files yet) and the generated `assets/afterglow/art-provenance.json`. Unit tests in `scripts/tests/`, Pillow pinned by hash in `scripts/requirements-art.txt`, and a CI job, `Art`, that runs the tests and `--check` on `ubuntu-24.04` (ART-1, ART-2, ART-3).
- `AGENTS.md` and `CLAUDE.md` now say art is rendered and committed, not overlaid at build time.
- Measured: the logo renders to the same bytes as Afterglow's `SHA256SUMS` on Arch (rsvg-convert 2.63.4) and in `ubuntu:24.04` (rsvg-convert 2.58.0), with Pillow 13.0.0, under a different `TZ` and `LANG`.

### Not verified

- The `Art` job on GitHub's runner image: the same steps ran in an `ubuntu:24.04` container, not on the runner.

### Next

- Add the logo entry to the manifest with the kernel change that uses it, and the shutdown-screen constants in `ntoskrnl/inbv/logo.h`.
- A stock-logo kernel as a second target needs the stock bitmap kept somewhere once `logo.bmp` is replaced.

## 2026-12-04 — CI changes gate

### Done

- A `Changes` job classifies a pull request's files with `scripts/ci-changes.py` (a rules table, none, targets or full) and gates `Build i386 (gcc, Release)`; documentation, scripts, art sources, Docker files and workflows skip the build (CI-1, CI-3, CI-4).
- `CI scripts` runs the classifier's and the gate's unit tests. `CI result` (`scripts/ci-gate.py`) is the one check to require: it fails on any failed, cancelled or wrongly skipped job (CI-7).
- Classified the real diffs: the art-sync, id-ranges and image branches all come out as no build.

### Not verified

- The gate and the `Changes` job on GitHub: they have not run yet. Whether a `labeled` re-run reads the new label is untested.
- Targeted builds: every build that runs is still a full build.

### Next

- Create the `full-build` label and, once `CI result` has run green, a ruleset requiring it (the owner).
- Per-module builds, then a boot smoke.

## 2026-12-04 — CI triggers

### Done

- `ci.yml` also runs on every push to `afterglow/**`, so the default branch's cache scope is written and every pull request starts from it (CI-5). Pull requests keep the `afterglow/**` base filter, now with label and ready events (CI-2). Concurrency cancels a pull request's own stale run and queues pushes (CI-6). `docs/ci.md` started.

### Not verified

- That the push run writes caches the next pull request restores: it needs a merge to the default branch first.

### Next

- The `changes` job and the `CI result` gate, then per-module builds and a boot smoke.

## 2026-12-04 — decision-id ranges

### Done

- Ported Quill's decision-id range registry: `docs/id-ranges.toml`, the generated `docs/id-ranges.md`, `scripts/check-ids.py`, `scripts/next-id.sh` and unit tests. Prefixes `ART`, `BOOT`, `SETUP`, `IMG`, `CI`, `SHELL` and `REL`; `AF-1` to `AF-10` are grandfathered and the `AF-` series is closed. Blocks 1 to 9 are reserved for `ART`, `BOOT`, `SETUP`, `IMG` and `CI`.
- CI job `Decision ids` runs the tests and the check.

### Next

- Each plan reserves its block with `scripts/next-id.sh` before it is written.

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
