#!/usr/bin/env python3
# Tests that a frame change does not copy the old frame, so a menu bar that gained or lost an item is repainted (SHELL-145, SHELL-146).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
SOURCE = (REPO / "win32ss" / "user" / "ntuser" / "winpos.c").read_text(encoding="utf-8", errors="replace")


def function(src, signature):
	"""The body of the function that starts with signature, up to the next function at column 0."""
	start = src.index(signature)
	end = re.compile(r"\n}\n").search(src, start)
	return src[start:end.end()]


class MenuBarFrame(unittest.TestCase):
	def setUp(self):
		self.body = function(SOURCE, "co_WinPosSetWindowPos(\n")

	def test_a_frame_change_does_not_copy_the_old_frame(self):
		# With no change of size, the copy used to be the whole window, frame included, so a frame that
		# changed (a menu bar that lost an item) was copied onto itself and never repainted
		whole = self.body.index("RgnType = IntGdiCombineRgn(CopyRgn, VisAfter, VisBefore, RGN_AND);")
		condition = self.body[self.body.rindex("if (", 0, whole):whole]
		self.assertIn("SWP_NOSIZE", condition)
		self.assertIn("SWP_NOCLIENTSIZE", condition)
		self.assertIn("!(WinPos.flags & SWP_FRAMECHANGED)", condition)

	def test_the_client_only_copy_follows(self):
		whole = self.body.index("RgnType = IntGdiCombineRgn(CopyRgn, VisAfter, VisBefore, RGN_AND);")
		client = self.body.index("RgnType = IntGdiCombineRgn(CopyRgn, VisAfter, VisBeforeJustClient, RGN_AND);", whole)
		self.assertIn("else if (VisBeforeJustClient != NULL)", self.body[whole:client])


if __name__ == "__main__":
	unittest.main()
