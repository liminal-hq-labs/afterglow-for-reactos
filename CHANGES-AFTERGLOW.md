# Changes to ReactOS files in Afterglow for ReactOS

This is the notice of modification that GPL version 2, section 2(a), asks for. Afterglow for ReactOS is an unofficial ReactOS fork, based on the `0.4.16-release` tag. This table lists every file that ReactOS ships and that this repository changes, with what changed and the date. Files that Liminal HQ adds are not listed; they are `Apache-2.0 OR MIT` (see [docs/licences/README.md](docs/licences/README.md)). Rendered art committed over a ReactOS file is also recorded in [assets/afterglow/art-provenance.json](assets/afterglow/art-provenance.json).

Add a row in the same commit as any change to a ReactOS file.

| Path | What changed | Date |
|---|---|---|
| `ntoskrnl/inbv/resources/logo.bmp` | Replaced with Afterglow's 414 x 366 boot logo, rendered from the pinned afterglow-themes commit (BOOT-1) | 2026-12-04 |
| `ntoskrnl/inbv/resources/afterglow_copyright.bmp` | New: Afterglow's 153 x 26 copyright bitmap for the bottom right of the boot screen, beside ReactOS's own `copyright.bmp`, which is not changed (BOOT-19, ART-17) | 2026-12-04 |
| `media/themes/Afterglow/afterglow.msstyles` | New: the Afterglow visual style, the built resource-only DLL rendered from the pinned afterglow-themes commit (ART-18, SHELL-41); it holds ten colour schemes and draws 30 px captions (SHELL-43) | 2026-12-04 |
| `media/themes/Afterglow/CMakeLists.txt` | New: installs the style into `reactos/Resources/Themes/Afterglow` (SHELL-41) | 2026-12-04 |
| `media/themes/CMakeLists.txt` | `add_subdirectory(Afterglow)` (SHELL-41) | 2026-12-04 |
| `sdk/cmake/CMakeMacros.cmake` | `dir_to_num` knows `reactos/Resources/Themes/Afterglow` as directory 82, so `add_cd_file` accepts the Afterglow style's destination (SHELL-41) | 2026-12-04 |
| `boot/bootdata/packages/reactos.dff.in` | `[Directories]` gets `82 = Resources\Themes\Afterglow`, the number `dir_to_num` gives it (SHELL-41) | 2026-12-04 |
| `boot/bootdata/bootcd/unattend.inf` | `CustomDefaultThemeFile` names the Afterglow style, not Lautus (SHELL-42) | 2026-12-04 |
| `boot/bootdata/livecd/unattend.inf` | `CustomDefaultThemeFile` names the Afterglow style, not Lautus (SHELL-42) | 2026-12-04 |
| `boot/bootdata/hivedef.inf` | The caption width and height are `-375` and the small caption's `-345` (negative twips: 25 and 23 px, a 30 px caption), and the six title colours of the Dusk scheme are set, for the Afterglow style (SHELL-43); the SHELL-28 comment names the new pin | 2026-12-04 |
| `media/wallpapers/Afterglow.bmp` | New: Afterglow's 1024 x 768 Dusk wallpaper, rendered from the pinned afterglow-themes commit (ART-20, SHELL-45) | 2026-12-04 |
| `media/sounds/Afterglow_*.wav` (16 files) | New: the Afterglow sound scheme, synthesized by afterglow-themes' `desktop/sounds/render.py` and rendered by the art sync (ART-21, SHELL-46) | 2026-12-04 |
| `media/sounds/CMakeLists.txt` | Installs the 16 Afterglow sound files into `reactos/media` (SHELL-46) | 2026-12-04 |
| `media/wallpapers/CMakeLists.txt` | New: installs the wallpaper into `reactos/Web/Wallpaper` (SHELL-45) | 2026-12-04 |
| `media/CMakeLists.txt` | `add_subdirectory(wallpapers)` (SHELL-45) | 2026-12-04 |
| `boot/bootdata/hivedef.inf` | The default `Wallpaper` is `Afterglow.bmp`, not the missing `Nebula.bmp` (SHELL-45) | 2026-12-04 |
| `boot/bootdata/hivedef.inf` | The Afterglow sound scheme: `AppEvents\Schemes` selects `Afterglow`, `Schemes\Names\Afterglow` is added, and each of 28 events gets an `Afterglow` value and its `.Current` value set (SHELL-47, SHELL-48) | 2026-12-04 |
| `ntoskrnl/inbv/bootanim.c` | `DisplayBootBitmap` draws the new copyright bitmap at the bottom right, right after ReactOS's own (BOOT-19) | 2026-12-04 |
| `ntoskrnl/inbv/bootanim.rc` | `IDB_AFTERGLOW_COPYRIGHT` names the new bitmap (BOOT-19) | 2026-12-04 |
| `ntoskrnl/include/resource.h` | `IDB_AFTERGLOW_COPYRIGHT` (23) is added and `IDB_MAX_RESOURCES` counts it (BOOT-19) | 2026-12-04 |
| `ntoskrnl/inbv/logo.h` | The shutdown-screen constants `VID_SHUTDOWN_LOGO_LEFT`, `VID_SHUTDOWN_LOGO_TOP` and `VID_SHUTDOWN_MSG_TOP` now place the new logo where the boot screen does, with the message below it (BOOT-1) | 2026-12-04 |
| `base/applications/sndvol32/dialog.c` | `EnumConnectionsCallback` shows only the destination (master) line in the window when no choice is saved, deciding by `Line->dwLineID == LineID` (SHELL-1, CORE-18285) | 2026-12-04 |
| `base/applications/sndvol32/sndvol32.c` | `PrefDlgAddConnection` ticks the same line in Properties when no choice is saved, so the window and Properties agree (SHELL-1) | 2026-12-04 |
| `boot/bootdata/hivesft.inf` | `DisplayVersion` is `0`, so the desktop paints no version text, and `ProductName` is "ReactOS (Afterglow)" (SHELL-10, SHELL-11) | 2026-12-04 |
| `boot/bootdata/hivedef.inf` | The 3D Text screen saver's `DisplayString` is "Afterglow" (SHELL-12); the desktop background, selection colours and the console's sixteen-colour table and default colours are Afterglow's Dusk values (SHELL-28) | 2026-12-04 |
| `base/setup/lib/bootsup.c` | The default boot entry's friendly name is `ReactOS (Afterglow)`, and the default entry and timeout rules are replaced: 10 s in a non-debug build, unattended or not (BOOT-10, BOOT-11); the debug entries are named `ReactOS (Afterglow) (…)` (BOOT-22) | 2026-12-04 |
| `base/setup/lib/utils/bldrsup.c` | The `[Display]` section Setup writes gets the `ReactOS (Afterglow)` `TitleText` and `TimeText` and the `SelectedColor` and `SelectedTextColor` keys (BOOT-12) | 2026-12-04 |
| `boot/bootdata/bootcd.ini` | The disc's boot menu gets the Afterglow colours, countdown and title, and the three main entries are named `ReactOS (Afterglow)`, and so are the debug entries (BOOT-13, BOOT-22) | 2026-12-04 |
| `base/applications/screensavers/CMakeLists.txt` | `add_subdirectory(aglogon)` adds the Afterglow logon screen saver, a prebuilt `AGLOGON.SCR` that is installed in `reactos/system32` (SHELL-21, SHELL-23). Five more Afterglow savers have a folder each, and `3dtext` and `logon` are no longer added, so ReactOS's own savers are not built or installed (SHELL-100, SHELL-101) | 2026-12-05 |
| `dll/win32/userenv/registry.c` | `CreateUserHive` clears `SCRNSAVE.EXE` and sets `ScreenSaveActive` to `0` in a new profile after copying `.DEFAULT`, so the logon saver is not inherited (SHELL-130) | 2026-12-05 |
| `media/inf/syssetup.inf` | A new `LogonScreenSaver` section, outside `RegistrationPhase2`, selects `AGLOGON.SCR` as the logon screen's saver in `.DEFAULT` (SHELL-25) | 2026-12-04 |
| `dll/win32/syssetup/wizard.c` | `RegisterDlls` installs the `LogonScreenSaver` section after `RegistrationPhase2`, so only the installed system's Setup selects the saver and the live disc does not (SHELL-25) | 2026-12-04 |
| `boot/bootdata/CMakeLists.txt` | The licence texts go on the disc in `LICENSES` and in the Windows folder, with `README-AFTERGLOW.txt`, and the live disc's desktop shortcut is "Afterglow Read Me" (REL-10, REL-11, REL-13) | 2026-12-04 |
| `base/setup/reactos/res/watermark.bmp` | Replaced with Afterglow's 164 x 400 24-bit Setup watermark (SETUP-10, SETUP-11) | 2026-12-04 |
| `base/setup/reactos/res/header.bmp` | Replaced with Afterglow's 49 x 49 Setup header mark (SETUP-10) | 2026-12-04 |
| `dll/win32/syssetup/resources/watermark.bmp` | Replaced with Afterglow's 164 x 400 24-bit Setup watermark (SETUP-10, SETUP-11) | 2026-12-04 |
| `dll/win32/syssetup/resources/header.bmp` | Replaced with Afterglow's 49 x 49 Setup header mark (SETUP-10) | 2026-12-04 |
| `dll/win32/syssetup/resources/reactos.bmp` | Replaced with Afterglow's 413 x 72 status banner, with Afterglow's copyright line beside ReactOS's at the right of the dark band (SETUP-10, ART-16) | 2026-12-04 |
| `dll/win32/syssetup/resources/line.bmp` | Replaced with Afterglow's 413 x 5 rule (SETUP-10) | 2026-12-04 |
| `base/system/userinit/res/rosbitmap.bmp` | Replaced with Afterglow's 320 x 159 live-disc logo (SETUP-10) | 2026-12-04 |
| `base/system/userinit/res/rosbitmap_mask.bmp` | Replaced with the matching 320 x 159 alpha mask (SETUP-10) | 2026-12-04 |
| `dll/win32/msgina/resources/reactos.bmp` | Replaced with Afterglow's 413 x 72 About banner, the logon and status box banner, with Afterglow's copyright line beside ReactOS's (SHELL-32, ART-16) | 2026-12-04 |
| `dll/win32/msgina/resources/line.bmp` | Replaced with Afterglow's 413 x 5 rule (SHELL-32) | 2026-12-04 |
| `dll/win32/shell32/res/bitmaps/reactos.bmp` | Replaced with Afterglow's 413 x 72 About banner, with Afterglow's copyright line beside ReactOS's (SHELL-33, ART-16) | 2026-12-04 |
| `dll/win32/shell32/res/bitmaps/line.bmp` | Replaced with Afterglow's 413 x 5 rule (SHELL-33) | 2026-12-04 |
| `dll/win32/msgina/resources/dlg_bg.bmp` | Replaced with Afterglow's 312 x 198 Shut Down background (SHELL-34) | 2026-12-04 |
| `dll/win32/msgina/resources/reactos_flag.bmp` | Replaced with Afterglow's 48 x 40 Shut Down mark (SHELL-34) | 2026-12-04 |
| `dll/win32/msgina/resources/image_strip.bmp` | Replaced with Afterglow's 33 x 330 Shut Down button strip (SHELL-34) | 2026-12-04 |
| `dll/win32/msgina/resources/README.txt` | One line says Afterglow replaces the bitmaps listed there (SHELL-34) | 2026-12-04 |
| `dll/win32/shell32/res/bitmaps/dlg_bg.bmp` | Replaced with Afterglow's 312 x 198 Shut Down background (SHELL-34) | 2026-12-04 |
| `dll/win32/shell32/res/bitmaps/reactos_flag.bmp` | Replaced with Afterglow's 48 x 40 Shut Down mark (SHELL-34) | 2026-12-04 |
| `dll/win32/shell32/res/bitmaps/image_strip.bmp` | Replaced with Afterglow's 33 x 231 Log Off strip (SHELL-34) | 2026-12-04 |
| `dll/win32/shell32/res/bitmaps/Readme.txt` | One line says Afterglow replaces the bitmaps listed there (SHELL-34) | 2026-12-04 |
| `dll/cpl/sysdm/resources/rosbitmap.bmp` | Replaced with Afterglow's 320 x 159 live-disc logo (SHELL-35) | 2026-12-04 |
| `dll/cpl/sysdm/resources/rosbitmap_mask.bmp` | Replaced with the matching 320 x 159 alpha mask (SHELL-35) | 2026-12-04 |
| `boot/boot_images.cmake` | `ISO_VOLNAME` is `Afterglow` and `ISO_MANUFACTURER` is `Liminal HQ Labs (unofficial ReactOS remaster)` (REL-1, REL-2) | 2026-12-04 |
| `drivers/setup/blue/blue.c` | `DefaultPalette[]` holds Afterglow's 16 colours, and the attribute registers of `VidpMode3Regs` are the identity so each index reads its own DAC entry (SETUP-13, SETUP-14) | 2026-12-04 |
| `base/shell/cmd/cmd.c` | The startup banner prints the Afterglow copyright line (`AFTERGLOW_STR_COPYRIGHT_A`) after ReactOS's, and a dated entry is added to the History block (REL-19, REL-21, REL-24) | 2026-12-04 |
| `base/shell/cmd/ver.c` | `ver` with a switch prints the Afterglow copyright line after ReactOS's, and a dated entry is added to the History block (REL-19, REL-21, REL-24) | 2026-12-04 |
| `dll/win32/shell32/wine/shell32_main.c` | `SHELL_Authors`, the About box Authors list, gets `AFTERGLOW_STR_COPYRIGHT_U8` as a third entry, and a dated notice is added under the copyright block (REL-19, REL-22, REL-24) | 2026-12-04 |
| `dll/cpl/sysdm/sysdm.rc` | `IDS_DEVS`, the System Properties credits, ends with an "Afterglow for ReactOS (unofficial)" and "Liminal HQ" section after "Wine Team", and a dated notice is added (REL-23, REL-24) | 2026-12-04 |
| `base/system/winlogon/screensaver.c` | `StartScreenSaver` runs the screen saver as SYSTEM on the logon desktop when nobody is logged on, and ignores a start request that queued before the last input (SHELL-19, SHELL-20) | 2026-12-04 |
| `dll/win32/syssetup/wizard.c` | `GenerateComputerName` names a new computer `AFTERGLOW-` plus five random characters instead of `REACTOS-` plus seven (SHELL-29) | 2026-12-04 |
| `dll/win32/syssetup/wizard.c` | The Appearance page selects the theme the setup INF names in `CustomDefaultThemeFile` (or the classic theme) without applying it again (SETUP-20), and scrolls it into view after the page is shown (SETUP-25) | 2026-12-04 |
| `dll/win32/syssetup/wizard.c` | `Themes[]` gets Afterglow as the fifth entry, with the preview bitmap `IDB_AFTERGLOW` and the name `IDS_AFTERGLOW` (SETUP-21) | 2026-12-04 |
| `dll/win32/syssetup/resource.h` | `IDB_AFTERGLOW` (108) and `IDS_AFTERGLOW` (3804) (SETUP-21) | 2026-12-04 |
| `dll/win32/syssetup/syssetup.rc` | `IDB_AFTERGLOW` names `resources/thmafterglow.bmp` (SETUP-21) | 2026-12-04 |
| `dll/win32/syssetup/resources/thmafterglow.bmp` | New: Afterglow's 180 x 163 24-bit preview for the Appearance page, the size and depth of the other four (SETUP-22) | 2026-12-04 |
| `dll/win32/syssetup/lang/*.rc` (all 34 languages) | One line each, `IDS_AFTERGLOW "Afterglow"`, after `IDS_MIZU`; a proper name, so it is not translated (SETUP-23) | 2026-12-04 |
| `dll/cpl/sysdm/advanced.c` | `BugLink` is this repository's issue tracker instead of `jira.reactos.org` (SHELL-30) | 2026-12-04 |
| `media/inf/shortcuts.inf` | The installed desktop's Read Me shortcut opens `README-AFTERGLOW.txt` and is titled "Afterglow Read Me" (SHELL-31) | 2026-12-04 |
| `base/shell/explorer/res/bmp/143.bmp` | Replaced with Afterglow's 25 x 20 32-bit Start button orb, which carries the ReactOS flag in stock (SHELL-36) | 2026-12-04 |
| `base/shell/explorer/res/bmp/158.bmp` | Replaced with Afterglow's 21 x 233 24-bit Start menu side banner, which reads "ReactOS" in stock (SHELL-36) | 2026-12-04 |
| `base/shell/explorer/res/bmp/145.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_TASKBARPROP_AUTOHIDE`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/146.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_TASKBARPROP_LOCK_GROUP_QL`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/147.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_TASKBARPROP_NOLOCK_GROUP_QL`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/148.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_TASKBARPROP_LOCK_NOGROUP_QL`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/149.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_TASKBARPROP_NOLOCK_NOGROUP_QL`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/150.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_TASKBARPROP_LOCK_GROUP_NOQL`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/151.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_TASKBARPROP_NOLOCK_GROUP_NOQL`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/152.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_TASKBARPROP_LOCK_NOGROUP_NOQL`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/153.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_TASKBARPROP_NOLOCK_NOGROUP_NOQL`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/154.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_SYSTRAYPROP_SHOW_SECONDS_NODESK`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/155.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_SYSTRAYPROP_HIDE_SECONDS_NODESK`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/170.bmp` | Replaced with Afterglow's 300 x 180 24-bit preview for `IDB_STARTPREVIEW`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/171.bmp` | Replaced with Afterglow's 300 x 180 24-bit preview for `IDB_STARTPREVIEW_CLASSIC`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/180.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_SYSTRAYPROP_HIDE_CLOCK_NODESK`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/181.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_SYSTRAYPROP_HIDE_NOCLOCK_NODESK`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/182.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_SYSTRAYPROP_SHOW_CLOCK_NODESK`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/183.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_SYSTRAYPROP_SHOW_NOCLOCK_NODESK`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/184.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_SYSTRAYPROP_SHOW_SECONDS_DESK`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/185.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_SYSTRAYPROP_HIDE_SECONDS_DESK`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/186.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_SYSTRAYPROP_HIDE_CLOCK_DESK`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/187.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_SYSTRAYPROP_HIDE_NOCLOCK_DESK`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/188.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_SYSTRAYPROP_SHOW_CLOCK_DESK`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `base/shell/explorer/res/bmp/189.bmp` | Replaced with Afterglow's 336 x 35 24-bit preview for `IDB_SYSTRAYPROP_SHOW_NOCLOCK_DESK`, which shows the ReactOS Start flag in stock (SHELL-37) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_normal.cur` | Replaced with Afterglow's 32 x 32 32-bit the arrow (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_ibeam.cur` | Replaced with Afterglow's 32 x 32 32-bit the text cursor (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_wait.cur` | Replaced with Afterglow's 32 x 32 32-bit the busy pointer (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_cross.cur` | Replaced with Afterglow's 32 x 32 32-bit the crosshair (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_up.cur` | Replaced with Afterglow's 32 x 32 32-bit the up arrow (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_sizenwse.cur` | Replaced with Afterglow's 32 x 32 32-bit the diagonal resize pointer (north-west to south-east) (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_sizenesw.cur` | Replaced with Afterglow's 32 x 32 32-bit the diagonal resize pointer (north-east to south-west) (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_sizewe.cur` | Replaced with Afterglow's 32 x 32 32-bit the horizontal resize pointer (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_sizens.cur` | Replaced with Afterglow's 32 x 32 32-bit the vertical resize pointer (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_sizeall.cur` | Replaced with Afterglow's 32 x 32 32-bit the move pointer (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_no.cur` | Replaced with Afterglow's 32 x 32 32-bit the unavailable pointer (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_appstarting.cur` | Replaced with Afterglow's 32 x 32 32-bit the working-in-background pointer (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_help.cur` | Replaced with Afterglow's 32 x 32 32-bit the help pointer (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_hand.cur` | Replaced with Afterglow's 32 x 32 32-bit the link hand (SHELL-38) | 2026-12-04 |
| `win32ss/user/user32/resources/oic_sample.ico` | Replaced with Afterglow's 16, 32 and 48 px 32-bit the default program icon (`IDI_APPLICATION`, group 100) (SHELL-40) | 2026-12-04 |
| `win32ss/user/user32/resources/oic_bang.ico` | Replaced with Afterglow's 16, 32 and 48 px 32-bit the warning message-box icon (`IDI_WARNING`, group 101) (SHELL-40) | 2026-12-04 |
| `win32ss/user/user32/resources/oic_ques.ico` | Replaced with Afterglow's 16, 32 and 48 px 32-bit the question message-box icon (`IDI_QUESTION`, group 102) (SHELL-40) | 2026-12-04 |
| `win32ss/user/user32/resources/oic_hand.ico` | Replaced with Afterglow's 16, 32 and 48 px 32-bit the error message-box icon (`IDI_ERROR`, group 103) (SHELL-40) | 2026-12-04 |
| `win32ss/user/user32/resources/oic_note.ico` | Replaced with Afterglow's 16, 32 and 48 px 32-bit the information message-box icon (`IDI_INFORMATION`, group 104) (SHELL-40) | 2026-12-04 |
| `win32ss/gdi/eng/mouse.c` | `GreSetPointerShape` lays a soft shadow under 32-bit pointers when the pointer shadow setting is on, through `IntCreateShadowedPointer` (SHELL-49, SHELL-50) | 2026-12-04 |
| `win32ss/user/ntuser/sysparams.c` | `SPI_SETCURSORSHADOW` makes the next mouse move send the pointer shape again, so the shadow changes at once (SHELL-49) | 2026-12-04 |
| `boot/bootdata/hivedef.inf` | `UserPreferencesMask` is `10,20,00,80`, so the pointer shadow is on (SHELL-51), and `FontSmoothing` is `"2"` (SHELL-53) | 2026-12-04 |
| `win32ss/gdi/ntgdi/freetype.c` | `IntGetFontRenderMode` honours the font smoothing setting and draws `CLEARTYPE_QUALITY` as greyscale instead of the LCD mode (SHELL-52) | 2026-12-04 |
| `win32ss/user/ntuser/cursoricon.c` | `NtUserSetSystemCursor` replaces the image of an already loaded system cursor in place (swaps the bitmaps, hot spot and size into the original object, redraws it if it is on screen and destroys the donor), where it only logged a FIXME (SHELL-59) | 2026-12-04 |
| `win32ss/user/user32/windows/cursoricon.c` | New `LoadUserCursorScheme` reads the 14 pointer values of `HKCU\Control Panel\Cursors` and sets each system cursor, a file at its own size or the built-in pointer for an empty value (SHELL-60) | 2026-12-04 |
| `win32ss/user/user32/misc/desktop.c` | `SPI_SETCURSORS` is handled in `user32` by `LoadUserCursorScheme`, so Mouse Properties applies a scheme at once (SHELL-60) | 2026-12-04 |
| `win32ss/user/user32/misc/logon.c` | `UpdatePerUserSystemParameters` applies the user's pointer scheme at logon (SHELL-61) | 2026-12-04 |
| `win32ss/user/user32/include/user32p.h` | Declares `LoadUserCursorScheme` (SHELL-60) | 2026-12-04 |
| `boot/bootdata/hivedef.inf` | `ScreenSaverIsSecure` is `0`, so "On resume, password protect" is off by default (SHELL-62) | 2026-12-04 |
| `dll/win32/imageres/` | New resource-only module: `CMakeLists.txt`, `imageres.rc` and `res/showdesktop.ico`, Afterglow's Show Desktop icon as `imageres.dll` icon group 110, installed in `reactos/system32` (SHELL-55, SHELL-56) | 2026-12-04 |
| `dll/win32/CMakeLists.txt` | `add_subdirectory(imageres)` (SHELL-55) | 2026-12-04 |
| `dll/win32/shell32/res/icons/512.ico` | Replaced with Afterglow's browser icon (16, 32 and 48 px), used by `IDI_SHELL_WEB_BROWSER` 512 and `IDI_SHELL_WEB_BROWSER2` 239, the "Internet Browser" desktop item (SHELL-57) | 2026-12-04 |
| `modules/rosapps/applications/CMakeLists.txt` | `add_subdirectory(screensavers)` is removed, so rosapps' eight screen savers are not built or installed (REL-27) | 2026-12-04 |
| `boot/bootdata/txtsetup.sif` | `[NLS] DefaultLanguage` is `00001009`, English (Canada) (SETUP-27) | 2026-12-04 |
| `boot/bootdata/bootcd/unattend.inf` | `LocaleID` is `1009` (SETUP-27) | 2026-12-04 |
| `boot/bootdata/livecd/unattend.inf` | `LocaleID` is `1009` (SETUP-27) | 2026-12-04 |
| `boot/bootdata/hivesys.inf` | `Nls\Language` `Default` is `1009` (SETUP-29) | 2026-12-04 |
| `boot/bootdata/hivedef.inf` | `Control Panel\International` `Locale` is `00001009` (SETUP-29) | 2026-12-04 |
| `dll/win32/kernel32/winnls/nls/enc.nls` | English (Canada) uses 24-hour time, `yyyy-MM-dd` dates and "a.m." and "p.m." (SETUP-28) | 2026-12-04 |
| `win32ss/drivers/miniport/bochs/bochsmp_reg.inf` | The default mode is 1024 x 768 x 32 (SHELL-65) | 2026-12-04 |
| `win32ss/drivers/miniport/vbe/vbemp_reg.inf` | The default mode is 1024 x 768 (SHELL-65) | 2026-12-04 |
| `boot/bootdata/CMakeLists.txt` | `AFTERGLOW-CHANGES.txt` goes on the disc beside `README-AFTERGLOW.txt` (REL-29) | 2026-12-04 |
| `.gitattributes` | `docs/disc/AFTERGLOW-CHANGES.txt` is checked out with CRLF line ends, so the disc document reads in Notepad (REL-29) | 2026-12-04 |
| `dll/win32/cards/res/default/*.bmp` (57 files) | Replaced with Afterglow's 72 x 112 24-bit card bitmaps rendered from the pinned afterglow-themes commit: the 52 classic faces, `FreeCard.bmp`, `Joker.bmp`, the sunset back as `Background_1.bmp`, `XSign.bmp` and `OSign.bmp` (ART-22, ART-23) | 2026-12-04 |
| `sdk/lib/3rdparty/cardlib/cardwindow.cpp` | The table's base colour is the dusk navy `#1f2554`, not green (SHELL-63) | 2026-12-04 |
| `boot/bootdata/icon.ico` | Replaced with Afterglow's disc icon (16, 32 and 48 px, 32-bit), rendered from the pinned afterglow-themes commit (REL-30) | 2026-12-04 |
| `base/setup/welcome/res/welcome.ico` | Replaced with Afterglow's disc icon (16, 32 and 48 px, 32-bit) (REL-30) | 2026-12-04 |
| `.gitattributes` | `docs/decisions.md` and `CHANGES-AFTERGLOW.md` merge as unions, so two branches that each append a row do not conflict (CI-19) | 2026-12-04 |
| `win32ss/user/ntuser/msgqueue.c` | `UserSetCursor` and `co_MsqInsertMouseMessage` draw the current frame of an animated cursor, where they passed the ACON's own empty bitmaps to `GreSetPointerShape` (SHELL-66) | 2026-12-04 |
| `win32ss/user/ntuser/cursoricon.c`, `win32ss/user/ntuser/cursoricon.h` | `IntGetCursorFrame` returns the frame an animated cursor shows now (SHELL-66) | 2026-12-04 |
| `win32ss/user/ntuser/input.c` | `RawInputThreadMain` calls `IntAnimateCursor` after each timer tick, which steps an animated pointer (SHELL-67) | 2026-12-04 |
| `win32ss/user/ntuser/cursoricon.c`, `win32ss/user/ntuser/cursoricon.h`, `win32ss/user/ntuser/msgqueue.c` | Every cursor object has room for an animated cursor, `NtUserSetSystemCursor` replaces a system cursor with an animated one (and back), and the pointer on screen steps through its frames (SHELL-67) | 2026-12-04 |
| `win32ss/user/user32/windows/cursoricon.c` | `LoadImage` with `LR_LOADFROMFILE` loads an `.ani` file, where it logged "unimplemented" (SHELL-67) | 2026-12-04 |
| `media/wallpapers/Dusk.bmp` and 19 more | New: Afterglow's twenty 1024 x 768 wallpapers, rendered from the pinned afterglow-themes commit; `Dusk.bmp` is the old `Afterglow.bmp` renamed (ART-24, REL-32) | 2026-12-04 |
| `media/wallpapers/CMakeLists.txt` | Installs the twenty wallpapers, each as one quoted item because the names hold spaces (REL-32) | 2026-12-04 |
| `boot/bootdata/hivedef.inf` | The default `Wallpaper` is `Dusk.bmp` (SHELL-45) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_pen.cur` | Replaced with Afterglow's 32 x 32 32-bit `pen` pointer (ART-25) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_icon.cur` | Replaced with Afterglow's 32 x 32 32-bit `icon` pointer (ART-25) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_size.cur` | Replaced with Afterglow's 32 x 32 32-bit `move` pointer (ART-25) | 2026-12-04 |
| `win32ss/user/user32/resources/ocr_cdautostart.cur` | Replaced with Afterglow's 32 x 32 32-bit `autostart` pointer (ART-25) | 2026-12-04 |
| `dll/win32/ole32/drag_move.cur` | Replaced with Afterglow's 32 x 32 32-bit `drag-move` pointer (ART-25) | 2026-12-04 |
| `dll/win32/ole32/drag_copy.cur` | Replaced with Afterglow's 32 x 32 32-bit `drag-copy` pointer (ART-25) | 2026-12-04 |
| `dll/win32/ole32/drag_link.cur` | Replaced with Afterglow's 32 x 32 32-bit `drag-link` pointer (ART-25) | 2026-12-04 |
| `dll/win32/ole32/nodrop.cur` | Replaced with Afterglow's 32 x 32 32-bit `no` pointer (ART-25) | 2026-12-04 |
| `dll/win32/comctl32/idc_copy.cur` | Replaced with Afterglow's 32 x 32 32-bit `drag-copy` pointer (ART-25) | 2026-12-04 |
| `dll/win32/comctl32/idc_movebutton.cur` | Replaced with Afterglow's 32 x 32 32-bit `move-button` pointer (ART-25) | 2026-12-04 |
| `dll/win32/comctl32/idc_divider.cur` | Replaced with Afterglow's 32 x 32 32-bit `divider` pointer (ART-25) | 2026-12-04 |
| `dll/win32/comctl32/idc_divideropen.cur` | Replaced with Afterglow's 32 x 32 32-bit `divider-open` pointer (ART-25) | 2026-12-04 |
| `dll/win32/riched20/ocr_reverse.cur` | Replaced with Afterglow's 32 x 32 32-bit `arrow-reverse` pointer (ART-25) | 2026-12-04 |
| `base/applications/mspaint/img/pen.cur` | Replaced with Afterglow's 32 x 32 32-bit `paint-pencil` pointer (ART-25) | 2026-12-04 |
| `base/applications/mspaint/img/airbrush.cur` | Replaced with Afterglow's 32 x 32 32-bit `paint-airbrush` pointer (ART-25) | 2026-12-04 |
| `base/applications/mspaint/img/fill.cur` | Replaced with Afterglow's 32 x 32 32-bit `paint-fill` pointer (ART-25) | 2026-12-04 |
| `base/applications/mspaint/img/color.cur` | Replaced with Afterglow's 32 x 32 32-bit `paint-picker` pointer (ART-25) | 2026-12-04 |
| `base/applications/mspaint/img/zoom.cur` | Replaced with Afterglow's 32 x 32 32-bit `zoom` pointer (ART-25) | 2026-12-04 |
| `base/applications/mspaint/img/handdrag.cur` | Replaced with Afterglow's 32 x 32 32-bit `grab` pointer (ART-25) | 2026-12-04 |
| `base/applications/wordpad/res/zoom.cur` | Replaced with Afterglow's 32 x 32 32-bit `zoom` pointer (ART-25) | 2026-12-04 |
| `dll/win32/shimgvw/res/handdrag.cur` | Replaced with Afterglow's 32 x 32 32-bit `grab` pointer (ART-25) | 2026-12-04 |
| `media/cursors/` (28 files) and `media/cursors/CMakeLists.txt` | New: the Outline and Large pointer files the two schemes name, rendered from the pinned afterglow-themes commit (ART-26, SHELL-69) | 2026-12-04 |
| `media/CMakeLists.txt` | `add_subdirectory(cursors)` (SHELL-69) | 2026-12-04 |
| `base/shell/explorer/syspager.cpp` | `CBalloonQueue::UpdateInfo` ignores a balloon when `EnableBalloonTips` is 0 or the `TaskbarNoNotification` policy is set; a missing value is on, and a dated notice is added (SHELL-71) | 2026-12-04 |
| `dll/win32/comctl32/listview.c` | With `LVS_EX_INFOTIP` the list view sends `LVN_GETINFOTIPW` when the pointer rests on an item and shows the tip it gets in a tracking tooltip; a hover selects an item only with `LVS_EX_TRACKSELECT`; a dated notice is added (SHELL-73) | 2026-12-04 |
| `dll/win32/shell32/CDefView.cpp` | `LVN_GETINFOTIPW` is answered with the item's info tip (`GetItemInfoTip`: `IQueryInfo`, else the comment column, else type, date modified and size), unless `ShowInfoTip` is off; a dated notice is added (SHELL-73) | 2026-12-04 |
| `boot/bootdata/hivesft.inf` | The "Afterglow Outline" and "Afterglow Large" pointer schemes are added; "ReactOS Default" is renamed "Afterglow Default" (SHELL-70, SHELL-74) | 2026-12-04 |
| `boot/bootdata/hivedef.inf` | The selected pointer scheme is "Afterglow Default" (SHELL-74) | 2026-12-04 |
| `boot/bootdata/hivesft.inf` | The "Afterglow Outline" and "Afterglow Large" pointer schemes are added; "ReactOS Default" is not changed (SHELL-70) | 2026-12-04 |
| `media/themes/Afterglow/CMakeLists.txt` | The ten Afterglow `.theme` files are installed beside the style (SETUP-30) | 2026-12-04 |
| `.gitattributes` | `media/themes/Afterglow/*.theme` are checked out with CRLF line ends (SETUP-30) | 2026-12-04 |
| `dll/win32/syssetup/syssetup.rc`, `dll/win32/syssetup/resource.h` | The ten palette previews are bitmap resources `IDB_DUSK` to `IDB_INDIGOLIGHT`, 109 to 118 (SETUP-31) | 2026-12-04 |
| `dll/cpl/desk/desk.c`, `dll/cpl/desk/theme.c`, `dll/cpl/desk/appearance.h` | `ActivateMSTheme` takes `/color:` and `/size:` (SETUP-32) | 2026-12-04 |
| `dll/win32/syssetup/wizard.c` | `EnableVisualTheme` reads the colour scheme, size and wallpaper of a `.theme` file (SETUP-33) | 2026-12-04 |
| `dll/win32/syssetup/wizard.c` | The Appearance page is a list of palettes, a Dark and Light pair and one preview, applied on Next, with Classic last (SETUP-35 to SETUP-37) | 2026-12-04 |
| `dll/win32/syssetup/resource.h` | `IDC_THEMELIST` to `IDC_THEMEMODEGROUP` and `IDS_DUSK` to `IDS_INDIGO` (SETUP-35, SETUP-38) | 2026-12-04 |
| `dll/win32/syssetup/lang/*.rc` (34 files) | `IDD_THEMEPAGE` has the list, the mode pair and the preview, and the five palette names are strings (SETUP-35, SETUP-38) | 2026-12-04 |
| `win32ss/user/ntuser/sysparams.c`, `win32ss/user/ntuser/sysparams.h` | `gspv.uiFontHinting` and `gspv.bFontStemDarkening` are read from `AfterglowFontHinting` and `AfterglowStemDarkening` when a user logs on, and handed to FreeType (SHELL-75) | 2026-12-04 |
| `win32ss/gdi/ntgdi/freetype.c`, `win32ss/gdi/ntgdi/font.h`, `win32ss/gdi/ntgdi/text.h` | One load target (light hinting by default) for every glyph load, with the hinting in the glyph cache key; `IntApplyFontProperties` sets stem darkening (SHELL-76, SHELL-77) | 2026-12-04 |
| `win32ss/drivers/font/ftfd/ftfd.spec` | `FT_Property_Set` is exported to win32k, which sets stem darkening with it (SHELL-75) | 2026-12-04 |
| `base/setup/lib/muifonts.h`, `media/inf/font.inf`, `boot/bootdata/livecd.inf` | `MS Shell Dlg` and `MS Shell Dlg 2` are Afterglow UI for Latin code pages (SHELL-80) | 2026-12-04 |
| `boot/bootdata/hivedef.inf` | The six `WindowMetrics` fonts are Afterglow UI at -11, and the desktop icon cell is 85 px (SHELL-80) | 2026-12-04 |
| `boot/bootdata/hivesft.inf` | `FontLink` for Afterglow UI: Tahoma, then the CJK fonts (SHELL-81) | 2026-12-04 |
| `media/fonts/CMakeLists.txt`, `boot/bootdata/CMakeLists.txt` | Afterglow UI's three files go in `Fonts`, and its licence text on the disc (SHELL-80) | 2026-12-04 |
| `media/fonts/aglui.ttf`, `agluisb.ttf`, `agluib.ttf` | Afterglow UI is condensed to 9/10 with a 13 px line at 8 pt, so dialogs have Tahoma's 6 x 13 unit (SHELL-89, SHELL-90) | 2026-12-05 |
| `scripts/qemu-shots.py` | A second lock slot, so two QEMU runs can go at once (CI-30) | 2026-12-05 |
| `win32ss/user/ntuser/sysparams.c` | `SpiLoadSysColors` reads `Control Panel\Colors` with the per-user settings, so the first paint, the "Please wait" box and the logon screen use the hive's colours, not the built-in table (SHELL-97, SHELL-99) | 2026-12-04 |
| `win32ss/gdi/ntgdi/stockobj.c` | The built-in `COLOR_BACKGROUND` is Dusk, a fallback for a hive with no `Background` value (SHELL-98) | 2026-12-04 |
| `dll/win32/uxtheme/nonclient.c` | `DrawClassicFrame` draws the bottom and right sides of a `WS_BORDER` frame as positive rectangles instead of `PatBlt` calls with a negative size, so a tooltip has a full frame; a dated notice is added (SHELL-85) | 2026-12-04 |
| `base/applications/rapps/loaddlg.cpp` | The download bar's text colours follow the window text, so it reads on the orange fill and the white trough (SHELL-104) | 2026-12-05 |
| `sdk/lib/3rdparty/freetype/include/freetype/config/ftoption.h` | `FT_CONFIG_OPTION_SUBPIXEL_RENDERING` is left off, so LCD glyphs use FreeType's Harmony (SHELL-105) | 2026-12-05 |
| `win32ss/gdi/ntgdi/freetype.c` | `IntGetGlyphRenderMode`, the LCD glyph mask in `IntExtTextOutW` and the widening of embedded bitmaps in `IntGetBitmapGlyphWithCache` for ClearType text (SHELL-106, SHELL-107, SHELL-110) | 2026-12-05 |
| `win32ss/gdi/eng/bitblt.c` | `LcdBltMask`, the per-channel blend with orientation and contrast, and its dispatch in `EngMaskBitBlt` (SHELL-107, SHELL-108) | 2026-12-05 |
| `boot/bootdata/hivedef.inf` | `FontSmoothingGamma` 1400 and a note on the smoothing values (SHELL-109) | 2026-12-05 |
| `dll/cpl/desk/lang/en-US.rc`, `dll/cpl/desk/lang/en-GB.rc` | `IDS_CLEARTYPEEFFECT` reads "ClearType" (SHELL-111) | 2026-12-05 |
| `boot/bootdata/hivedef.inf` | The 3D Text saver's `DisplayString` is removed with the saver (SHELL-100) | 2026-12-05 |
| `dll/cpl/desk/screensaver.c` | The screensaver preview window is sized by `GetPreviewScreenRect`, which scales the monitor bitmap's screen rectangle by the preview control's size over the bitmap's size, instead of using fixed pixels (SHELL-117) | 2026-12-05 |
| `modules/rosapps/applications/devutils/gdihv/system.ico`, `fraginator/icon1.ico`, `sysutils/fontsub/fontsub.ico`, `sysutils/screenshot/snap.ico` | Afterglow icons for four rosapps programs (ART-49) | 2026-12-05 |
| `dll/cpl/console/res/terminal.ico`, `base/shell/explorer/res/ico/100.ico` | Afterglow icons for the Console applet and Explorer (ART-50) | 2026-12-05 |
| `win32ss/user/user32/controls/listbox.c` | An unselected list box item's text is clipped to the item, not to its text width, so a glyph whose ink passes its advance keeps its last pixels (SHELL-112) | 2026-12-05 |
| `dll/win32/comctl32/listbox.c` | The same list box item clip as the user32 list box, for windows that use comctl32 version 6 (SHELL-112) | 2026-12-05 |
| `dll/win32/syssetup/resources/thmafterglow.bmp`, `thmaurora.bmp`, `thmauroralight.bmp`, `thmdusk.bmp`, `thmdusklight.bmp`, `thmember.bmp`, `thmemberlight.bmp`, `thmgraphite.bmp`, `thmgraphitelight.bmp`, `thmindigo.bmp`, `thmindigolight.bmp` | The dark Appearance previews show a palette's dark chrome over the classic window body, as the dark styles draw real windows (ART-40) | 2026-12-04 |
| 324 `.ico` files across shell32, Control Panel, Setup, programs, system DLLs and the legacy DOS and dial-up set | Afterglow icons for the remaining stock icons, from afterglow-themes `de73315` (ART-51) | 2026-12-05 |
| `dll/win32/newdev/resources/watermark.bmp`, `header.bmp`, `dll/cpl/hdwwiz/resources/watermark.bmp`, `header.bmp` | Replaced with Afterglow's wizard panel and header (164 x 400 and 49 x 49, 24-bit) (ART-45) | 2026-12-05 |
| `dll/cpl/appwiz/resources/shortcut.bmp`, `watermark.bmp` | Replaced with Afterglow's Create Shortcut wizard panel (164 x 400, 24-bit); `watermark.bmp` is the unused twin (ART-45, ART-48) | 2026-12-05 |
| `dll/shellext/zipfldr/res/watermark.bmp`, `header.bmp` | Replaced with Afterglow's Extract Wizard panel and header (164 x 628 and 49 x 49, 24-bit) (ART-45) | 2026-12-05 |
| `dll/win32/cryptui/res/cert.bmp`, `certerror.bmp`, `certwarning.bmp`, `certwatermark.bmp`, `certheader.bmp` | Replaced with Afterglow's certificate pictures, wizard panel and header (24-bit) (ART-45) | 2026-12-05 |
| `dll/win32/credui/res/banner.bmp` | Replaced with Afterglow's 320 x 60 credential prompt banner (ART-45) | 2026-12-05 |
| `base/applications/taskmgr/res/trayicon.bmp` | Replaced with Afterglow's 16 x 16 tray meter ground, 24-bit (ART-45) | 2026-12-05 |
| `base/applications/mscutils/servman/res/*.bmp` (9 files) | Replaced with Afterglow's Services toolbar glyphs (16 x 16, 24-bit) (ART-45) | 2026-12-05 |
| `dll/win32/shimgvw/res/*.bmp` (16 files) | Replaced with Afterglow's image viewer toolbar glyphs (16 x 16, 24-bit) (ART-45) | 2026-12-05 |
| `dll/win32/devmgr/resources/root.bmp`, `toolbar.bmp`, `dll/win32/aclui/res/usrgrp.bmp` | Replaced with Afterglow's Device Manager tree root and toolbar and the Security tab's user strip (ART-45) | 2026-12-05 |
| `dll/win32/browseui/res/230.bmp`, `231.bmp` | Replaced with Afterglow's 20 x 20 Go button, 32-bit with alpha (ART-45) | 2026-12-05 |
| `dll/win32/comctl32/idb_std_small.bmp`, `idb_std_large.bmp`, `idb_view_small.bmp`, `idb_view_large.bmp`, `idb_hist_small.bmp`, `idb_hist_large.bmp` | Replaced with Afterglow's standard, view and history toolbar strips, 32-bit `BI_RGB` with alpha where stock is `BI_BITFIELDS` (ART-45, ART-46) | 2026-12-05 |
| `dll/win32/hhctrl.ocx/res/hhtoolbar.bmp`, `hhtreeview.bmp`, `dll/win32/ieframe/resources/ietoolbar.bmp` | Replaced with Afterglow's Help and Internet Explorer toolbar strips, 32-bit `BI_RGB` with alpha where stock is `BI_BITFIELDS` (ART-45, ART-46) | 2026-12-05 |
| `base/applications/CMakeLists.txt` | `add_subdirectory(afterglow)` adds the Afterglow programs that are not screen savers (SHELL-118) | 2026-12-05 |
| `base/applications/afterglow/CMakeLists.txt`, `base/applications/afterglow/porchlight/CMakeLists.txt`, `AGPORCH.EXE`, `afterglow-pointer-default.bmp`, `afterglow-pointer-large.bmp`, `afterglow-pointer-outline.bmp`, `afterglow_shortcuts.inf`, `porchlight_reg.inf` | New: the welcome tour, Porchlight, a prebuilt program pinned by `assets/afterglow/apps.toml`, its pictures, the Start menu entry and the first-logon `Run` value, behind the `AFTERGLOW_PORCHLIGHT` switch (SHELL-118 to SHELL-122) | 2026-12-05 |
| `boot/bootdata/packages/reactos.dff.in` | Directories 83 and 84, `\Program Files\Afterglow\Porchlight` and its `images` folder (SHELL-120) | 2026-12-05 |
| `sdk/cmake/CMakeMacros.cmake` | `dir_to_num` knows `programfiles/afterglow/porchlight` (83) and its `images` folder (84) (SHELL-120) | 2026-12-05 |
| `dll/win32/syssetup/install.c` | `InstallStartMenuItems` also reads an optional `afterglow_shortcuts.inf`, as it does `rosapps_shortcuts.inf` (SHELL-120) | 2026-12-05 |
| `base/setup/lib/install.c` | `AddSectionToCopyQueueCab` builds a file's destination with `BuildFullDirectoryPath`, as the directories are, so a directory that starts with `\` is a path from the root of the installation partition for the files too (SHELL-120) | 2026-12-05 |
| `boot/bootdata/CMakeLists.txt` | A prebuilt live-disc Start menu link, "Welcome to Afterglow", unless `AFTERGLOW_PORCHLIGHT` is `off` (SHELL-120, SHELL-122) | 2026-12-05 |
| `dll/win32/syssetup/syssetup.rc`, `dll/win32/syssetup/resource.h` | The Appearance previews are 220 x 199 and each has a 72 x 65 thumbnail, `IDB_CLASSICTN` and `IDB_DUSKTN` to `IDB_INDIGOLIGHTTN`, 119 to 129; `IDB_AFTERGLOW` is gone (SETUP-51) | 2026-12-05 |
| `dll/win32/syssetup/resources/thmclassic.bmp` | Classic's preview is drawn in the Afterglow template with the classic colours (SETUP-52) | 2026-12-05 |
| `dll/win32/syssetup/wizard.c` | The Appearance page is a gallery: `SetupThemeGallery` draws a 3 x 2 grid of thumbnails, the page shows a large picture beside it, and `THEME_VARIANT` has a thumbnail resource (SETUP-50, SETUP-53, SETUP-54) | 2026-12-05 |
| `dll/win32/syssetup/resource.h` | `IDC_THEMEGALLERY`, `IDC_THEMEMODELABEL` and `IDC_THEMENAME` (SETUP-50) | 2026-12-05 |
| `dll/win32/syssetup/lang/*.rc` (34 files) | `IDD_THEMEPAGE` holds the label, the gallery, the large picture with its name, and "Mode:" with the two radio buttons (SETUP-50, SETUP-55) | 2026-12-05 |
| `.github/workflows/ci.yml` | The build job checks `syssetup.dll` is at most 3 MiB (SETUP-56) | 2026-12-05 |
| `ntoskrnl/inbv/resources/logo_xmas.bmp` | Replaced with Afterglow's 414 x 366 Christmas boot logo (the sun in a Santa hat), rendered from the pinned afterglow-themes commit in its own palette (BOOT-24) | 2026-12-05 |
| `ntoskrnl/inbv/resources/hibernate.bmp` | Replaced with Afterglow's 278 x 15 hibernate strip, which the kernel carries and never draws (BOOT-27) | 2026-12-05 |
| `ntoskrnl/include/resource.h` | `AFTERGLOW_XMAS_LOGO` switches the Christmas logo on (BOOT-25) | 2026-12-05 |
| `ntoskrnl/inbv/bootanim.rc` | `IDB_LOGO_XMAS` is carried while `AFTERGLOW_XMAS_LOGO` is defined (BOOT-25) | 2026-12-05 |
| `ntoskrnl/inbv/bootanim.c` | `IsXmasTime()`, `SELECT_LOGO_ID` and the `IsXmas` locals are compiled when `AFTERGLOW_XMAS_LOGO` is defined, not only under `REACTOS_FANCY_BOOT`, so the boot and shutdown screens show the Christmas logo from 20 to 31 December (BOOT-25) | 2026-12-05 |
| `base/shell/rshell/CMakeLists.txt` | `add_cd_file(TARGET rshell DESTINATION reactos FOR all)` puts the Quick Launch band on the disc, and a dated notice is added (SHELL-86) | 2026-12-04 |
| `boot/bootdata/hivesft.inf` | The Quick Launch band's CLSID, in-process server and desk band category are registered (SHELL-86) | 2026-12-04 |
| `base/shell/explorer/precomp.h`, `settings.cpp`, `tbsite.cpp`, `trayprop.cpp`, `traywnd.cpp` | The Quick Launch band is a setting, `ShowQuickLaunch`; the tray adds it after its first layout, Taskbar Properties shows and applies the box, and `CTrayBandSite::ShowQuickLaunch` creates and removes the band (SHELL-87) | 2026-12-05 |
| `boot/bootdata/hivedef.inf` | `ShowQuickLaunch` is 1 in a new profile (SHELL-87) | 2026-12-05 |
| `media/inf/shortcuts.inf` | The Internet Browser is a Quick Launch shortcut on an installed system (SHELL-87) | 2026-12-05 |
| `dll/win32/cards/res/default/Background_2.bmp` to `Background_12.bmp` | Replaced with Afterglow's eleven card backs, 72 x 112 and 24-bit (ART-53) | 2026-12-05 |
| `ntoskrnl/inbv/resources/line.bmp`, `shutdown.bmp`, `hwksta.bmp`, `fwksta.bmp`, `barwksta.bmp`, `barserver.bmp` | Replaced with Afterglow's boot and text-mode bitmaps at the stock sizes, in the logo's palette (ART-53, ART-57) | 2026-12-05 |
| `dll/win32/shell32/res/avis/160+161+167+168.avi`, `164+169.avi` | Replaced with Afterglow's 272 x 60 file copy and delete animations (ART-53, ART-54) | 2026-12-05 |
| `base/applications/mstsc/res/header.bmp` | Replaced with Afterglow's Remote Desktop Connection header (ART-53) | 2026-12-05 |
| `base/applications/games/winmine/rc/*.bmp`, `mplay32/resources/*.bmp`, `mspaint/img/*.bmp`, `sndrec32/resources/*.bmp`, `wordpad/res/*.bmp`, `dll/win32/browseui/res/214.bmp` to `217.bmp` | Replaced with Afterglow's board and toolbar art at the stock sizes (ART-53) | 2026-12-05 |
| `ntoskrnl/inbv/resources/hserver.bmp`, `fserver.bmp` | Replaced with Afterglow's server text-mode header and footer at the stock sizes, in the logo's palette (ART-58, ART-59) | 2026-12-05 |
| `base/applications/afterglow/CMakeLists.txt`, `base/applications/afterglow/afterfetch/CMakeLists.txt`, `afterfetch.exe`, `neofetch.cmd`, `fastfetch.cmd`, `screenfetch.cmd`, `winfetch.cmd` | New: Afterfetch, a prebuilt command-line program pinned by `assets/afterglow/apps.toml`, and four batch shims that run it with the arguments given; all five are installed in `system32`, unless `AFTERGLOW_AFTERFETCH` is `off` (SHELL-126 to SHELL-129) | 2026-12-05 |
| `dll/win32/shell32/CDefView.cpp` | The list view is created hidden when the folder settings carry `FWF_NOICONS`, and the desktop shows no context menu under the `NoDesktop` policy (SHELL-135) | 2026-12-06 |
| `dll/win32/shell32/shelldesktop/CDesktopBrowser.cpp` | The desktop asks for `FWF_NOICONS` when `HideIcons` or `NoDesktop` is set, does not show the hidden list view at start, and shows or hides it on a setting change (SHELL-135) | 2026-12-06 |
| `dll/win32/syssetup/addons.c` | `InstallAddon` skips a missing add-on without the download question when `HKLM\SOFTWARE\Liminal HQ\Afterglow Setup` `OfferAddons` is `0`; unset, it behaves as before (SETUP-57) | 2026-12-07 |
| `dll/win32/uxtheme/nonclient.c` | `ThemeHandleNCPaint` recomputes the caption button rectangles before it paints, so a maximized window has no stale second set of buttons and a restored one keeps its buttons; the dated notice is extended (SHELL-137) | 2026-12-07 |
| `win32ss/user/ntuser/winpos.c` | `co_WinPosSetWindowPos` crops the pixels it copies on a resize to the new client area as well as the old one, so a restored window's right and bottom frame is repainted, not left showing the old client area; the file's notice records it (SHELL-139) | 2026-12-07 |
| `win32ss/gdi/ntgdi/gdiobj.c` | New `GDIOBJ_LockObjectEx`, `GDIOBJ_LockObject` with a flags argument (`GDIOBJFLAG_IGNOREPID` locks an object whatever process owns it); `GDIOBJ_LockObject` calls it with no flags, so it behaves as before; the file's notice records it (SHELL-141) | 2026-12-07 |
| `win32ss/gdi/ntgdi/gdiobj.h` | Declares `GDIOBJ_LockObjectEx` (SHELL-141) | 2026-12-07 |
| `win32ss/gdi/ntgdi/cliprgn.c` | `GdiSelectVisRgn` locks the DC with `GDIOBJFLAG_IGNOREPID`, so the window manager can set the visible region of a DC another process is drawing with; the file's notice records it (SHELL-141) | 2026-12-07 |
| `win32ss/user/ntuser/windc.c` | `DceResetActiveDCEs` also updates the visible region of a cache DC that another process is using, and `DceUpdateVisRgn` clips such a DC to its current visible region when its clip region is out of reach, so a window frame being painted by another process is not drawn over a window shown in front of it; the file's notice records it (SHELL-141) | 2026-12-07 |
| `dll/win32/netid/lang/*.rc` | The Computer Name page's restart text moves right and down, and widens, so the 32 px warning icon no longer runs under it (SHELL-143) | 2026-12-08 |
| `base/shell/cmd/cmd.c`, `base/shell/cmd/ver.c` | The startup banner and `ver` print the Afterglow version line (`AFTERGLOW_STR_VERSION_LONG_A`), and a dated entry is added to each History block (REL-33, REL-34, REL-24) | 2026-12-08 |
| `dll/cpl/sysdm/general.c` | The General tab shows an "Afterglow" version line under the ReactOS version, made in `ShowAfterglowVersion`, and a dated notice is added (REL-33, REL-34, REL-24) | 2026-12-08 |
| `dll/win32/shell32/wine/shell32_main.c` | The About box text gets the Afterglow version as its first line, and a second dated notice is added (REL-33, REL-34, REL-24) | 2026-12-08 |
| `dll/cpl/desk/lang/*.rc` (29 files) | Display Properties > Settings: the "Less" and "More" labels come before the resolution slider in the dialog template, so the slider's focus rectangle is not painted over (SHELL-144) | 2026-12-08 |
| `win32ss/user/ntuser/winpos.c` | `co_WinPosSetWindowPos` copies only the client area when the frame changed, as it does on a resize, so a frame change that leaves the size alone (`DrawMenuBar`) repaints the frame instead of copying the old one onto itself; the file's notice records it (SHELL-145) | 2026-12-08 |
| `win32ss/user/ntuser/sysparams.c` | `SPI_SETNONCLIENTMETRICS` recalculates every window's frame after `InitMetrics` has made the new caption, border and menu sizes current, not before; the file's notice records it (SHELL-149) | 2026-12-09 |
| `win32ss/user/ntuser/winpos.c` | `NtUserSetWindowRgn` passes `SWP_NOZORDER`, so setting a window region no longer raises the window to the top; the file's notice records it (SHELL-151) | 2026-12-09 |
| `base/shell/explorer/traywnd.cpp` | The tray remembers the foreground window when a click is about to activate it (`WM_MOUSEACTIVATE`) and re-activates it when the Start menu is dismissed while the tray still has the foreground; the file has a dated notice (SHELL-148) | 2026-12-09 |
| `win32ss/user/user32/CMakeLists.txt` | A GCC Release build compiles `windows/message.c` with `-O1`: at `-O2` a wide text read from an ANSI window procedure came back empty, so ANSI programs could not save in the common Save As dialog and the 16-bit dialogs drew garbage; the file has a dated notice (SHELL-153) | 2026-12-10 |
| `win32ss/user/user32/CMakeLists.txt` | The notice for building `message.c` with `-O1` names the GCC pass that miscompiles it; no change to the build (SHELL-155) | 2026-12-10 |
