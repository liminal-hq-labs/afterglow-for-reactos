#!/usr/bin/env python3
# Tests for scripts/frame-tools.py: crop, zoom, diff and strip on small synthetic frames.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (needs Pillow, as sync-art does)."""

import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

try:
	from PIL import Image
except ImportError:  # the art job installs Pillow; a bare machine skips these
	Image = None

SCRIPT = Path(__file__).resolve().parent.parent / "frame-tools.py"


def load_tool():
	spec = importlib.util.spec_from_file_location("frame_tools", SCRIPT)
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


@unittest.skipIf(Image is None, "Pillow is not installed")
class FrameToolTests(unittest.TestCase):
	def setUp(self):
		self.tmp = tempfile.TemporaryDirectory()
		self.addCleanup(self.tmp.cleanup)
		self.root = Path(self.tmp.name)
		self.tool = load_tool()
		base = Image.new("RGB", (20, 10), (10, 20, 30))
		base.save(self.root / "a.png")
		changed = base.copy()
		changed.putpixel((5, 2), (10, 20, 200))
		changed.putpixel((8, 6), (255, 20, 30))
		changed.save(self.root / "b.png")

	def path(self, name):
		return str(self.root / name)

	def test_crop_and_zoom_keep_square_pixels(self):
		self.assertEqual(self.tool.main(["crop", self.path("b.png"), self.path("c.png"), "4,1,6,4"]), 0)
		cropped = Image.open(self.path("c.png"))
		self.assertEqual(cropped.size, (6, 4))
		self.assertEqual(cropped.getpixel((1, 1)), (10, 20, 200))
		self.assertEqual(self.tool.main(["zoom", self.path("b.png"), self.path("z.png"), "3", "--region", "4,1,6,4"]), 0)
		zoomed = Image.open(self.path("z.png"))
		self.assertEqual(zoomed.size, (18, 12))
		self.assertEqual({zoomed.getpixel((x, y)) for x in (3, 4, 5) for y in (3, 4, 5)}, {(10, 20, 200)})

	def test_diff_counts_and_boxes_the_changed_pixels(self):
		out = io.StringIO()
		with redirect_stdout(out):
			code = self.tool.main(["diff", self.path("a.png"), self.path("b.png"), "--out", self.path("m.png")])
		self.assertEqual(code, 1)
		self.assertEqual(out.getvalue().strip(), "2 pixels differ, box 5,2,4,5")
		self.assertTrue(Path(self.path("m.png")).is_file())
		with redirect_stdout(io.StringIO()) as quiet:
			self.assertEqual(self.tool.main(["diff", self.path("a.png"), self.path("b.png"), "--region", "0,0,4,10"]), 0)
		self.assertIn("0 pixels differ, box none", quiet.getvalue())
		with redirect_stdout(io.StringIO()) as tolerant:
			self.assertEqual(self.tool.main(["diff", self.path("a.png"), self.path("b.png"), "--tolerance", "200"]), 1)
		self.assertIn("1 pixels differ", tolerant.getvalue())

	def test_strip_takes_every_kth_frame_and_wraps(self):
		for index in range(5):
			Image.new("RGB", (20, 10), (index * 40, 0, 0)).save(self.path(f"f{index}.png"))
		frames = [self.path(f"f{index}.png") for index in range(5)]
		self.assertEqual(self.tool.main(["strip", self.path("s.png"), *frames, "--every", "2", "--columns", "2", "--width", "10"]), 0)
		sheet = Image.open(self.path("s.png"))
		self.assertEqual(sheet.size, (20, 10))  # frames 0, 2, 4 at 10x5 in two columns: 2 rows of 5
		self.assertEqual((sheet.getpixel((0, 0)), sheet.getpixel((10, 0)), sheet.getpixel((0, 5))), ((0, 0, 0), (80, 0, 0), (160, 0, 0)))

	def test_bad_regions_are_refused(self):
		for bad in (["crop", self.path("a.png"), self.path("x.png"), "0,0,99,5"], ["crop", self.path("a.png"), self.path("x.png"), "1,2"],
				["zoom", self.path("a.png"), self.path("x.png"), "0"]):
			with self.assertRaises(SystemExit):
				self.tool.main(bad)


if __name__ == "__main__":
	unittest.main()
