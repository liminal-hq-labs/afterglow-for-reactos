#!/usr/bin/env python3
# Tests that setting a window region does not change the window's place in the z-order (SHELL-151, SHELL-152).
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


class SetWindowRgnZOrder(unittest.TestCase):
	def setUp(self):
		self.body = function(SOURCE, "NtUserSetWindowRgn(\n")

	def test_the_frame_change_keeps_the_z_order(self):
		# HWND_TOP without SWP_NOZORDER raised the window, so a style switch (every themed window sets its
		# region) reversed the stacking order and left the dialog that applied it behind the others
		flags = re.search(r"INT flags = \((.*?)\);", self.body).group(1)
		self.assertIn("SWP_NOZORDER", flags)
		self.assertIn("SWP_NOACTIVATE", flags)
		self.assertIn("SWP_FRAMECHANGED", flags)


if __name__ == "__main__":
	unittest.main()
