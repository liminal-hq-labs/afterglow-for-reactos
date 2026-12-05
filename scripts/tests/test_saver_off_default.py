#!/usr/bin/env python3
# Tests that the logon saver stays in .DEFAULT and a new profile's hive is cleared of it (SHELL-130).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent


class SaverOffDefault(unittest.TestCase):
	def test_inf_selects_the_saver_for_default_only(self):
		inf = (REPO / "media/inf/syssetup.inf").read_text(encoding="utf-8", errors="replace")
		section = re.search(r"\[LogonScreenSaverReg\]\n(.*?)\n\n", inf, re.S)
		self.assertIsNotNone(section)
		self.assertIn("AGLOGON.SCR", section.group(1))
		hive = (REPO / "boot/bootdata/hivedef.inf").read_text(encoding="utf-8", errors="replace")
		self.assertNotIn("SCRNSAVE.EXE", hive)

	def test_create_user_hive_clears_the_copied_saver(self):
		src = (REPO / "dll/win32/userenv/registry.c").read_text(encoding="utf-8", errors="replace")
		body = src[src.index("CreateUserHive(LPCWSTR"):]
		copy = body.index("CopyKey(hUserKey")
		clear = body.index("ClearInheritedScreenSaver(hUserKey)")
		self.assertLess(copy, clear)
		helper = src[src.index("ClearInheritedScreenSaver(HKEY"):src.index("CreateUserHive(LPCWSTR")]
		self.assertIn('RegDeleteValueW(hDesktopKey, L"SCRNSAVE.EXE")', helper)
		self.assertIn('L"ScreenSaveActive"', helper)


if __name__ == "__main__":
	unittest.main()
