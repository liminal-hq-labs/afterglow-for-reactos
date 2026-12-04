#!/usr/bin/env python3
# Installs a CI ISO into a blank disk image in headless QEMU by driving text-mode Setup and the graphical wizard with key presses.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Usage: python3 scripts/qemu-install.py --iso bootcd.iso --disk installed.img --out frames [--size-gb 4] [--fresh]

Three runs of `qemu-shots.py`, each a stage of the recipe in docs/evidence.md:

  1 text    boots the CD, picks "Setup (Text Mode)", accepts the defaults (one partition, FAT quick format, MBR and VBR boot loader,
            `\\ReactOS`), copies the files and restarts; the guest's restart ends the run, which is how this stage succeeds
  2 wizard  boots the new disk and walks the graphical wizard with Alt+N, ending when the finish page restarts the machine
  3 desktop boots the installed system and takes frames of the first desktop

A disk that was installed from another ISO proves nothing about this one, so the SHA-256 of the ISO is kept beside the disk in
`DISK.install.json` with the stages done. The same ISO and disk resume or do nothing (an installed disk is reported and left alone);
another ISO, or a disk with no record, is refused unless `--fresh` deletes the disk and starts again. Frames go to `OUT/NN-stage/`.
`--time-scale F` multiplies every key and frame time (tests use a small one); `--cap SECONDS` stops before a stage that would start
past the wall-clock cap."""

import argparse
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("qemu_shots", HERE / "qemu-shots.py")
shots = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shots)

TEXT_KEYS = "1.2:up,4:ret,14:ret,18:ret,22:ret,27:ret,34:ret,38:ret,42:ret,46:ret,56:ret,66:ret,76:ret"
WIZARD_KEYS = "45:alt+n,50:alt+n,55:alt+n,60:alt+n,65:alt+n,70:alt+n,76:alt+n,82:alt+n,88:alt+n,94:alt+n,100:alt+n"

# name, boot, keys, --at, --until, --timeout, whether the guest's own restart ends the run
STAGES = [
	("text", "cd", TEXT_KEYS, "30,60,76", 300, 400, True),
	("wizard", "disk", WIZARD_KEYS, "40,70,100,125", 150, 400, True),
	("desktop", "disk", "", "60,90", 100, 300, False),
]


def sha256(path):
	digest = hashlib.sha256()
	with open(path, "rb") as handle:
		for block in iter(lambda: handle.read(1 << 20), b""):
			digest.update(block)
	return digest.hexdigest()


def scale_keys(script, factor):
	if factor == 1 or not script:
		return script
	return ",".join(f"{round(float(when) * factor, 3)}:{key}" for when, key in (item.split(":", 1) for item in script.split(",")))


def scale_list(text, factor):
	return ",".join(str(round(float(item) * factor, 3)) for item in text.split(","))


def record_path(disk):
	return Path(str(disk) + ".install.json")


def prepare(args, iso_sum):
	"""Decides what to do with the disk: returns the list of stages already done, or raises ShotsError."""
	disk, record = args.disk, record_path(args.disk)
	if args.fresh:
		disk.unlink(missing_ok=True)
		record.unlink(missing_ok=True)
	if disk.exists():
		if not record.exists():
			raise shots.ShotsError(f"{disk} exists and has no install record; use --fresh to delete it and start again")
		data = json.loads(record.read_text())
		if data.get("iso_sha256") != iso_sum:
			raise shots.ShotsError(
				f"{disk} was installed from another ISO ({str(data.get('iso_sha256'))[:12]}, this one is {iso_sum[:12]}); "
				"a disk from an older disc proves nothing, use --fresh")
		return list(data.get("stages_done", []))
	disk.parent.mkdir(parents=True, exist_ok=True)
	with disk.open("wb") as handle:
		handle.truncate(args.size_gb * 1024 ** 3)
	record.write_text(json.dumps({"iso_sha256": iso_sum, "stages_done": []}, indent=1) + "\n")
	return []


def run_stage(args, number, stage, iso):
	name, boot, keys, at, until, timeout, restart_ends = stage
	out = args.out / f"{number:02d}-{name}"
	argv = ["--disk", str(args.disk), "--boot", boot, "--out", str(out), "--at", scale_list(at, args.time_scale),
		"--until", str(round(until * args.time_scale, 3)), "--timeout", str(round(timeout * max(args.time_scale, 1.0), 3))]
	if boot == "cd":
		argv += ["--iso", str(iso)]
	if keys:
		argv += ["--keys", scale_keys(keys, args.time_scale)]
	argv += args.passthrough
	code = shots.main(argv)
	manifest = json.loads((out / "manifest.json").read_text()) if (out / "manifest.json").exists() else {}
	status = str(manifest.get("status", ""))
	# the guest restarting by itself is how the text stage and the wizard end; QEMU then "exits early" with code 0
	ended_by_restart = restart_ends and status.startswith("error: QEMU exited early (code 0)")
	return code == 0 or ended_by_restart, status


def main(argv=None):
	parser = argparse.ArgumentParser(description="Install a CI ISO into a disk image by driving Setup with key presses.")
	parser.add_argument("--iso", type=Path, required=True)
	parser.add_argument("--disk", type=Path, required=True, help="the disk image to install into (made if absent)")
	parser.add_argument("--out", type=Path, default=Path("install-frames"))
	parser.add_argument("--size-gb", type=int, default=4, help="size of a new sparse disk (default 4)")
	parser.add_argument("--fresh", action="store_true", help="delete the disk and its record and install from the start")
	parser.add_argument("--cap", type=float, default=3600, help="wall-clock seconds after which no new stage starts (default 3600)")
	parser.add_argument("--time-scale", type=float, default=1.0, help="multiply every key and frame time (default 1)")
	args, args.passthrough = parser.parse_known_args(argv)
	try:
		if not args.iso.is_file():
			raise shots.ShotsError(f"no such ISO: {args.iso}")
		iso_sum = sha256(args.iso)
		done = prepare(args, iso_sum)
		start = time.monotonic()
		for number, stage in enumerate(STAGES, 1):
			name = stage[0]
			if name in done:
				print(f"stage {number} {name}: already done")
				continue
			if time.monotonic() - start > args.cap:
				raise shots.ShotsError(f"the {args.cap:.0f} s cap is spent before stage {number} {name}; run again to resume")
			print(f"stage {number} {name}")
			ok, status = run_stage(args, number, stage, args.iso)
			if not ok:
				raise shots.ShotsError(f"stage {number} {name} failed ({status}); frames are in {args.out}")
			done.append(name)
			record_path(args.disk).write_text(json.dumps({"iso_sha256": iso_sum, "stages_done": done}, indent=1) + "\n")
		print(f"installed: {args.disk} (ISO {iso_sum[:12]}), frames in {args.out}")
		return 0
	except shots.ShotsError as err:
		print(f"error: {err}", file=sys.stderr)
		return shots.EXIT_USAGE


if __name__ == "__main__":
	sys.exit(main())
