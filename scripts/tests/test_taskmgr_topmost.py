#!/usr/bin/env python3
# Tests that Task Manager applies its always on top setting when its window is shown and active (SHELL-147).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
SOURCE = (REPO / "base" / "applications" / "taskmgr" / "taskmgr.c").read_text(encoding="utf-8", errors="replace")


class TaskManagerTopmost(unittest.TestCase):
	def test_the_setting_is_applied_when_the_window_is_shown(self):
		# The window is created hidden, and a topmost request made while it is hidden (or while it is being shown)
		# does not stick, so the menu item was checked while the window sat in the normal band
		start = SOURCE.index("case WM_ACTIVATE:")
		body = SOURCE[start:SOURCE.index("break;", start)]
		self.assertIn("TaskManagerSettings.AlwaysOnTop ? HWND_TOPMOST : HWND_NOTOPMOST", body)


if __name__ == "__main__":
	unittest.main()
