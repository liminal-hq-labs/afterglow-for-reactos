#!/usr/bin/env python3
# Tests that the theme engine places the caption buttons for the window's current size when it paints the frame (SHELL-137, SHELL-138).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
SOURCE = (REPO / "dll" / "win32" / "uxtheme" / "nonclient.c").read_text(encoding="utf-8", errors="replace")


def function(src, signature):
	"""The body of the function that starts with signature, up to the next function at column 0."""
	start = src.index(signature)
	end = re.compile(r"\n}\n").search(src, start)
	return src[start:end.end()]


class CaptionButtons(unittest.TestCase):
	def test_the_frame_paint_recomputes_the_buttons_first(self):
		body = function(SOURCE, "ThemeHandleNCPaint(HWND hWnd, HRGN hRgn)")
		init = body.index("ThemeInitDrawContext(&context, hWnd, hRgn);")
		recompute = body.index("ThemeCalculateCaptionButtonsPos(hWnd, context.theme);")
		paint = body.index("ThemePaintWindow(&context, &rcCurrent, TRUE);")
		self.assertLess(init, recompute)
		self.assertLess(recompute, paint)

	def test_every_themed_frame_paint_goes_through_the_handler(self):
		body = function(SOURCE, "ThemeWndProc(HWND hWnd, UINT Msg, WPARAM wParam, LPARAM lParam, WNDPROC DefWndProc)")
		self.assertEqual(body.count("ThemePaintWindow("), 0)
		self.assertIn("return ThemeHandleNCPaint(hWnd, (HRGN)wParam);", body)
		self.assertIn("ThemeHandleNCPaint(hWnd, (HRGN)1);", body)
		self.assertEqual(SOURCE.count("ThemePaintWindow(&context"), 1)


if __name__ == "__main__":
	unittest.main()
