#!/usr/bin/env python3
# Tests that SetWindowPos copies a resized window's old pixels into its new client area only, so its new frame is repainted (SHELL-139, SHELL-140).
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


class RestoreFrame(unittest.TestCase):
	def setUp(self):
		self.body = function(SOURCE, "co_WinPosSetWindowPos(\n")

	def test_the_resize_copy_is_cropped_to_the_new_client_area(self):
		body = self.body
		old_client = body.index("RgnType = IntGdiCombineRgn(CopyRgn, VisAfter, VisBeforeJustClient, RGN_AND);")
		offset = body.index("RECTL_vOffsetRect(&ClientRect, -NewWindowRect.left, -NewWindowRect.top);", old_client)
		crop = body.index("RgnType = IntGdiCombineRgn(CopyRgn, CopyRgn, ClientRgn, RGN_AND);", offset)
		self.assertIn("RECTL ClientRect = NewClientRect;", body[old_client:offset])
		# The crop happens before the bits are copied and before the dirty region is worked out from CopyRgn
		self.assertLess(crop, body.index("NtGdiBitBlt( Dc,"))
		self.assertLess(crop, body.index("RgnType = IntGdiCombineRgn(DirtyRgn, VisAfter, CopyRgn, RGN_DIFF);"))

	def test_the_client_region_is_freed(self):
		body = self.body
		crop = body.index("RgnType = IntGdiCombineRgn(CopyRgn, CopyRgn, ClientRgn, RGN_AND);")
		self.assertIn("REGION_Delete(ClientRgn);", body[crop:crop + 200])


if __name__ == "__main__":
	unittest.main()
