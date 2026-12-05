# The welcome tour and Afterfetch

Two programs that are not ReactOS's own and not screen savers are committed as built files and pinned in `assets/afterglow/apps.toml`: the welcome tour, Porchlight, and the system information program, Afterfetch (below). The check, the pin and the way to update a pin are the same for both.

## The welcome tour, Porchlight

Afterglow's welcome tour, Porchlight (`AGPORCH.EXE`, window title "Welcome to Afterglow"), is written and built in [liminal-hq-labs/afterglow-porchlight](https://github.com/liminal-hq-labs/afterglow-porchlight). This tree commits the built file, as it does the savers (see [savers.md](savers.md)), so the ReactOS build needs no Rust and no network. Decisions are `SHELL-118` to `SHELL-122` in [decisions.md](decisions.md).

## What is committed

- `base/applications/afterglow/porchlight/AGPORCH.EXE`: the program, an i586 Windows program with no ReactOS code in it, and `afterglow-pointer-default.bmp`, `afterglow-pointer-large.bmp` and `afterglow-pointer-outline.bmp`, the three pointer-set pictures of its pointer page.
- `base/applications/afterglow/porchlight/CMakeLists.txt`: installs them (below).
- `afterglow_shortcuts.inf` and `porchlight_reg.inf` in the same folder: the Start menu entry and the Run value.
- `assets/afterglow/apps.toml`: the manifest. One `[source.NAME]` table per repository (`porchlight`, `afterfetch`) holds the repository, the pinned `commit`, the SHA-256 of that commit's uncompressed tar (`tar_sha256`), the build `script` and the Rust `toolchain`. Each `[[file]]` holds the `source` it comes from, the `name`, `to`, `sha256`, `bytes` and the two licences, and the program a `title` it must carry.

The ten palette previews are not committed again. The tour reads `images\afterglow-preview-<palette>[-light].bmp`, and the module copies the files `scripts/sync-art.py` renders for Setup's Appearance page (`dll/win32/syssetup/resources/thm*.bmp`) to those names at configure time.

## Where it goes

| Path on an installed system | What |
|---|---|
| `\Program Files\Afterglow\Porchlight\AGPORCH.EXE` | The program (directory 83 of `reactos.dff.in`) |
| `\Program Files\Afterglow\Porchlight\images\*.bmp` | The thirteen pictures (directory 84) |
| `%SystemRoot%\inf\afterglow_shortcuts.inf` | Read by Setup's `InstallStartMenuItems` after `shortcuts.inf`; makes "Welcome to Afterglow" in the Programs folder |
| `HKCU\...\Run` `AfterglowPorchlight` in the default user's hive | Starts the tour at each logon: `"%SystemDrive%\Program Files\Afterglow\Porchlight\AGPORCH.EXE" /startup` |

The live disc has the same folders under its root and a prebuilt Start menu link to the program. A remix adds `pages*.toml`, a `settings.toml` and its own pictures to the program's folder.

## The switch

`AFTERGLOW_PORCHLIGHT` (a CMake cache value, default `autostart`):

| Value | The disc has |
|---|---|
| `autostart` | The program, its pictures, the Start menu entry and the Run value |
| `menu` | The program, its pictures and the Start menu entry; nothing opens it by itself |
| `off` | None of it |

```sh
cmake ... -DAFTERGLOW_PORCHLIGHT=menu
```

CI builds the default. To keep the tour on a disc but off for a machine, an unattended install or a remix sets `HKLM\Software\Liminal HQ\Afterglow Porchlight` `Autostart` (a DWORD) to `0`: the program then leaves at once on `/startup` for every user, and the Start menu entry still opens it.

## Afterfetch

Afterfetch (`afterfetch.exe`) prints a short system summary beside an Afterglow sun, in the style of neofetch and fastfetch. It is written and built in [liminal-hq-labs/afterfetch](https://github.com/liminal-hq-labs/afterfetch): one Rust program with no C library, 24,576 bytes for the Win32 i586 build, that runs from Windows 95 on. This tree commits that built file, as it does the tour. Decisions are `SHELL-126` to `SHELL-129` in [decisions.md](decisions.md).

| Path on an installed system and the live disc | What |
|---|---|
| `%SystemRoot%\system32\afterfetch.exe` | The program |
| `%SystemRoot%\system32\neofetch.cmd`, `fastfetch.cmd`, `screenfetch.cmd`, `winfetch.cmd` | One-line shims: `@afterfetch.exe %*` |

- **Where.** It goes in `system32` (`reactos/system32` on the disc, as the screen savers do), which every command prompt searches, so there is no `PATH` change and no folder of its own (SHELL-127). It has no Start menu entry, because it is a command-line program: open Command Prompt and type `afterfetch`. The user and host names it prints are the machine's own.
- **Names.** People type the name of the tool they know, so `neofetch`, `fastfetch`, `screenfetch` and `winfetch` run it too (SHELL-128). The shims pass their arguments on, so `neofetch --plain` and `fastfetch --json` work, and an option the program does not know prints its own one-line message and the usage hint and exits 2 (`neofetch --off`). The shim leaves the program's exit code as it is. The four shims are ours, with no ReactOS code, and are not pinned: `scripts/tests/test_check_apps.py` requires each to be the one line and the module's `CMakeLists.txt` to install them.
- **Options.** `--plain`, `--no-logo`, `--logo NAME` (`--logo list` names them), `--colour MODE`, `--json`, `-h`, `-V`, and the slash forms such as `/NOLOGO` and `/?`. The program's own `SPEC.md` is the reference.
- **Switch.** `AFTERGLOW_AFTERFETCH` (a CMake cache value, default `on`): `off` leaves the program and the four shims off the disc (SHELL-129).
- **Pin.** `commit` `5cca3570b46f7c91340bed282f72652df7b17cf2`, a commit on that repository's `main`, built with `platforms/win32/build.sh i586 --out OUT_DIR`. The file is byte-identical to the one that repository's `scripts/repro-win32.sh i586` builds in three directories, passes its `platforms/win32/check.sh i586` (PE structure, imports, only Pentium instructions, 24 KiB budget) and has SHA-256 `0d76a501…`. To move the pin follow [Updating the pin](#updating-the-pin) with `afterfetch` for the repository, `build.sh i586 --out OUT_DIR` for the build and `afterfetch.exe` for the file.

## The check

`python3 scripts/check-apps.py --check` needs Python 3.11 or later and nothing else. It exits 0 when every listed file, of every source, exists with the recorded size and SHA-256, is named by the `CMakeLists.txt` beside it and each program carries its title, 1 on a difference and 2 on a manifest or usage failure. CI's `Apps` job runs it with `scripts/tests/test_check_apps.py`, which also checks that directories 83 and 84 are numbered alike in `reactos.dff.in` and `CMakeMacros.cmake`. It does not rebuild the file. `--measure FILE` prints the `sha256` and `bytes` lines for a new one.

## Updating the pin

1. Get the full commit id: `gh api repos/liminal-hq-labs/afterglow-porchlight/commits/main --jq .sha` (or `afterfetch`), and check that its CI run is green.
2. Get its tar hash: `curl -sL https://codeload.github.com/liminal-hq-labs/afterglow-porchlight/tar.gz/COMMIT | gunzip | sha256sum`.
3. Extract the tar into an empty folder and run `platforms/win32/build.sh --out OUT_DIR` there with the toolchain the manifest names (`rustup toolchain install 1.98.0 --component rust-src,llvm-tools`).
4. Compare `OUT_DIR/AGPORCH.EXE` with the committed file, and the pictures in the tar's `pages/afterglow/images/afterglow-pointer-*.bmp` with the committed ones. A change that touches only the tour's words moves the file. If it changed, run `python3 scripts/check-apps.py --measure FILE`, copy the file over the committed one and edit `sha256` and `bytes`.
5. Edit `commit` and `tar_sha256`, run `python3 scripts/check-apps.py --check`, and update the commit named in `docs/disc/README-AFTERGLOW.txt`.

## Licence

The programs, the shims and the pictures are `Apache-2.0 OR MIT`. See [licences/README.md](licences/README.md).
