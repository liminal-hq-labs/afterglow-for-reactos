#!/usr/bin/env python3
# Tests for scripts/build-ui-font.py: the pins, the names, and (with fontTools) what the committed fonts say about themselves.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests`. The rebuild from the Selawik zip is the `Fonts` CI job's, not this test's."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
spec = importlib.util.spec_from_file_location("build_ui_font", ROOT / "scripts" / "build-ui-font.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

try:
	from fontTools.ttLib import TTFont
except ImportError:
	TTFont = None


class PinTests(unittest.TestCase):
	def test_the_committed_files_equal_their_pins(self):
		self.assertEqual(tool.check_committed(tool.load_manifest()), [])

	def test_a_changed_pin_or_a_missing_file_is_found(self):
		manifest = tool.load_manifest()
		manifest["font"][0]["sha256"] = "0" * 64
		manifest["font"][1]["file"] = "media/fonts/nonesuch.ttf"
		problems = tool.check_committed(manifest)
		self.assertEqual(len(problems), 2)
		self.assertIn("pins", problems[0])
		self.assertIn("is missing", problems[1])

	def test_the_main_check_exits_by_the_result(self):
		self.assertEqual(tool.main(["--check"]), 0)
		with tempfile.TemporaryDirectory() as tmp:
			broken = Path(tmp) / "fonts.toml"
			broken.write_text((ROOT / "assets/afterglow/fonts.toml").read_text().replace("bytes = 36304", "bytes = 1"))
			self.assertEqual(tool.main(["--manifest", str(broken), "--check"]), 1)

	def test_the_manifest_names_three_styles_and_the_pinned_release(self):
		manifest = tool.load_manifest()
		self.assertEqual([font["style"] for font in manifest["font"]], ["Regular", "Semibold", "Bold"])
		self.assertEqual(len(manifest["source"]["zip_sha256"]), 64)
		self.assertTrue(all(len(font["member_sha256"]) == 64 for font in manifest["font"]))

	def test_a_zip_that_is_not_the_pinned_release_is_refused(self):
		with tempfile.TemporaryDirectory() as tmp:
			bogus = Path(tmp) / "x.zip"
			bogus.write_bytes(b"not the release")
			with self.assertRaises(tool.Failure):
				tool.rebuild(bogus, tool.load_manifest())


class NameTests(unittest.TestCase):
	def test_regular_and_bold_share_the_family_and_semibold_is_linked_under_it(self):
		regular = tool.names_for("Afterglow UI", "Regular")[0]
		self.assertEqual((regular[1], regular[2]), ("Afterglow UI", "Regular"))
		self.assertEqual(tool.names_for("Afterglow UI", "Bold")[0][2], "Bold")
		semibold, postscript = tool.names_for("Afterglow UI", "Semibold")
		self.assertEqual((semibold[1], semibold[2], semibold[16], semibold[17]), ("Afterglow UI Semibold", "Regular", "Afterglow UI", "Semibold"))
		self.assertEqual(postscript, "AfterglowUI-Semibold")


@unittest.skipIf(TTFont is None, "fontTools is not installed")
class FontTests(unittest.TestCase):
	def test_the_committed_fonts_are_renamed_scaled_and_installable(self):
		for spec_ in tool.load_manifest()["font"]:
			font = TTFont(ROOT / spec_["file"])
			names = font["name"]
			everything = " ".join(entry.toUnicode() for entry in names.names if entry.nameID in (1, 2, 3, 4, 6, 16, 17))
			self.assertNotIn("Selawik", everything, "the Reserved Font Name is not in any name")
			self.assertIn("Afterglow UI", everything)
			self.assertEqual(font["head"].unitsPerEm, 1877, "2048 scaled by 11/12")
			self.assertEqual(font["OS/2"].fsType, 0, "installable")
			self.assertNotIn("DSIG", font)
			self.assertIn("SIL Open Font License", names.getName(13, 3, 1, 0x409).toUnicode())
			self.assertIn("Modified 2026 Liminal HQ", names.getName(0, 3, 1, 0x409).toUnicode())

	def test_the_line_height_is_ten_px_of_ascent_and_three_of_descent_at_eight_point(self):
		for spec_ in tool.load_manifest()["font"]:
			font = TTFont(ROOT / spec_["file"])
			upm, os2 = font["head"].unitsPerEm, font["OS/2"]
			self.assertEqual((os2.usWinAscent, os2.usWinDescent), (round(upm * 10 / 11), round(upm * 3 / 11)))
			self.assertEqual((font["hhea"].ascent, font["hhea"].descent, font["hhea"].lineGap), (os2.usWinAscent, -os2.usWinDescent, 0))

	def test_the_recipe_condenses_by_nine_tenths(self):
		recipe = tool.load_manifest()["recipe"]
		self.assertEqual((recipe["condense_numerator"], recipe["condense_denominator"]), (9, 10))


if __name__ == "__main__":
	unittest.main()
