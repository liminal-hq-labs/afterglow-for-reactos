#!/usr/bin/env python3
# Tests that the Afterglow Outline and Large pointer schemes in hivesft.inf name only files that are committed and installed, in the order
# Mouse Properties reads them, and that the default scheme is left alone (ART-26, SHELL-69, SHELL-70).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
HIVE = (REPO / "boot" / "bootdata" / "hivesft.inf").read_text(encoding="utf-8", errors="replace")
# Mouse Properties' order (dll/cpl/main/mouse.c g_CursorData): the NWPen slot is empty.
ORDER = ["arrow", "help", "working", "busy", "cross", "ibeam", None, "no", "size-ns", "size-we", "size-nwse", "size-nesw", "move", "up", "hand"]


def scheme(title):
	match = re.search(r'Control Panel\\Cursors\\Schemes","' + re.escape(title) + r'",0x00020000,"""(.*)"""', HIVE)
	assert match, title
	return match.group(1).split(",")


class PointerSchemes(unittest.TestCase):
	def test_each_scheme_names_fifteen_files_in_order_and_they_exist(self):
		for title, key in (("Afterglow Outline", "outline"), ("Afterglow Large", "large")):
			fields = scheme(title)
			self.assertEqual(len(fields), 16)  # fifteen entries and the trailing comma
			self.assertEqual(fields[-1], "")
			for field, name in zip(fields, ORDER):
				if name is None:
					self.assertEqual(field, "")
					continue
				self.assertRegex(field, r"^%SystemRoot%\\Cursors\\afterglow-" + key + "-" + name + r"\.(cur|ani)$")
				self.assertTrue((REPO / "media" / "cursors" / field.split("\\")[-1]).is_file(), field)

	def test_animated_pointers_are_the_busy_and_working_ani_files(self):
		for title in ("Afterglow Outline", "Afterglow Large"):
			fields = scheme(title)
			self.assertTrue(fields[2].endswith("-working.ani"))
			self.assertTrue(fields[3].endswith("-busy.ani"))

	def test_every_committed_pointer_is_installed(self):
		cmake = (REPO / "media" / "cursors" / "CMakeLists.txt").read_text(encoding="utf-8")
		for path in sorted((REPO / "media" / "cursors").glob("afterglow-*")):
			match = re.match(r"afterglow-(outline|large)-(.+)\.(cur|ani)$", path.name)
			self.assertIsNotNone(match, path.name)
			self.assertIn(match.group(2), cmake, path.name)
		self.assertEqual(len(list((REPO / "media" / "cursors").glob("afterglow-*"))), 28)

	def test_the_default_scheme_is_untouched(self):
		self.assertIn('"Afterglow Default",0x00020000,""",,,,,,,,,,,,,"""', HIVE)
		self.assertNotIn('"Afterglow",0x00020000', HIVE)


if __name__ == "__main__":
	unittest.main()
