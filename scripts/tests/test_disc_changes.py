#!/usr/bin/env python3
# Tests the form of the disc document docs/disc/AFTERGLOW-CHANGES.txt and that the build puts it on the disc (REL-29).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
DOC = REPO / "docs" / "disc" / "AFTERGLOW-CHANGES.txt"


class DiscChangesTests(unittest.TestCase):
	def test_plain_ascii_with_crlf_and_short(self):
		data = DOC.read_bytes()
		self.assertTrue(all(b < 128 for b in data), "not ASCII")
		self.assertNotIn(b"\n", data.replace(b"\r\n", b""), "a bare LF")
		lines = data.decode("ascii").split("\r\n")
		self.assertLess(len(lines), 130)
		self.assertLessEqual(max(len(line) for line in lines), 78)

	def test_says_what_it_must(self):
		text = DOC.read_text(encoding="ascii")
		for words in (
			"UNOFFICIAL", "ReactOS Team", "CREDITS", "CHANGES-AFTERGLOW.md", "Afterglow additions (C) 2026 Liminal HQ",
			"English (Canada)", "24 hours", "1024 x 768", "rosapps", "screen savers",
		):
			self.assertIn(words, text)

	def test_installed_beside_the_readme_and_named_in_it(self):
		cmake = (REPO / "boot" / "bootdata" / "CMakeLists.txt").read_text(encoding="utf-8")
		for destination in ("DESTINATION root NO_CAB FOR bootcd", "DESTINATION reactos FOR bootcd livecd"):
			self.assertIn("docs/disc/AFTERGLOW-CHANGES.txt " + destination, cmake)
		self.assertIn("AFTERGLOW-CHANGES.txt", (REPO / "docs" / "disc" / "README-AFTERGLOW.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
	unittest.main()
