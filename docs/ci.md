# CI

How `.github/workflows/ci.yml` decides what to run. Decisions are in [decisions.md](decisions.md) under the `CI` prefix.

## Triggers

- **Pull requests** whose base is `afterglow/**`. The types are `opened`, `synchronize`, `reopened` and `ready_for_review`. Label events are left out (CI-13). In a stack only the bottom pull request targets the trunk; the upper ones target the branch below them and still ran CI when this was observed (CI-2).
- **Pushes** to `afterglow/**`. A push to the default branch is the only run that can write the cache scope every pull request reads, so it warms the caches for the next pull request and checks the trunk after each merge (CI-5).
- **Manual dispatch.**
- No schedule.

## Concurrency

The group is `ci-<ref>`. A pull request's ref is its own merge ref, so a new push cancels that pull request's stale run and no other. Pushes queue instead of cancelling, so a trunk build is never cut off mid-save and a burst of merges ends in one build of the newest commit (CI-6).

## What runs

- **Always:** Markdown lint, Licence headers, Hero banner, Shell scripts, Workflows, Savers, Apps, Fonts and CI scripts. They start at once and do not wait for anything.
- **`Art`:** also checks the generated icon rows (`scripts/icon-rows.py --check`) that every icon slot has a row or a recorded reason (`scripts/check-icons.py --budget`), and the same for every bitmap and AVI resource (`scripts/check-bitmaps.py --budget`), after the unit tests and before the re-render.
- **`Changes`:** reads the pull request's changed files (the API listing, with the old path of a rename) and its labels, and sets `build` to `none`, `targets` or `full`. A push or a dispatch is always `full`; so is a file list the API may have truncated.
- **`Build i386 (gcc, Release)`:** runs when `build` is not `none`. Every build is a full build for now; the `targets` list is kept for a later partial build. It pulls the image named in `docker/rosbe/IMAGE` and fetches the optional files (Wine Gecko, WineVDM and the Droid font: `scripts/fetch-optional.py`, cached on the hash of `assets/afterglow/optional.toml`, CI-21), runs configure, build and `bootcd` in the image through `scripts/ci-build.sh` (CI-14), checks that `syssetup.dll` is at most 3 MiB (`scripts/check-size.py`, SETUP-56), and checks the four files are in the disc's cabinet (`scripts/check-optional-disc.py`). The ccache is keyed on the image's digest (CI-16). It uploads `bootcd.iso.xz` as an artefact of its own and `SHA256SUMS` with `BUILD-INFO.txt` as another (CI-15). To change the toolchain, merge a change under `docker/rosbe/`, wait for `RosBE image` to publish, and put the new `name@digest` line from its summary in `docker/rosbe/IMAGE`.
- **`Boot frames`:** runs when the build runs, after it (`needs` the build, the same `if:`), on a runner with KVM. It downloads `bootcd.iso.xz`, boots it headless with `scripts/qemu-shots.py` and checks the boot menu, the kernel logo, the LiveCD welcome page and the live desktop against `assets/afterglow/boot-frames.toml` (CI-26, CI-27, CI-29). See below.
- **`CI result`:** the one check a ruleset should require. It needs every other job and fails on any that is not a success, except a build that `Changes` rightly skipped (CI-7). A job skipped by its own `if:` counts as passing to GitHub, so without it a failed `Changes` would look green.

A new job must be added to `ci-result.needs`, and every job needs a step beyond checkout (CI-8); `scripts/tests/test_ci_gate.py` fails until both hold.

## Boot frames

`scripts/check-boot-frames.py run --iso bootcd.iso --out frames` boots the disc for about a minute, pressing Enter on the two LiveCD pages, and takes a frame whenever the screen changes. It then asks four questions of the frames, by content and not by time: a 720 x 400 frame with Afterglow's menu (the brown bar as wide as `(Afterglow)` makes the selected line, and the lines around it), a 640 x 480 frame with the logo and both copyright lines (ReactOS's on the left, Afterglow's right-aligned 22 px in), a 1024 x 768 frame with the LiveCD page (a dusk title bar 30 px high over the dialog grey, the banner's sun) and a 1024 x 768 frame of the desktop (the Dusk wallpaper's sun, the dark taskbar, the amber Start button, no dialog). No graphical frame may be more than 1% stock ReactOS blue, from the first desktop paint on, and the first 1024 x 768 frame with anything painted must be Dusk (at least 85% of its painted, non-black pixels), so a return of the colour flash at the switch to the desktop size fails the run (CI-29). The run takes a frame every 0.2 s so that second is sampled several times. A stage passes when any frame of its size passes all its checks, so a slow runner only needs more time, not different numbers.

The guest's clock is set to 15 June (`rtc` in the `[run]` table, QEMU's `-rtc base=`), because from 20 to 31 December the kernel shows the Christmas logo (BOOT-25) and the run would otherwise expect the plain one on the wrong dates (BOOT-26). Nothing here boots in the window: to check the hat on a disc, run `scripts/qemu-shots.py --rtc 2026-12-24T12:00:00` by hand.

The expectations are regions with colour ranges, counts and edges in `assets/afterglow/boot-frames.toml`, not whole-frame hashes. After a change that moves them on purpose, take the frames from the failed run's `boot-frames-<commit>` artefact (it is uploaded on a pass and on a failure), run `python3 scripts/check-boot-frames.py update --frames DIR` to see each old and new number, add `--write` to save them, and read the diff and the frames before committing. Changing the data file or the script makes the pull request a `full` build, so the check runs on its own change.

**KVM.** The job opens `/dev/kvm` to the runner user with a udev rule, prints `ls -l /dev/kvm; nproc; free -m`, and fails when the device is not writable, and `run` fails when QEMU did not use KVM: a TCG boot takes about ten minutes and flakes, and a check that did not run must not look like one that passed (CI-27). It does not fall back.

**What it cannot see.** Anything that is not a pixel in a sampled region: text is judged by the width of its line, not by its letters, so a typo does not show; animation, sound and the pointer shape; the second stage and the wizard (the disc is booted as a live system); a different resolution or locale; and a theme or wallpaper that changes the sampled regions by design (refresh them as above).

## What counts as touching the build

`scripts/ci-changes.py` holds the rules as a table, first match wins for a file, and a pull request takes the highest class.

| Class | Paths |
|---|---|
| `full` | Root `CMakeLists.txt`, root `*.cmake`, `configure.sh`, `configure.cmd`, `sdk/**`, `boot/bootdata/**`, `media/**`, `modules/CMakeLists.txt`, `dll/win32/dbghelp/**`, `scripts/ci-build.sh`, `scripts/fetch-optional.py`, `assets/afterglow/optional.toml`, `assets/afterglow/boot-frames.toml`, `scripts/check-boot-frames.py`, `docker/rosbe/IMAGE` |
| `full` | `*.spec` and `*.def` anywhere (importers relink) |
| `full` | `*.h`, `*.hpp`, `*.inc`, `*.idl`, `*.mc` and `*.rh` under an `include/` folder, or in a directory whose nearest `CMakeLists.txt` calls `add_subdirectory` |
| `none` | `modules/rostests/**`, `modules/wallpapers/**` (not built, AF-6; rosapps is built since REL-26, so its files fall to `targets`) |
| `none` | `docs/**`, `assets/**`, `docker/**`, `.github/**`, `scripts/**` (except the files named above), root `*.md`, licence and housekeeping files at the root |
| `targets` | Any other file: the module directory is the nearest ancestor that has a `CMakeLists.txt` (a file at the root, or with none found, is `full`) |

More than 8 module directories is `full`. Run `python3 scripts/ci-changes.py --files LIST --cmake-list LIST --parent-cmake-list LIST --explain` to see each file's rule; `LIST` is a file of paths, and `-` reads standard input.

## Forcing a full build

Apply the `full-build` label to the pull request, then re-run the workflow (`gh run rerun RUN_ID`). A run reads the label when it starts; a label change alone does not start one (CI-13). A push to `afterglow/**` and a manual dispatch always build.

## Decision ids

The `Decision ids` job runs the unit tests and `python3 scripts/check-ids.py`, then writes the table of every block to the job summary with `--print`.

- **One file per block** (CI-18). `docs/ids/PREFIX-first-last-owner.toml` holds one block: `prefix`, `first`, `last`, `owner`, `status` and `source`. `docs/ids/_rules.toml` holds the grandfathered ids and any accepted clash. A new reservation is a new file, so it cannot conflict with another branch's.
- **Reserving.** `scripts/next-id.sh PREFIX COUNT OWNER` takes the first id after the highest one in this tree, on any other local or remote-tracking branch (read from the object database, no fetch) or in `docs/decisions.md`. It prints the branches it counted. Run `git fetch` first, or a branch that is not on this machine yet is not seen. With no remote it counts only this tree.
- **Nothing generated is committed** (CI-20). `--print` shows the table and `--write PATH` saves it.
- **Converting an old branch.** After rebasing a branch that edited `docs/id-ranges.toml`, git reports it as deleted on one side: run `python3 scripts/check-ids.py migrate`, which writes the branch's blocks as files in `docs/ids` and removes the old file and `docs/id-ranges.md`. Then `git add docs/ids`, `git rm -f --ignore-unmatch docs/id-ranges.toml docs/id-ranges.md` and, if `docs/decisions.md` or `CHANGES-AFTERGLOW.md` also conflicted, keep both sides' rows and delete the conflict markers (the union rule only applies once this change is in the base, so the first rebase over it still conflicts there), then `git add` them and `git rebase --continue`. `migrate --old PATH` reads any copy of the old file and skips blocks already there.

## Ledgers that merge as unions

`.gitattributes` sets `merge=union` on `docs/decisions.md` and `CHANGES-AFTERGLOW.md` (CI-19). Both end in a table that every change appends to, and the union driver keeps both sides' added lines instead of conflicting. `scripts/tests/test_check_ids.py` merges two temporary branches that each append a row and checks both rows are kept, with no conflict marker and one table header.

Limits:

- Append rows at the end of the table. A row that both branches edit in the middle merges silently into both versions rather than conflicting, so read the merged table. `check-ids.py` fails on a decision id that appears twice; nothing catches a repeated `CHANGES-AFTERGLOW.md` row.
- Two branches that append a whole new section at the same place merge with both sections, in an order you may want to fix.
- `SPEC.md` stays manual: a conflict there carries meaning and should be resolved by reading it.

## What this does not catch

A change classified `none` never builds on its pull request. A mistake in `ci.yml` itself, for example, shows up on the push build after the merge. That is the price of skipping the build for workflow, script and documentation changes (CI-3).
