#!/usr/bin/env python3
# Tests that the English (Canada) and 1024 x 768 defaults agree across the files that carry them (SETUP-27 to SETUP-29, SHELL-65).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent


def read(path):
	return (REPO / path).read_text(encoding="utf-8", errors="replace")


class DefaultsTests(unittest.TestCase):
	def test_setup_language_is_english_canada_with_us_layout(self):
		sif = read("boot/bootdata/txtsetup.sif")
		self.assertRegex(sif, r"(?m)^DefaultLanguage\s*=\s*00001009\s*$")
		self.assertRegex(sif, r"(?m)^DefaultLayout\s*=\s*00000409\s*$")

	def test_unattend_and_hives_agree(self):
		for path in ("boot/bootdata/bootcd/unattend.inf", "boot/bootdata/livecd/unattend.inf"):
			self.assertRegex(read(path), r"(?m)^LocaleID\s*=\s*1009\s*$", path)
		self.assertRegex(read("boot/bootdata/hivesys.inf"), r'Nls\\Language","Default",0x00000000,"1009"')
		self.assertIn('"Locale",0x00000000,"00001009"', read("boot/bootdata/hivedef.inf"))

	def test_english_canada_is_24_hour_with_iso_dates(self):
		nls = read("dll/win32/kernel32/winnls/nls/enc.nls")
		for key, value in (("ITIME", "1"), ("ITLZERO", "1"), ("IDATE", "2"), ("STIMEFORMAT", "HH:mm:ss"), ("SSHORTTIME", "HH:mm"), ("SSHORTDATE", "yyyy-MM-dd")):
			self.assertRegex(nls, rf'LOCALE_{key} "{re.escape(value)}"')

	def test_display_defaults(self):
		bochs = read("win32ss/drivers/miniport/bochs/bochsmp_reg.inf")
		for device in ("Device0", "Device1"):
			for key, value in (("XResolution", "1024"), ("YResolution", "768"), ("BitsPerPel", "32")):
				self.assertRegex(bochs, rf'bochsmp\\{device}","DefaultSettings\.{key}",0x00010001,{value}\b')
		vbe = read("win32ss/drivers/miniport/vbe/vbemp_reg.inf")
		self.assertRegex(vbe, r'DefaultSettings\.XResolution",0x00010001,1024\b')
		self.assertRegex(vbe, r'DefaultSettings\.YResolution",0x00010001,768\b')


if __name__ == "__main__":
	unittest.main()
