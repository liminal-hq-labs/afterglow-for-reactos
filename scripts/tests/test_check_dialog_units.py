#!/usr/bin/env python3
# Tests for scripts/check-dialog-units.py: the committed UI fonts give Tahoma's dialog units, and a wider or taller font is refused.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests`. Needs fontTools; without it the tests are skipped (the `Fonts` CI job has it)."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
spec = importlib.util.spec_from_file_location("check_dialog_units", ROOT / "scripts" / "check-dialog-units.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

try:
	from fontTools.ttLib import TTFont
except ImportError:
	TTFont = None

UI = [ROOT / "media" / "fonts" / name for name in ("aglui.ttf", "agluisb.ttf", "agluib.ttf")]


@unittest.skipIf(TTFont is None, "fontTools is not installed")
class DialogUnitTests(unittest.TestCase):
	def test_tahoma_is_six_by_thirteen_at_eight_point(self):
		_, unit, height = tool.measure(tool.TAHOMA, 11)
		self.assertEqual((unit, height), (6, 13))

	def test_the_committed_ui_fonts_give_tahomas_units(self):
		problems, _ = tool.check(UI, tool.TAHOMA, 11, 5)
		self.assertEqual(problems, [])
		self.assertEqual(tool.main([]), 0)

	def test_the_regular_face_is_within_three_percent_of_tahomas_width(self):
		width, _, _ = tool.measure(UI[0], 11)
		reference, _, _ = tool.measure(tool.TAHOMA, 11)
		self.assertLess(abs(width / reference - 1), 0.03)

	def _variant(self, tmp, scale_advances=1.0, extra_height=0):
		font = TTFont(UI[0])
		hmtx = font["hmtx"]
		for name in font.getGlyphOrder():
			advance, lsb = hmtx[name]
			hmtx[name] = (round(advance * scale_advances), lsb)
		font["OS/2"].usWinDescent += extra_height
		path = Path(tmp) / "variant.ttf"
		font.save(path)
		return [path] + UI[1:]

	def test_a_font_that_is_a_tenth_wider_is_refused_for_its_unit_and_its_width(self):
		with tempfile.TemporaryDirectory() as tmp:
			problems, _ = tool.check(self._variant(tmp, scale_advances=1.1), tool.TAHOMA, 11, 5)
		self.assertEqual(len(problems), 2)
		self.assertIn("horizontal dialog unit is 7", problems[0])
		self.assertIn("a-zA-Z", problems[1])

	def test_a_width_near_a_flip_is_refused_although_the_unit_is_still_six(self):
		with tempfile.TemporaryDirectory() as tmp:
			problems, _ = tool.check(self._variant(tmp, scale_advances=1.07), tool.TAHOMA, 11, 5)
		self.assertEqual(len(problems), 1)
		self.assertIn("limit is 5%", problems[0])

	def test_a_taller_line_is_refused(self):
		with tempfile.TemporaryDirectory() as tmp:
			problems, _ = tool.check(self._variant(tmp, extra_height=100), tool.TAHOMA, 11, 5)
		self.assertEqual(len(problems), 1)
		self.assertIn("text line is 14 px high", problems[0])


if __name__ == "__main__":
	unittest.main()
