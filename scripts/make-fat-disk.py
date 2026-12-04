#!/usr/bin/env python3
# Builds a small raw disk image with an MBR partition and a FAT32 volume holding a folder's files, for `qemu-shots.py --disk`.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Usage: python3 scripts/make-fat-disk.py FOLDER OUT.img [--size-mb 64] [--label PORCH]

ReactOS does not mount a bare FAT image, it needs a partition table, so this writes an MBR with one FAT32 (LBA) partition that starts
at sector 2048, then formats it and copies FOLDER's contents into its root with mtools (`mformat`, `mcopy`; no root, no loop device).
The guest sees the files on the first partition, usually `C:` on the live disc. Run it again to rebuild: the output file is replaced."""

import argparse
import shutil
import struct
import subprocess
import sys
from pathlib import Path

SECTOR = 512
START_LBA = 2048
OFFSET = START_LBA * SECTOR


def mbr(total_sectors):
	"""A 512-byte master boot record: no boot code, one active FAT32 (LBA, type 0x0C) partition from sector 2048 to the end."""
	size = total_sectors - START_LBA
	entry = struct.pack("<B3sB3sII", 0x80, b"\xfe\xff\xff", 0x0C, b"\xfe\xff\xff", START_LBA, size)
	return bytes(446) + entry + bytes(48) + b"\x55\xaa"


def build(folder, out, size_mb=64, label="PORCH"):
	if size_mb < 40:
		raise SystemExit("make-fat-disk: FAT32 needs at least 40 MB")
	for tool in ("mformat", "mcopy"):
		if not shutil.which(tool):
			raise SystemExit(f"make-fat-disk: {tool} is not installed (the mtools package)")
	folder = Path(folder)
	if not folder.is_dir():
		raise SystemExit(f"make-fat-disk: {folder} is not a folder")
	out = Path(out)
	out.unlink(missing_ok=True)
	with out.open("wb") as handle:
		handle.truncate(size_mb * 1024 * 1024)
		handle.seek(0)
		handle.write(mbr(size_mb * 1024 * 1024 // SECTOR))
	image = f"{out}@@{OFFSET}"
	subprocess.run(["mformat", "-i", image, "-F", "-v", label[:11], "::"], check=True)
	items = sorted(str(item) for item in folder.iterdir())
	if items:
		subprocess.run(["mcopy", "-s", "-n", "-i", image, *items, "::"], check=True)
	return out


def main(argv=None):
	parser = argparse.ArgumentParser(description="Build a raw disk image with an MBR partition and a FAT32 volume from a folder.")
	parser.add_argument("folder", type=Path, help="the files to put in the root of the volume")
	parser.add_argument("out", type=Path, help="the image to write (replaced if it exists)")
	parser.add_argument("--size-mb", type=int, default=64, help="image size in MB (default 64, at least 40)")
	parser.add_argument("--label", default="PORCH", help="volume label (default PORCH)")
	args = parser.parse_args(argv)
	out = build(args.folder, args.out, args.size_mb, args.label)
	print(f"{out}: {args.size_mb} MB, partition at sector {START_LBA}, from {args.folder}")
	return 0


if __name__ == "__main__":
	sys.exit(main())
