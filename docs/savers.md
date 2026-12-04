# Built programs from other Liminal HQ repositories

The Afterglow logon screen saver, `AGLOGON.SCR`, is written and built in [liminal-hq-labs/afterglow-savers](https://github.com/liminal-hq-labs/afterglow-savers). This tree commits the built file, as it does rendered art, so the ReactOS build needs no Rust and no network (SHELL-21). Decisions are in [decisions.md](decisions.md) under `SHELL-21` to `SHELL-27`.

## What is committed

- `base/applications/screensavers/aglogon/AGLOGON.SCR`: the file, an i586 Windows program with no ReactOS code in it.
- `base/applications/screensavers/aglogon/CMakeLists.txt`: one `add_cd_file` line that puts it in `reactos/system32` on the boot CD (in `reactos.cab`) and on the live CD. `base/applications/screensavers/CMakeLists.txt` has the `add_subdirectory(aglogon)`.
- `assets/afterglow/savers.toml`: the manifest. `[source]` holds the saver repository, the pinned `commit`, the SHA-256 of that commit's uncompressed tar (`tar_sha256`), the build `script` and the Rust `toolchain`. Each `[[file]]` holds the `name` the build writes, `to` (where it is committed), `sha256`, `bytes` and the two licences.

## The check

`python3 scripts/check-savers.py --check` needs Python 3.11 or later and nothing else. It exits 0 when every listed file exists with the recorded size and SHA-256 and is named by the `CMakeLists.txt` beside it, 1 on a difference and 2 on a manifest or usage failure. CI's `Savers` job runs it with the unit tests in `scripts/tests/test_check_savers.py`. It does not rebuild the file. `--measure FILE` prints the `sha256` and `bytes` lines for a new file.

## Updating the pin

The pin starts as the head of an open pull request in the saver repository, which is not merged by this repository. After the owner merges it, move the pin to the merge commit (SHELL-27):

1. Get the full commit id: `gh api repos/liminal-hq-labs/afterglow-savers/commits/main --jq .sha`.
2. Get its tar hash the way the art sync does: download `https://codeload.github.com/liminal-hq-labs/afterglow-savers/tar.gz/COMMIT`, gunzip it, and take the SHA-256 of the uncompressed tar. `curl -sL URL | gunzip | sha256sum` does it. (`scripts/sync-art.py --pin` reads the art manifest's repository, so it is not used here.)
3. Extract the tar into an empty folder and run `scripts/build-scr.sh OUT_DIR` there with the toolchain the manifest names (`rustup toolchain install 1.98.0 --component rust-src,llvm-tools`).
4. Compare `OUT_DIR/AGLOGON.SCR` with the committed file. The build is byte-identical in any folder, so a merge that changes nothing in the saver leaves `sha256` unchanged. If it changed, run `python3 scripts/check-savers.py --measure OUT_DIR/AGLOGON.SCR`, copy the file over the committed one and edit `sha256` and `bytes`.
5. Edit `commit` and `tar_sha256`, run `python3 scripts/check-savers.py --check`, and update the commit named in `docs/disc/README-AFTERGLOW.txt`.

## Licence

The program is `Apache-2.0 OR MIT`. See SHELL-24 and [licences/README.md](licences/README.md).
