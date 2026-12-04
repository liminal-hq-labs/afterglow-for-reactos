# Evidence frames

How to look at a CI-built ISO without a window. Decisions are CI-10 to CI-12 in [decisions.md](decisions.md).

## Get the ISO

Download the build's artefact with `gh` (the run id is in the pull request's checks, or `gh run list --branch BRANCH`):

```sh
export GH_REPO=liminal-hq-labs/afterglow-for-reactos
gh run download RUN_ID --name NAME --dir /tmp/iso   # `gh run view RUN_ID` lists the artefact names
```

Put the download in its own empty directory; it is about 330 MB.

## Capture

```sh
python3 scripts/qemu-shots.py --iso /tmp/iso/bootcd.iso --out frames \
	--at 3,10,20,40,60,85 --change 3000 --until 90
```

- `--at` takes a frame at each time (seconds after launch). `--change PIXELS` also takes one whenever the screen differs from the last saved frame by more than that many pixels, which catches the boot menu, the splash animation, Setup and the desktop.
- `--keys '10:ret,40:ret'` sends keys at those times (`ctrl+alt+delete` chords with `+`). Names are QEMU qcodes.
- `--until` is how long to run (default: the last time given, plus a second). `--timeout` caps wall time and fails past it (default 300 s), `--vmem-mb` caps QEMU's address space (default 6144), `--disk PATH` attaches a raw disk.
- The run takes the shared lock `~/.cache/reactos-liminal/qemu.lock` without waiting, and says so if another QEMU run holds it. It stops only its own QEMU, on errors and Ctrl-C too.
- `frames/` gets PNGs and `manifest.json` (times, sizes, SHA-256 of each frame and of its pixels, whether KVM was used). Exit codes: 0 done, 1 timeout or a crashed QEMU, 2 bad arguments or lock held.

On the stock fork ISO with KVM, the menu appears about 2 s in, the splash at 5 s, and the LiveCD welcome page at about 17 s.

## Compare a region

```sh
python3 scripts/qemu-shots.py --compare render.png --frame frames/frame-004-t005.2-change.png \
	--region 220,90,200,240 --max-diff 50
```

Prints how many pixels of the region differ and exits 1 when that is above `--max-diff`. A pixel differs when any channel is further than `--tolerance` (default 0) apart. Reading a PNG needs Pillow (`scripts/requirements-art.txt`); PPM needs nothing.

## Keep the frames

Frames are evidence, not source: do not commit them. Copy the useful ones with `manifest.json` to `~/Documents/Liminal HQ/Afterglow/Fork plan/Evidence/<name>/` with a `README.md` that says what each frame shows and what it does not verify. Only one QEMU runs at a time on the machine.
