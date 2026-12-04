#!/usr/bin/env python3
# Tests for scripts/fetch-optional.py: the manifest rules, the size and hash checks, and that a wrong download is never kept.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import contextlib
import hashlib
import importlib.util
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent.parent
spec = importlib.util.spec_from_file_location("fetch_optional", REPO / "scripts" / "fetch-optional.py")
fo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fo)

GOOD = b"good file contents"


class FakeResponse(io.BytesIO):
	def __enter__(self):
		return self

	def __exit__(self, *exc):
		return False


def manifest_text(data=GOOD, urls='["https://example.test/a.bin"]'):
	return (
		f'[[file]]\nname = "a.bin"\nurls = {urls}\nsha256 = "{hashlib.sha256(data).hexdigest()}"\nbytes = {len(data)}\n'
		'licence = "Apache-2.0"\nsource = "https://example.test/src"\n'
	)


class FetchOptionalTests(unittest.TestCase):
	def setUp(self):
		self.tmp = tempfile.TemporaryDirectory()
		self.addCleanup(self.tmp.cleanup)
		self.dest = os.path.join(self.tmp.name, "optional")
		self.manifest = os.path.join(self.tmp.name, "optional.toml")

	def run_main(self, args, served=None, text=None):
		Path(self.manifest).write_text(manifest_text() if text is None else text, encoding="utf-8")
		out, err = io.StringIO(), io.StringIO()

		def opener(request, timeout=None):
			if served is None:
				raise OSError("no network in tests")
			return FakeResponse(served)

		with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), mock.patch.object(fo.urllib.request, "urlopen", opener):
			code = fo.main(["--manifest", self.manifest, "--dest", self.dest, *args], sleep=lambda s: None)
		return code, out.getvalue(), err.getvalue()

	def test_the_real_manifest_is_valid_and_pins_what_the_disc_needs(self):
		rows = fo.load_manifest(str(REPO / "assets" / "afterglow" / "optional.toml"))
		names = {r["name"] for r in rows}
		self.assertEqual(names, {"wine_gecko-2.40-x86.msi", "winevdm_setup.exe", "DroidSansFallback.ttf", "NOTICE_for_Droid_Font.txt"})
		dff = (REPO / "boot" / "bootdata" / "packages" / "reactos.dff.in").read_text(encoding="utf-8")
		for name in names:
			self.assertIn("modules/optional/" + name, dff)

	def test_fetch_writes_a_good_file(self):
		code, out, err = self.run_main([], served=GOOD)
		self.assertEqual(code, 0, err)
		self.assertEqual(Path(self.dest, "a.bin").read_bytes(), GOOD)
		self.assertEqual(os.listdir(self.dest), ["a.bin"])

	def test_wrong_hash_is_not_kept(self):
		code, out, err = self.run_main([], served=b"GOOD FILE CONTENTS")
		self.assertEqual(code, 1)
		self.assertIn("SHA-256", err)
		self.assertEqual(os.listdir(self.dest), [])

	def test_wrong_size_is_not_kept(self):
		code, out, err = self.run_main([], served=GOOD + b"extra")
		self.assertEqual(code, 1)
		self.assertEqual(os.listdir(self.dest), [])

	def test_a_good_file_is_not_fetched_again(self):
		os.makedirs(self.dest)
		Path(self.dest, "a.bin").write_bytes(GOOD)
		code, out, err = self.run_main([], served=None)
		self.assertEqual(code, 0, err)
		self.assertIn("ok a.bin", out)

	def test_check_downloads_nothing_and_fails_on_a_missing_file(self):
		code, out, err = self.run_main(["--check"], served=GOOD)
		self.assertEqual(code, 1)
		self.assertIn("missing", err)
		self.assertEqual(os.listdir(self.dest), [])

	def test_check_fails_on_a_changed_file(self):
		os.makedirs(self.dest)
		Path(self.dest, "a.bin").write_bytes(b"changed file contents")
		code, out, err = self.run_main(["--check"], served=None)
		self.assertEqual(code, 1)

	def test_an_unlisted_file_is_named_and_left_alone(self):
		os.makedirs(self.dest)
		Path(self.dest, "a.bin").write_bytes(GOOD)
		Path(self.dest, "mine.ttf").write_bytes(b"x")
		code, out, err = self.run_main(["--check"])
		self.assertEqual(code, 0)
		self.assertIn("mine.ttf", out)
		self.assertTrue(Path(self.dest, "mine.ttf").exists())

	def test_manifest_rules(self):
		for bad in (
			manifest_text(urls='["http://example.test/a.bin"]'),
			manifest_text().replace('name = "a.bin"', 'name = "../a.bin"'),
			manifest_text().replace("sha256 = ", 'sha256 = "ABC"\n#'),
			manifest_text() + manifest_text(),
			"",
		):
			code, out, err = self.run_main([], text=bad)
			self.assertEqual(code, 2, bad)


class DiscCheckTests(unittest.TestCase):
	def setUp(self):
		spec = importlib.util.spec_from_file_location("check_optional_disc", REPO / "scripts" / "check-optional-disc.py")
		self.mod = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(self.mod)

	def test_listing_and_missing(self):
		listing = self.mod.parse_listing("Path = a.bin\nSize = 18\nModified = x\n\nPath = b.bin\nSize = 5\n")
		self.assertEqual(listing, {"a.bin": 18, "b.bin": 5})
		rows = [{"name": "a.bin", "bytes": 18}, {"name": "c.bin", "bytes": 1}, {"name": "b.bin", "bytes": 9}]
		self.assertEqual(len(self.mod.missing(rows, listing)), 2)
		self.assertEqual(self.mod.missing(rows[:1], listing), [])


if __name__ == "__main__":
	unittest.main()
