#!/usr/bin/env python3
# Tests that every stock cursor ReactOS ships from the modules that draw their own pointers has an Afterglow row in art.toml, so a missed slot
# fails CI (ART-25).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import subprocess
import tomllib
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
# Modules whose .cur files ReactOS draws from its own resources, and the files that no .rc names or that are not built.
MODULES = (
	"win32ss/user/user32/resources",
	"dll/win32/ole32",
	"dll/win32/comctl32",
	"dll/win32/riched20",
	"dll/win32/shimgvw",
	"base/applications/mspaint",
	"base/applications/wordpad",
)
NOT_SHIPPED = {
	"win32ss/user/user32/resources/ocr_dragobject.cur",  # in no .rc, never shipped
}


class CursorRows(unittest.TestCase):
	def test_every_stock_cursor_has_a_row(self):
		rows = {entry["to"] for entry in tomllib.loads((REPO / "assets" / "afterglow" / "art.toml").read_text(encoding="utf-8"))["file"]}
		tracked = subprocess.run(["git", "ls-files", "--", *[f"{m}/**/*.cur" for m in MODULES], *[f"{m}/*.cur" for m in MODULES]], cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
		self.assertGreaterEqual(len(tracked), 30)
		missing = sorted(set(tracked) - rows - NOT_SHIPPED)
		self.assertEqual(missing, [], f"cursors with no art.toml row: {missing}")

	def test_every_pointer_row_names_a_file_the_art_repo_draws(self):
		entries = tomllib.loads((REPO / "assets" / "afterglow" / "art.toml").read_text(encoding="utf-8"))["file"]
		pointer_rows = [e for e in entries if e["from"].startswith("desktop/pointers/") and e["to"].endswith(".cur") and not e["to"].startswith("media/cursors/")]
		self.assertGreaterEqual(len(pointer_rows), 35)
		for entry in pointer_rows:
			self.assertRegex(entry["from"], r"^desktop/pointers/afterglow-[a-z-]+\.cur$")
			self.assertEqual(len(entry["upstream_sha256"]), 64)


if __name__ == "__main__":
	unittest.main()
