# Deferred and parked work

Work we decided to do later or to hold for a test, each with the trigger that brings it back. Each row says why, what brings it back and where it is tracked. When an item ships or is dropped, delete its row in the same change. Behaviour that exists lives in [SPEC.md](../SPEC.md) and decisions in [decisions.md](decisions.md); this page is only for work that is waiting. Choices that say "no" are decisions, not deferrals; questions for the owner and things never seen in a frame live in the planboard and the QA guide.

## Waiting on the ReactOS project

| Item | Why it waits | What brings it back | Tracked in |
| --- | --- | --- | --- |
| NT6 compatibility (Vista-level APIs, `api-ms-win` DLLs, the UCRT) | The line stays on ReactOS 0.4.16, which is NT 5.2. Upstream has landed groundwork (the first NT6 syscall pull request, reactos/reactos#9184 on 1 July 2026, and a draft to retarget to NT6.0, #9598), but no release carries it. About 1,424 commits on upstream `master` (as of 2 December 2026) are not in 0.4.16. Firefox 115 cannot run; Firefox 52 ESR does | A ReactOS release that includes the NT6 work. Nothing here changes before then, because we do not track `master` | SPEC non-goals; Fork plan survey in the owner's notes |
| Rebase onto the next ReactOS release | No 0.4.17 or 0.5 plan exists yet. The hot spots to rebase by hand are user32 list boxes (the Wine 11.11 sync), explorer and browseui (Quick Launch), shell32 icons, `freetype.c` and msgina branding (the `ROSBRAND` library) | A release tag. Then each commit rebases on its own, one area per commit | SPEC, "Branches" |

## Held on purpose

| Item | Why it waits | What brings it back | Tracked in |
| --- | --- | --- | --- |
| Frame-buffer write-combining | On hold: VirtualBox showed no visible gain in the owner's side-by-side. The QEMU/KVM gain (69 ms to 0.4 ms for a 1024 × 768 copy) is unconfirmed outside the builder's setup. Open risks: SMP, Intel hosts, real hardware, and other drivers that ask for write-combining. Follow-ups not done: `StretchDIBits` at 1:1 builds a frame-sized temporary (71 ms), read-modify-write ROPs such as `PATINVERT` read the screen per pixel, and window drag (about 55 ms a step) did not get faster. The other miniports (`vmx_svga`, `vga`) and amd64's write-combine macro are untouched | A Proxmox (QEMU/KVM) test that shows a gain, then a look at the follow-ups by measurement | PR #122 |
| Reproducible disc | A one-day probe, `WP-REL-repro-probe`, to see whether the build string can carry the date and the disc come out byte for byte the same. Not started | The owner schedules the probe | Old project item RL-89 |

## Not built yet

| Item | Why it waits | What brings it back | Tracked in |
| --- | --- | --- | --- |
| Real dark interiors | Dark is chrome only today: title bars, taskbar, desktop, selection and console. An optional "Dark interiors" switch is plan option A, about 26 to 36 hours, with two small ReactOS fixes (wizard header text colour in comctl32 `propsheet.c`, disabled-menu colour in ntuser `menu.c`) | The owner asks for it. The Appearance carousel idea rides with it | Fork plan, `plan-dark-windows.md` |
| Remix Builder | Its own repository, with its own session. The fork supplies the switches it writes (`HideIcons`, `OfferAddons`, `AFTERGLOW_*`). Which of the discs a remix starts from is open, and the `[typography]` and Porchlight switch settings are proposals | The owner picks the starting disc | `liminal-hq-labs/remix-builder` |

## Smaller items

| Item | Why it waits | What brings it back | Tracked in |
| --- | --- | --- | --- |
| Porchlight Wine CI job as a required check | New, so not gating | A few green merges | `afterglow-porchlight` |
| `smoke-wine.sh` palette-swatch click check in the savers repository | Fails for the other six savers, on its main branch too | A fix in the savers repository | `afterglow-savers` |
