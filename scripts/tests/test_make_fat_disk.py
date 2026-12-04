#!/usr/bin/env python3
# Tests for scripts/make-fat-disk.py: the partition table and, where mtools is installed, the files inside the volume.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests`."""

import importlib.util
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "make-fat-disk.py"
spec = importlib.util.spec_from_file_location("make_fat_disk", SCRIPT)
disk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(disk)


class MbrTests(unittest.TestCase):
	def test_one_active_fat32_lba_partition_from_sector_2048(self):
		sector = disk.mbr(131072)
		self.assertEqual(len(sector), 512)
		self.assertEqual(sector[510:], b"\x55\xaa")
		active, _, kind, _, start, size = struct.unpack("<B3sB3sII", sector[446:462])
		self.assertEqual((active, kind, start, size), (0x80, 0x0C, 2048, 131072 - 2048))
		self.assertEqual(sector[462:510], bytes(48), "no other partitions")


@unittest.skipUnless(shutil.which("mformat") and shutil.which("mcopy") and shutil.which("mdir"), "mtools is not installed")
class ImageTests(unittest.TestCase):
	def test_the_files_are_inside_the_partition_and_a_rebuild_replaces_the_image(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			(root / "src" / "sub").mkdir(parents=True)
			(root / "src" / "AGPORCH.EXE").write_bytes(b"MZ")
			(root / "src" / "sub" / "a.ani").write_bytes(b"RIFF")
			image = root / "d.img"
			disk.build(root / "src", image, 40)
			self.assertEqual(image.stat().st_size, 40 * 1024 * 1024)
			self.assertEqual(image.read_bytes()[510:512], b"\x55\xaa")
			spec_ = f"{image}@@{disk.OFFSET}"
			listing = subprocess.run(["mdir", "-i", spec_, "-/", "::"], capture_output=True, text=True, check=True).stdout
			self.assertIn("AGPORCH", listing)
			self.assertIn("a", listing.lower())
			(root / "src" / "AGPORCH.EXE").unlink()
			disk.build(root / "src", image, 40)
			again = subprocess.run(["mdir", "-i", spec_, "::"], capture_output=True, text=True, check=True).stdout
			self.assertNotIn("AGPORCH", again)

	def test_bad_input_is_refused(self):
		with tempfile.TemporaryDirectory() as tmp:
			with self.assertRaises(SystemExit):
				disk.build(Path(tmp) / "none", Path(tmp) / "d.img", 40)
			with self.assertRaises(SystemExit):
				disk.build(tmp, Path(tmp) / "d.img", 8)


if __name__ == "__main__":
	unittest.main()
