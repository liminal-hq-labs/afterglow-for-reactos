# The welcome tour, Porchlight

Afterglow's welcome tour, Porchlight (`AGPORCH.EXE`, window title "Welcome to Afterglow"), is written and built in [liminal-hq-labs/afterglow-porchlight](https://github.com/liminal-hq-labs/afterglow-porchlight). This tree commits the built file, as it does the savers (see [savers.md](savers.md)), so the ReactOS build needs no Rust and no network. Decisions are `SHELL-118` to `SHELL-122` in [decisions.md](decisions.md).

## What is committed

- `base/applications/afterglow/porchlight/AGPORCH.EXE`: the program, an i586 Windows program with no ReactOS code in it, and `afterglow-pointer-default.bmp`, `afterglow-pointer-large.bmp` and `afterglow-pointer-outline.bmp`, the three pointer-set pictures of its pointer page.
- `base/applications/afterglow/porchlight/CMakeLists.txt`: installs them (below).
- `afterglow_shortcuts.inf` and `porchlight_reg.inf` in the same folder: the Start menu entry and the Run value.
- `assets/afterglow/apps.toml`: the manifest. `[source]` holds the repository, the pinned `commit`, the SHA-256 of that commit's uncompressed tar (`tar_sha256`), the build `script` and the Rust `toolchain`. Each `[[file]]` holds the `name`, `to`, `sha256`, `bytes` and the two licences, and the program a `title` it must carry.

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

## The check

`python3 scripts/check-apps.py --check` needs Python 3.11 or later and nothing else. It exits 0 when every listed file exists with the recorded size and SHA-256, is named by the `CMakeLists.txt` beside it and the program carries its title, 1 on a difference and 2 on a manifest or usage failure. CI's `Apps` job runs it with `scripts/tests/test_check_apps.py`, which also checks that directories 83 and 84 are numbered alike in `reactos.dff.in` and `CMakeMacros.cmake`. It does not rebuild the file. `--measure FILE` prints the `sha256` and `bytes` lines for a new one.

## Updating the pin

1. Get the full commit id: `gh api repos/liminal-hq-labs/afterglow-porchlight/commits/main --jq .sha`, and check that its CI run is green.
2. Get its tar hash: `curl -sL https://codeload.github.com/liminal-hq-labs/afterglow-porchlight/tar.gz/COMMIT | gunzip | sha256sum`.
3. Extract the tar into an empty folder and run `platforms/win32/build.sh --out OUT_DIR` there with the toolchain the manifest names (`rustup toolchain install 1.98.0 --component rust-src,llvm-tools`).
4. Compare `OUT_DIR/AGPORCH.EXE` with the committed file, and the pictures in the tar's `pages/afterglow/images/afterglow-pointer-*.bmp` with the committed ones. A change that touches only the tour's words moves the file. If it changed, run `python3 scripts/check-apps.py --measure FILE`, copy the file over the committed one and edit `sha256` and `bytes`.
5. Edit `commit` and `tar_sha256`, run `python3 scripts/check-apps.py --check`, and update the commit named in `docs/disc/README-AFTERGLOW.txt`.

## Licence

The program and its pictures are `Apache-2.0 OR MIT`. See [licences/README.md](licences/README.md).
