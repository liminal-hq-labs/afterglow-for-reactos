#!/usr/bin/env python3
# Tests that the build turns rosapps on and keeps its eight screen savers out (REL-26, REL-27).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent


class RosappsTests(unittest.TestCase):
	def test_ci_build_enables_rosapps(self):
		text = (REPO / "scripts" / "ci-build.sh").read_text(encoding="utf-8")
		self.assertIn("-DENABLE_ROSAPPS=1", text)

	def test_rosapps_savers_are_not_built(self):
		text = (REPO / "modules" / "rosapps" / "applications" / "CMakeLists.txt").read_text(encoding="utf-8")
		code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
		self.assertNotIn("screensavers", code)

	def test_nothing_else_installs_the_rosapps_savers(self):
		savers = sorted(p.name for p in (REPO / "modules" / "rosapps" / "applications" / "screensavers").iterdir() if p.is_dir())
		self.assertTrue(savers)
		for path in (REPO / "modules" / "rosapps" / "rosapps_shortcuts.inf", REPO / "boot" / "bootdata" / "packages" / "reactos.dff.in"):
			text = path.read_text(encoding="utf-8", errors="replace")
			for name in savers:
				self.assertIsNone(re.search(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"\.scr", text, re.I), f"{path.name} names {name}.scr")


if __name__ == "__main__":
	unittest.main()
