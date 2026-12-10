# Evidence frames

How to look at a CI-built ISO without a window. Decisions are CI-10 to CI-12 in [decisions.md](decisions.md).

## Get the ISO

The build uploads the disc as one xz-compressed file, `bootcd.iso.xz`, and the sums and build info as a second artefact (CI-15). The disc is uploaded unzipped (`archive: false`), and `gh run download` fails on it with "error extracting zip archive: zip: not a valid zip file". Fetch it with `gh api`, which returns the file as it is. The run id is in the pull request's checks, or `gh run list --branch BRANCH`:

```sh
export GH_REPO=liminal-hq-labs/afterglow-for-reactos
mkdir /tmp/iso && cd /tmp/iso     # an empty directory of your own
gh api repos/$GH_REPO/actions/runs/RUN_ID/artifacts --jq '.artifacts[]|"\(.id) \(.name)"'   # the artefact ids and names
gh api repos/$GH_REPO/actions/artifacts/ARTIFACT_ID/zip > bootcd.iso.xz   # the id of `bootcd.iso.xz`
xz -t bootcd.iso.xz               # a valid file prints nothing
gh run download RUN_ID --name afterglow-bootcd-info-COMMIT   # the sums and build info are a normal zipped artefact
xz -d bootcd.iso.xz               # makes bootcd.iso and removes the .xz; use `xz -dk` to keep both
sha256sum -c SHA256SUMS --ignore-missing
```

`--ignore-missing` checks whichever of the two files is there, so run the sum check before `xz -d` (for the `.xz`) and again after (for the disc). The download is about 105 MB, and the disc about 330 MB once decompressed.

## Capture

```sh
python3 scripts/qemu-shots.py --iso /tmp/iso/bootcd.iso --out frames \
	--at 3,10,20,40,60,85 --change 3000 --until 90
```

- `--at` takes a frame at each time (seconds after launch). `--change PIXELS` also takes one whenever the screen differs from the last saved frame by more than that many pixels, which catches the boot menu, the splash animation, Setup and the desktop.
- `--keys '10:ret,40:ret'` sends keys at those times (`ctrl+alt+delete` chords with `+`). Names are QEMU qcodes.
- `--mouse '30:click@400,300;35:move@10,10'` sends pointer actions (`move`, `click`, `rightclick`, `dblclick`) at those times, with X and Y in pixels of the screen as the last frame shows it. The default PS/2 mouse is walked from the top left corner in small relative steps, and `--pointer abs` uses a USB tablet instead. It is for the pages a keyboard cannot reach, such as the Appearance page's theme list in the second-stage wizard.
- `--rtc DATETIME` sets the guest clock at power on (QEMU's `-rtc base=`), e.g. `--rtc 2026-12-24T12:00:00` for the Christmas logo, which shows from 20 to 31 December by the guest's clock, and `--rtc 2026-12-19T12:00:00` for the plain one. Without it the guest takes the host's clock.
- `--until` is how long to run (default: the last time given, plus a second). `--timeout` caps wall time and fails past it (default 300 s), `--vmem-mb` caps QEMU's address space (default 6144), `--disk PATH` attaches a raw disk (first IDE disk).
- `--boot disk` boots the `--disk` image instead of the CD (`--iso` is then optional and stays attached, so the disc can still be read). The default is `--boot cd`. A multi-stage run (text-mode Setup, then the second stage and the wizard from the installed disk) is one run per stage, because the guest restarts and the tool ends when it does.
- `--pointer abs` was tried once on the live disc (the USB tablet is added, a click at the Next button of a window): the guest did not move its pointer and the click did nothing, so the default `rel` is the mode that works on ReactOS 0.4.16. Keep `abs` for guests with a USB HID driver.
- The run takes one of two lock slots (`~/.cache/reactos-liminal/qemu.lock`, then `qemu.lock.2`) without waiting, and says so if both are held (CI-30; `--slots 1` or `AFTERGLOW_QEMU_SLOTS=1` goes back to one at a time). It stops only its own QEMU, on errors and Ctrl-C too.
- `frames/` gets PNGs and `manifest.json` (times, sizes, SHA-256 of each frame and of its pixels, whether KVM was used). Exit codes: 0 done, 1 timeout or a crashed QEMU, 2 bad arguments or lock held.

On the stock fork ISO with KVM, the menu appears about 2 s in, the splash at 5 s, and the LiveCD welcome page at about 17 s.

## A disk with files on it

```sh
python3 scripts/make-fat-disk.py folder-of-files disk.img          # 64 MB, MBR partition at sector 2048, FAT32, label PORCH
python3 scripts/qemu-shots.py --iso /tmp/iso/bootcd.iso --disk disk.img --out frames --keys '...' --at ...
```

ReactOS does not mount a bare FAT image, it needs a partition table, so `make-fat-disk.py` writes an MBR with one FAT32 (LBA) partition and copies the folder's files into the volume with mtools (`mformat`, `mcopy`; no root). The files appear on the first fixed partition, `C:` on the live disc. Programs started from the Run box (`Win+R`, `meta_l+r`) can be typed with `shift+semicolon` for `:`, `backslash` and `dot`; a capital letter needs `shift+LETTER`. Rebuild by running it again.

## Install a disc

```sh
python3 scripts/qemu-install.py --iso /tmp/iso/bootcd.iso --disk ~/.cache/afterglow-qa/installed.img --out install-frames
```

Three runs of the capture tool: text-mode Setup from the CD (it picks "Setup (Text Mode)" and takes the defaults, about 80 s, and ends when the guest restarts), the graphical wizard from the new disk with Alt+N (about two minutes, ends at the finish page's restart) and the first desktop (frames at 60 and 90 s). Frames go to `install-frames/01-text`, `02-wizard` and `03-desktop`. The key times are the ones the first full install used (generous: each page was up within a few seconds), so it may need a slower host's `--time-scale 1.5`; `--cap SECONDS` stops before a stage that would start past the cap, and extra arguments (`--qemu`, `--lock`, `--memory`) go to `qemu-shots.py`.

The ISO's SHA-256 is kept in `DISK.install.json` with the stages done. Run it again with the same disc and the same disk and finished stages are skipped (resume after a failed stage); a different disc, or a disk with no record, is refused, because an install from an older disc proves nothing about this one. `--fresh` deletes the disk and starts again. Not covered: the Optional Components dialog's answer, which Alt+N only dismisses. The Appearance page is covered by [the next section](#the-appearance-page).

## The Appearance page

The gallery is reachable by keyboard, so the wizard stage reaches it with keys alone. Run only the text stage of `qemu-install.py` (`--cap 1` stops before the wizard), keep a copy of the disk for each run, then drive the wizard from the disk with `qemu-shots.py`:

```sh
python3 scripts/qemu-install.py --iso bootcd.iso --disk base.img --out install --cap 1     # stage 1 only: it ends with "the 1 s cap is spent", which is expected
cp --sparse=always base.img run.img
NAV=45:alt+n,50:alt+n,55:alt+n,60:alt+n,65:alt+n,70:alt+n,76:alt+n                          # seven Alt+N reach Appearance, six stop on Date and Time
python3 scripts/qemu-shots.py --disk run.img --boot disk --out frames \
	--keys "$NAV,86:alt+p,90:right,94:down,98:left,102:home,106:left,110:alt+l,114:alt+p,118:end,122:right,126:up,130:alt+d" \
	--at 82,85,88,92,96,100,104,108,112,116,120,124,128,132,136 --until 138
python3 scripts/qemu-shots.py --disk run2.img --boot disk --out frames-mouse --keys "$NAV,100:tab,104:shift+tab" \
	--mouse "88:click@629,323;94:click@710,410" --at 82,86,92,98,102,106 --until 108
```

- **The disk is the installed system.** The wizard runs `syssetup.dll` from the disk the text stage wrote, so a new disc needs a new `base.img` (`--fresh`); a disk from an older disc shows the older page.
- **Keys.** `alt+p` focuses the grid (it is also the first tab stop, so it already has focus on arrival), the arrow keys move (Left and Right by one, Up and Down by a row), `home` and `end` go to Dusk and Classic and nothing wraps, `alt+l` and `alt+d` pick the mode and move focus to that radio button, so send `alt+p` again before more arrow keys. The page takes about 80 s to arrive, and the timing moves with host load: look at the first frame before reading the others.
- **Mouse.** At 1024 x 768 the thumbnails' centres are x 549, 629 and 710, y 323 (first row) and 410 (second row).
- **Proof that the grid moved.** `python3 scripts/frame-tools.py diff before.png after.png --region 510,285,240,200` after a Right key shows a box round the two thumbnails and names that changed.
- **Applying.** The choice is applied once, on Next: a run that picks Ember Light and presses Alt+N to the end of the wizard, then the desktop stage, shows the first desktop in Ember Light.

## Look at frames

```sh
python3 scripts/frame-tools.py crop frame.png title.png 190,150,300,40
python3 scripts/frame-tools.py zoom frame.png icons-6x.png 6 --region 78,744,100,20     # nearest neighbour, pixels stay square
python3 scripts/frame-tools.py diff before.png after.png --region 0,0,1024,768 --tolerance 4 --out marked.png
python3 scripts/frame-tools.py strip strip.png frames/frame-*.png --every 3 --width 320 --columns 4
```

`diff` prints the number of differing pixels and the box around them (`x,y,w,h`) and exits 1 when any differ. `strip` lays out every K-th frame in a contact sheet. They need Pillow (`scripts/requirements-art.txt`); the unit tests skip without it.

## Measure text in the guest

`scripts/guest/textclip.c` is a small Win32 program that prints, for Tahoma and Afterglow UI at 8 pt, each glyph's advance (`GetCharWidth32`), its ABC widths and the ink columns it really covers (drawn into a DIB and scanned, relative to the pen), then the same for strings drawn with `TextOut` and with `ExtTextOut` clipped to a wide rectangle, and for the items of a `LISTBOX` (ink right edge against the text extent). Build it with `i686-w64-mingw32-gcc -mwindows scripts/guest/textclip.c -o textclip.exe -lgdi32 -luser32`, put it on a disk with `make-fat-disk.py`, start it from the Run box as `c:\textclip.exe`. A glyph whose ink right edge is at or past its advance is marked `OVER`. The optional command-line argument is the list box's face (default Afterglow UI).

## Check the common Save As dialog

`scripts/guest/saveas.c` opens `GetSaveFileNameA` with the 76-byte structure and a hook, types a name, presses Save and shows what it read back. Build it with `i686-w64-mingw32-gcc -s -mwindows scripts/guest/saveas.c -o saveas.exe -lcomdlg32` (`-s` is needed: RosBE otherwise adds a section ReactOS will not load), copy it onto an installed system (the live disc's My Documents is read-only) and run it. `W=7` and `ok=1` is right; `W=0`, `ok=0` is SHELL-153.

## Check for the dead code elimination fault

`scripts/check-dce.py` looks for the GCC 8.4 fault of SHELL-155. Take the compile command of the source from the build (`ninja -v`), replace `-c` with `-S`, add `-fdump-tree-dse1-uid -fdump-tree-cddce1-uid -fdump-tree-sccp-uid -fdump-tree-cddce2-uid -fdump-tree-dse3-uid -fdump-tree-cddce3-uid -dumpbase DIR/u`, and run it once per pair: `python3 scripts/check-dce.py DIR/u.*t.sccp DIR/u.*t.cddce2` (likewise `dse1` with `cddce1` and `dse3` with `cddce3`). On `message.c` at `-O2` the `sccp` pair reports three branches of `IntCallWindowProcW`; at `-O1` nothing. A report is a place to read in the dumps, not proof.

## Compare a region

```sh
python3 scripts/qemu-shots.py --compare render.png --frame frames/frame-004-t005.2-change.png \
	--region 220,90,200,240 --max-diff 50
```

Prints how many pixels of the region differ and exits 1 when that is above `--max-diff`. A pixel differs when any channel is further than `--tolerance` (default 0) apart. Reading a PNG needs Pillow (`scripts/requirements-art.txt`); PPM needs nothing.

## Keep the frames

Frames are evidence, not source: do not commit them. Copy the useful ones with `manifest.json` to `~/Documents/Liminal HQ/Afterglow/Fork plan/Evidence/<name>/` with a `README.md` that says what each frame shows and what it does not verify. Only one QEMU runs at a time on the machine.
