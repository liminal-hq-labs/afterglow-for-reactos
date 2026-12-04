#!/usr/bin/env python3
# Tests that the twenty wallpapers are all committed, all installed by media/wallpapers/CMakeLists.txt, and that the default exists.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FOLDER = REPO / "media" / "wallpapers"
PALETTES = ("Dusk", "Ember", "Aurora", "Graphite", "Indigo")
VARIANTS = ("", " Light", " Stepped", " Light Stepped")


class WallpaperTests(unittest.TestCase):
	def test_all_twenty_are_committed_with_the_names_people_see(self):
		names = {f"{palette}{variant}.bmp" for palette in PALETTES for variant in VARIANTS}
		self.assertEqual(len(names), 20)
		self.assertEqual({p.name for p in FOLDER.glob("*.bmp")}, names)

	def test_the_cmake_list_installs_every_one_as_a_single_quoted_item(self):
		text = (FOLDER / "CMakeLists.txt").read_text(encoding="utf-8")
		code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
		for palette in PALETTES:
			self.assertIn(palette, code)
		self.assertIn('add_cd_file(FILE "${CMAKE_CURRENT_SOURCE_DIR}/${_palette}${_variant}.bmp"', code)
		for variant in VARIANTS:
			self.assertIn(f'"{variant}"', code)

	def test_the_default_wallpaper_exists(self):
		inf = (REPO / "boot" / "bootdata" / "hivedef.inf").read_text(encoding="utf-8", errors="replace")
		match = re.search(r'"Wallpaper",0x00000002,"%SystemRoot%\\Web\\Wallpaper\\([^"]+)"', inf)
		self.assertIsNotNone(match)
		self.assertTrue((FOLDER / match.group(1)).is_file(), match.group(1))


if __name__ == "__main__":
	unittest.main()
