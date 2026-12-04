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
- `--until` is how long to run (default: the last time given, plus a second). `--timeout` caps wall time and fails past it (default 300 s), `--vmem-mb` caps QEMU's address space (default 6144), `--disk PATH` attaches a raw disk (first IDE disk).
- `--boot disk` boots the `--disk` image instead of the CD (`--iso` is then optional and stays attached, so the disc can still be read). The default is `--boot cd`. A multi-stage run (text-mode Setup, then the second stage and the wizard from the installed disk) is one run per stage, because the guest restarts and the tool ends when it does.
- `--pointer abs` was tried once on the live disc (the USB tablet is added, a click at the Next button of a window): the guest did not move its pointer and the click did nothing, so the default `rel` is the mode that works on ReactOS 0.4.16. Keep `abs` for guests with a USB HID driver.
- The run takes the shared lock `~/.cache/reactos-liminal/qemu.lock` without waiting, and says so if another QEMU run holds it. It stops only its own QEMU, on errors and Ctrl-C too.
- `frames/` gets PNGs and `manifest.json` (times, sizes, SHA-256 of each frame and of its pixels, whether KVM was used). Exit codes: 0 done, 1 timeout or a crashed QEMU, 2 bad arguments or lock held.

On the stock fork ISO with KVM, the menu appears about 2 s in, the splash at 5 s, and the LiveCD welcome page at about 17 s.

## A disk with files on it

```sh
python3 scripts/make-fat-disk.py folder-of-files disk.img          # 64 MB, MBR partition at sector 2048, FAT32, label PORCH
python3 scripts/qemu-shots.py --iso /tmp/iso/bootcd.iso --disk disk.img --out frames --keys '...' --at ...
```

ReactOS does not mount a bare FAT image, it needs a partition table, so `make-fat-disk.py` writes an MBR with one FAT32 (LBA) partition and copies the folder's files into the volume with mtools (`mformat`, `mcopy`; no root). The files appear on the first fixed partition, `C:` on the live disc. Programs started from the Run box (`Win+R`, `meta_l+r`) can be typed with `shift+semicolon` for `:`, `backslash` and `dot`; a capital letter needs `shift+LETTER`. Rebuild by running it again.

## Compare a region

```sh
python3 scripts/qemu-shots.py --compare render.png --frame frames/frame-004-t005.2-change.png \
	--region 220,90,200,240 --max-diff 50
```

Prints how many pixels of the region differ and exits 1 when that is above `--max-diff`. A pixel differs when any channel is further than `--tolerance` (default 0) apart. Reading a PNG needs Pillow (`scripts/requirements-art.txt`); PPM needs nothing.

## Keep the frames

Frames are evidence, not source: do not commit them. Copy the useful ones with `manifest.json` to `~/Documents/Liminal HQ/Afterglow/Fork plan/Evidence/<name>/` with a `README.md` that says what each frame shows and what it does not verify. Only one QEMU runs at a time on the machine.
