#!/usr/bin/env python3
# Tests that the theme engine draws all four sides of a WS_BORDER frame with positive rectangles (SHELL-85).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
SOURCE = (REPO / "dll" / "win32" / "uxtheme" / "nonclient.c").read_text(encoding="utf-8", errors="replace")


class PopupFrame(unittest.TestCase):
	def test_the_border_frame_has_no_negative_sized_patblt(self):
		start = SOURCE.index("/* Now the other bit of the frame */")
		block = SOURCE[start: SOURCE.index("static void ThemeDrawMenuBar", start)]
		self.assertEqual(len(re.findall(r"PatBlt\(", block)), 4)
		self.assertNotRegex(block, r"PatBlt\([^;]*,\s*-\w+")
		self.assertIn("prcCurrent->bottom - Height", block)
		self.assertIn("prcCurrent->right - Width", block)


if __name__ == "__main__":
	unittest.main()
