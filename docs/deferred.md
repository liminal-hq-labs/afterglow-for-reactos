# Deferred and parked work

Everything decided to wait, left out on purpose or held for a test, in one list. Each row says why, what brings it back and where it is tracked. When an item ships or is dropped, delete its row in the same change. Behaviour that exists lives in [SPEC.md](../SPEC.md) and decisions in [decisions.md](decisions.md); this page is only for what is not done.

## Waiting on the ReactOS project

| Item | Why it waits | What brings it back | Tracked in |
| --- | --- | --- | --- |
| NT6 compatibility (Vista-level APIs, `api-ms-win` DLLs, the UCRT) | The line stays on ReactOS 0.4.16, which is NT 5.2. Upstream has landed groundwork (the first NT6 syscall pull request, reactos/reactos#9184 on 1 July 2026, and a draft to retarget to NT6.0, #9598), but no release carries it. About 1,424 commits on upstream `master` (as of 2 December 2026) are not in 0.4.16. Firefox 115 cannot run; Firefox 52 ESR does | A ReactOS release that includes the NT6 work. Nothing here changes before then, because we do not track `master` | SPEC non-goals; Fork plan survey in the owner's notes |
| Rebase onto the next ReactOS release | No 0.4.17 or 0.5 plan exists yet. The hot spots to rebase by hand are user32 list boxes (the Wine 11.11 sync), explorer and browseui (Quick Launch), shell32 icons, `freetype.c` and msgina branding (the `ROSBRAND` library) | A release tag. Then each commit rebases on its own, one area per commit | SPEC, "Branches" |

## Held on purpose

| Item | Why it waits | What brings it back | Tracked in |
| --- | --- | --- | --- |
| Frame-buffer write-combining | On hold: VirtualBox showed no visible gain in the owner's side-by-side. The QEMU/KVM gain (69 ms to 0.4 ms for a 1024 × 768 copy) is unconfirmed outside the builder's setup. Open risks: SMP, Intel hosts, real hardware, and other drivers that ask for write-combining. Follow-ups not done: `StretchDIBits` at 1:1 builds a frame-sized temporary (71 ms), read-modify-write ROPs such as `PATINVERT` read the screen per pixel, and window drag (about 55 ms a step) did not get faster. The other miniports (`vmx_svga`, `vga`) and amd64's write-combine macro are untouched | A Proxmox (QEMU/KVM) test that shows a gain, then a look at the follow-ups by measurement | PR #122 |
| Regional flag icons | Kept unused: a flag says one country and the default locale is en-CA | The owner changes the choice | ART-31, PR #123 |
| VirtualBox adapter-ID spike (binding `PCI\VEN_80EE&DEV_BEEF` to `bochsmp`) | Optional. The VirtualBox Guest Additions video driver causes serious trouble with ReactOS, and the default VirtualBox VGA driver works mostly well | The owner asks for it | Fork plan, spike notes |
| v86 graphics adapter work | Left as is: v86 is only the Try ReactOS demo in Quill | The demo becomes more than a demo | Fork plan, `survey-v86-graphics.md` |
| Reproducible disc | A one-day probe, `WP-REL-repro-probe`, to see whether the build string can carry the date and the disc come out byte for byte the same. Not started | The owner schedules the probe | Old project item RL-89 |

## Not built yet

| Item | Why it waits | What brings it back | Tracked in |
| --- | --- | --- | --- |
| Real dark interiors | Dark is chrome only today: title bars, taskbar, desktop, selection and console. An optional "Dark interiors" switch is plan option A, about 26 to 36 hours, with two small ReactOS fixes (wizard header text colour in comctl32 `propsheet.c`, disabled-menu colour in ntuser `menu.c`) | The owner asks for it. The Appearance carousel idea rides with it | Fork plan, `plan-dark-windows.md` |
| Remix Builder | Its own repository, with its own session. The fork supplies the switches it writes (`HideIcons`, `OfferAddons`, `AFTERGLOW_*`). Which of the discs a remix starts from is open, and the `[typography]` and Porchlight switch settings are proposals | The owner picks the starting disc | `liminal-hq-labs/remix-builder` |
| Afterglow games (FreeCell, Reversi) | An idea only: ReactOS does not ship them | The owner picks it up | None |

## Upstreaming candidates

These fixes are upstream ReactOS bugs, found here. The owner decides whether and when they go to the ReactOS project; no pull request against `reactos/reactos` is opened from this repository.

| Item | Why it waits | What brings it back | Tracked in |
| --- | --- | --- | --- |
| `HideIcons` and `NoDesktop` hide the desktop icons (`CDefView` honours `FWF_NOICONS`; the desktop reads both settings) | Fixed here (#125, SHELL-135). Not offered upstream | The owner asks for a pull request | PR #125 |
| Caption buttons redrawn at the window's new size (uxtheme) | Fixed here (#127, SHELL-137) | The owner asks | PR #127 |
| Restore-frame copy region cropped to the new client area (`co_WinPosSetWindowPos`) | Fixed here (#128, SHELL-139) | The owner asks | PR #128 |
| Cross-process visible region update for a cache DC in use (`GDIOBJ_LockObjectEx`) | Fixed here (#129, SHELL-141). The evidence is limited: the race was reproduced only with a test-only build | The owner asks, and a better reproduction if upstream wants one | PR #129 |

## Never looked at in a frame

These are built or changed but have not been seen on screen, so none is claimed as checked. The QA guide has the steps.

- The Christmas logo on the shutdown screens, and the hibernate strip.
- Setup's text-mode Screen Debug page with the server header (only the Live page was captured), and the workstation text-mode header with `/SOS`.
- The `screenfetch` and `winfetch` shims, and Afterfetch's `--json`, `--logo` and colour modes.
- The Paint font toolbar, the Media Player pause button, the Sound Recorder enabled buttons and the Explorer 16 px strip.
- The logon saver has been measured only in QEMU, not in VirtualBox, on Intel hosts or on real hardware.

## Smaller items

| Item | Why it waits | What brings it back | Tracked in |
| --- | --- | --- | --- |
| About box: the rule line spans only the text column | Stock ReactOS layout; polish only | The owner asks | None |
| Solitaire has no winnable-deals guarantee | A plain shuffle with Draw Three as the default. An idea only: a solver study, or a "winning deals" option | The owner picks it up | None |
| Porchlight's icon on the near-black plate at 16 px in the Start menu | It sits on Liminal HQ's plate, not the Afterglow dusk plate, as seen in a frame at 4x (judged by eye) | The owner decides whether it should match | Diary folder 53, `25b` |
| Porchlight Wine CI job as a required check | New, so not gating | A few green merges | `afterglow-porchlight` |
| `smoke-wine.sh` palette-swatch click check in the savers repository | Fails for the other six savers, on its main branch too | A fix in the savers repository | `afterglow-savers` |
| Porchlight's theme-swatch click | A builder is fixing it | The builder's pull request | `afterglow-porchlight` |
| The warning icon overlapping its text on Computer Name | A builder has an open pull request | It merges, with before and after frames | PR #130 |
| Quill saver (`AGQUILL.SCR`) | Deliberately not shipped (owner, 5 December 2026) | The owner changes the choice | PR #97 |
| New Hardware device INF | Skipped by the owner | The owner asks | None |
| The chosen palette in `.DEFAULT` | Deliberately not set there, so a new user starts from the build default | A decision that it should be | SPEC, "Settings and defaults" |
| Welcome tour switch name (`AFTERGLOW_PORCHLIGHT`, not `AFTERGLOW_WELCOME`) | The owner has not answered. The default taken is `AFTERGLOW_PORCHLIGHT` | The owner answers; swap the name in `SPEC.md` and the build files | SHELL-122 |
| Porchlight social preview image, and organisation-wide community files | Owner tasks | The owner uploads the image and decides on the files | `afterglow-porchlight` |
| Old caches `~/.cache/reactos` (3.5 GB) and `~/.cache/reactos-liminal` (6.8 GB) | Left alone because nobody asked for them to go | The owner says to clear them | None |
| Branches pushed without a pull request: `docs/sharper-pointer-previews` (themes) and `proto/logon-v2-concepts` (savers) | Pushed so the work is kept, not ready for review | The owner asks for a pull request | `afterglow-themes`, `afterglow-savers` |
