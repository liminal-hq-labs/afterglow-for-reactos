#!/usr/bin/env python3
# Tests that Setup reads OfferAddons only for a missing add-on installer and that the disc leaves it unset (SETUP-57, SETUP-58).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
ADDONS = REPO / "dll/win32/syssetup/addons.c"


class OfferAddons(unittest.TestCase):
	def test_addons_reads_the_value_under_afterglow_setup(self):
		src = ADDONS.read_text(encoding="utf-8")
		self.assertIn('L"SOFTWARE\\\\Liminal HQ\\\\Afterglow Setup"', src)
		self.assertIn('L"OfferAddons"', src)
		self.assertIn("dwType == REG_DWORD && dwValue == 0", src)

	def test_only_a_missing_installer_is_skipped(self):
		src = ADDONS.read_text(encoding="utf-8")
		body = src[src.index("InstallAddon(\n"):]
		missing = body.index("if (!DoesFileExist(ExpandedAddonPath))")
		check = body.index("IsAddonOfferDisabled()", missing)
		cancelled = body.index("HRESULT_FROM_WIN32(ERROR_CANCELLED)", check)
		fallback = body.index("goto rapps_install;", cancelled)
		run = body.index("RunCommandAndWait(Command)")
		self.assertLess(missing, check)
		self.assertLess(check, cancelled)
		self.assertLess(cancelled, fallback)
		self.assertLess(fallback, run)

	def test_the_disc_does_not_set_it(self):
		skip = {ADDONS.name, "test_offer_addons.py"}
		for folder in ("boot/bootdata", "media/inf", "base/setup", "dll/win32/syssetup", "docs/disc"):
			for path in (REPO / folder).rglob("*"):
				if not path.is_file() or path.name in skip or path.name == "README-AFTERGLOW.txt":
					continue
				if path.suffix.lower() not in (".inf", ".in", ".c", ".h", ".rc", ".txt", ".cmake", ".sif", ".reg"):
					continue
				self.assertNotIn("OfferAddons", path.read_text(encoding="utf-8", errors="replace"), str(path))

	def test_the_disc_readme_documents_it(self):
		text = (REPO / "docs/disc/README-AFTERGLOW.txt").read_text(encoding="utf-8")
		self.assertIn("OfferAddons", text)
		self.assertIn("Afterglow Setup", text)


if __name__ == "__main__":
	unittest.main()
