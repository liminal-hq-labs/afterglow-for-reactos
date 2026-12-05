#!/usr/bin/env python3
# Tests for the ten Afterglow theme files in media/themes/Afterglow: every name they use exists in the tree.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only).

A typo in a .theme file's style path, colour scheme or wallpaper would otherwise show up only in an install: the colour
scheme silently falls back to the style's first one and a missing wallpaper is a blank desktop.
"""

import configparser
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
THEMES = ROOT / "media" / "themes" / "Afterglow"
WALLPAPERS = ROOT / "media" / "wallpapers"
PALETTES = ["dusk", "ember", "aurora", "graphite", "indigo"]
STYLE = THEMES / "afterglow.msstyles"


def read_theme(path):
	parser = configparser.ConfigParser(interpolation=None, strict=True, comment_prefixes=(";",), inline_comment_prefixes=None)
	parser.optionxform = str
	parser.read_string(path.read_text(encoding="ascii"))
	return parser


class ThemeFileTests(unittest.TestCase):
	def setUp(self):
		self.files = sorted(THEMES.glob("*.theme"))

	def test_there_are_ten_themes_two_for_each_palette(self):
		expected = sorted(f"{p}{suffix}.theme" for p in PALETTES for suffix in ("", "-light"))
		self.assertEqual([f.name for f in self.files], sorted(expected))

	def test_line_ends_are_crlf(self):
		for path in self.files:
			data = path.read_bytes()
			self.assertEqual(data.count(b"\n"), data.count(b"\r\n"), path.name)

	def test_every_theme_names_a_style_that_is_here(self):
		for path in self.files:
			style = read_theme(path)["VisualStyles"]["Path"]
			self.assertTrue(style.lower().startswith("%windir%\\resources\\themes\\afterglow\\"), path.name)
			self.assertTrue((THEMES / style.rsplit("\\", 1)[1]).exists(), f"{path.name}: {style}")

	def test_every_colour_scheme_is_in_the_style(self):
		style = STYLE.read_bytes()
		for path in self.files:
			colour = read_theme(path)["VisualStyles"]["ColorStyle"]
			self.assertIn(colour.encode("utf-16-le") + b"\0\0", style, f"{path.name}: {colour}")

	def test_the_colour_scheme_matches_the_file_name(self):
		for path in self.files:
			colour = read_theme(path)["VisualStyles"]["ColorStyle"]
			self.assertEqual(colour.lower().replace(" ", "-") + ".theme", path.name)

	def test_every_wallpaper_is_installed(self):
		cmake = (WALLPAPERS / "CMakeLists.txt").read_text(encoding="utf-8")
		for path in self.files:
			wallpaper = read_theme(path)["Control Panel\\Desktop"]["Wallpaper"]
			self.assertTrue(wallpaper.lower().startswith("%systemroot%\\web\\wallpaper\\"), path.name)
			name = wallpaper.rsplit("\\", 1)[1]
			self.assertTrue((WALLPAPERS / name).exists(), f"{path.name}: {name}")
			palette = name.split(" ")[0].split(".")[0]
			self.assertIn(palette, cmake)

	def test_every_theme_is_installed_by_cmake(self):
		cmake = (THEMES / "CMakeLists.txt").read_text(encoding="utf-8")
		self.assertRegex(cmake, r"foreach\(_palette " + " ".join(PALETTES) + r"\)")
		self.assertIn("${_palette}.theme", cmake)
		self.assertIn("${_palette}-light.theme", cmake)

	def test_the_size_is_one_the_style_has(self):
		for path in self.files:
			self.assertEqual(read_theme(path)["VisualStyles"]["Size"], "Normal")


def bitmap_header(path):
	"""(width, height, planes, bits) of a BMP file."""
	data = path.read_bytes()
	return (int.from_bytes(data[18:22], "little"), abs(int.from_bytes(data[22:26], "little", signed=True)), int.from_bytes(data[26:28], "little"), int.from_bytes(data[28:30], "little"))


class PreviewTests(unittest.TestCase):
	"""The gallery's pictures: a 220 x 199 one and a 72 x 65 thumbnail for each palette and mode, and the same two for Classic."""

	SYSSETUP = ROOT / "dll" / "win32" / "syssetup"

	def stems(self):
		return [f"{p}{suffix}" for p in PALETTES for suffix in ("", "light")] + ["classic"]

	def test_every_picture_is_a_resource_and_a_24_bit_bitmap_of_its_size(self):
		rc = (self.SYSSETUP / "syssetup.rc").read_text(encoding="utf-8")
		header = (self.SYSSETUP / "resource.h").read_text(encoding="utf-8")
		ids = []
		for stem in self.stems():
			for prefix, size in (("thm", (220, 199)), ("tn", (72, 65))):
				name = f"{prefix}{stem}"
				match = re.search(rf'^(IDB_\w+) BITMAP "resources/{name}\.bmp"$', rc, re.M)
				self.assertIsNotNone(match, name)
				ids.append(int(re.search(rf"#define {match.group(1)}\s+(\d+)", header).group(1)))
				width, height, planes, bits = bitmap_header(self.SYSSETUP / "resources" / f"{name}.bmp")
				self.assertEqual((width, height, planes, bits), (*size, 1, 24), name)
		self.assertEqual(len(set(ids)), 22)

	def test_the_pictures_the_table_names_fit_the_budget(self):
		"""SETUP-56: the large and small pictures together stay under 1.7 MB."""
		total = sum((self.SYSSETUP / "resources" / f"{prefix}{stem}.bmp").stat().st_size for stem in self.stems() for prefix in ("thm", "tn"))
		self.assertLessEqual(total, 1_700_000)


class PickerTests(unittest.TestCase):
	"""The Themes[] table of Setup's Appearance page names files and resources that exist."""

	def setUp(self):
		self.wizard = (ROOT / "dll" / "win32" / "syssetup" / "wizard.c").read_text(encoding="utf-8")
		self.rc = (ROOT / "dll" / "win32" / "syssetup" / "lang" / "en-US.rc").read_text(encoding="utf-8")

	def test_every_theme_file_in_the_table_exists(self):
		files = re.findall(r'L"themes\\\\afterglow\\\\([\w-]+\.theme)"', self.wizard)
		self.assertEqual(sorted(files), sorted(f.name for f in THEMES.glob("*.theme")))

	def test_the_palettes_come_in_the_owners_order_and_classic_is_last(self):
		names = re.findall(r"^    \{ (IDS_\w+), \{$", self.wizard, re.M)
		self.assertEqual(names, ["IDS_DUSK", "IDS_EMBER", "IDS_AURORA", "IDS_GRAPHITE", "IDS_INDIGO", "IDS_CLASSIC"])
		self.assertRegex(self.wizard, r"\{ IDS_CLASSIC, \{\n\s+\{ MAKEINTRESOURCE\(IDB_CLASSIC\), NULL, MAKEINTRESOURCE\(IDB_CLASSICTN\) \},\n\s+\{ NULL, NULL, NULL \} \} \},")

	def test_every_name_is_a_string_in_every_language(self):
		for path in (ROOT / "dll" / "win32" / "syssetup" / "lang").glob("*.rc"):
			text = path.read_text(encoding="utf-8-sig")
			for name in ["Dusk", "Ember", "Aurora", "Graphite", "Indigo"]:
				self.assertIn(f'IDS_{name.upper()} "{name}"', text, path.name)
			for control in ["IDC_THEMEGALLERY", "IDC_THEMEDARK", "IDC_THEMELIGHT", "IDC_THEMEPREVIEW", "IDC_THEMENAME", "IDC_THEMEMODELABEL"]:
				self.assertIn(control, text, path.name)
			self.assertNotIn("IDC_THEMELIST", text, path.name)
			self.assertNotIn("IDC_THEMEMODEGROUP", text, path.name)
			self.assertIn('"SetupThemeGallery"', text, path.name)

	def test_the_gallerys_class_name_is_the_one_wizard_c_registers(self):
		self.assertIn('wc.lpszClassName = L"SetupThemeGallery";', self.wizard)

	def test_every_picture_of_every_variant_has_a_thumbnail(self):
		"""Each row of the table names a large picture and a thumbnail, and a variant with no theme file has neither."""
		rows = re.findall(r"\{ MAKEINTRESOURCE\((IDB_\w+)\), (?:L\"[^\"]+\"|NULL), MAKEINTRESOURCE\((IDB_\w+)\) \}", self.wizard)
		self.assertEqual(len(rows), 11)
		for large, thumb in rows:
			self.assertEqual(thumb, large + "TN")

	def test_the_grid_has_room_for_the_table(self):
		count = len(re.findall(r"^    \{ IDS_\w+, \{$", self.wizard, re.M))
		self.assertLessEqual(count, 6, "the grid is 3 x 2")
		self.assertRegex(self.wizard, r"#define TG_MAXITEMS\s+12")

	def test_the_previews_the_table_uses_are_resources(self):
		rc = (ROOT / "dll" / "win32" / "syssetup" / "syssetup.rc").read_text(encoding="utf-8")
		for resource in set(re.findall(r"MAKEINTRESOURCE\((IDB_\w+)\)", self.wizard)):
			self.assertIsNotNone(re.search(rf"^{resource} BITMAP ", rc, re.M), resource)


if __name__ == "__main__":
	unittest.main()
