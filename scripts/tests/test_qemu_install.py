#!/usr/bin/env python3
# Tests for scripts/qemu-install.py against the fake QEMU of test_qemu_shots.py: the stages, the record beside the disk and its refusals.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only; no real QEMU is started)."""

import importlib.util
import io
import json
import stat
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name, path):
	spec = importlib.util.spec_from_file_location(name, path)
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


install = load("qemu_install", HERE.parent / "qemu-install.py")
fake_source = load("test_qemu_shots_for_install", HERE / "test_qemu_shots.py").FAKE_QEMU


class ScaleTests(unittest.TestCase):
	def test_times_scale_and_keys_keep_their_names(self):
		self.assertEqual(install.scale_keys("1.2:up,4:alt+n", 0.5), "0.6:up,2.0:alt+n")
		self.assertEqual(install.scale_keys("1:ret", 1), "1:ret")
		self.assertEqual(install.scale_list("30,60", 0.1), "3.0,6.0")


class InstallTests(unittest.TestCase):
	def setUp(self):
		self.tmp = tempfile.TemporaryDirectory()
		self.addCleanup(self.tmp.cleanup)
		root = Path(self.tmp.name)
		self.fake = root / "fake-qemu"
		self.fake.write_text(fake_source)
		self.fake.chmod(self.fake.stat().st_mode | stat.S_IXUSR)
		self.iso = root / "a.iso"
		self.iso.write_bytes(b"first disc")
		self.disk = root / "d.img"
		self.out = root / "frames"
		self.lock = root / "lock"

	def run_tool(self, *extra, iso=None):
		argv = ["--iso", str(iso or self.iso), "--disk", str(self.disk), "--out", str(self.out), "--time-scale", "0.004", "--size-gb", "1",
			"--qemu", str(self.fake), "--lock", str(self.lock), "--poll", "0.2", *extra]
		with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
			code = install.main(argv)
		return code, out.getvalue(), err.getvalue()

	def record(self):
		return json.loads(install.record_path(self.disk).read_text())

	def test_three_stages_run_and_are_recorded_beside_the_disk(self):
		code, out, err = self.run_tool()
		self.assertEqual(code, 0, err)
		self.assertEqual(self.record()["stages_done"], ["text", "wizard", "desktop"])
		self.assertEqual(self.record()["iso_sha256"], install.sha256(self.iso))
		self.assertEqual(self.disk.stat().st_size, 1024 ** 3)
		for folder in ("01-text", "02-wizard", "03-desktop"):
			manifest = json.loads((self.out / folder / "manifest.json").read_text())
			self.assertEqual(manifest["boot"], "cd" if folder == "01-text" else "disk")
		self.assertIn("installed:", out)

	def test_a_second_run_with_the_same_disc_does_nothing(self):
		self.assertEqual(self.run_tool()[0], 0)
		before = (self.out / "01-text" / "manifest.json").stat().st_mtime_ns
		code, out, _ = self.run_tool()
		self.assertEqual(code, 0)
		self.assertEqual(out.count("already done"), 3)
		self.assertEqual((self.out / "01-text" / "manifest.json").stat().st_mtime_ns, before)

	def test_another_disc_is_refused_until_fresh(self):
		self.assertEqual(self.run_tool()[0], 0)
		other = self.iso.with_name("b.iso")
		other.write_bytes(b"second disc")
		code, _, err = self.run_tool(iso=other)
		self.assertEqual(code, 2)
		self.assertIn("another ISO", err)
		self.assertEqual(self.record()["iso_sha256"], install.sha256(self.iso), "the record is untouched")
		code, _, err = self.run_tool("--fresh", iso=other)
		self.assertEqual(code, 0, err)
		self.assertEqual(self.record()["iso_sha256"], install.sha256(other))

	def test_a_disk_with_no_record_is_refused(self):
		self.disk.write_bytes(b"something")
		code, _, err = self.run_tool()
		self.assertEqual(code, 2)
		self.assertIn("no install record", err)
		self.assertEqual(self.disk.read_bytes(), b"something")

	def test_a_stage_that_fails_stops_and_the_next_run_resumes(self):
		import os
		os.environ["FAKE_CRASH"] = "1"
		try:
			code, _, err = self.run_tool()
		finally:
			os.environ.pop("FAKE_CRASH")
		self.assertEqual(code, 2)
		self.assertIn("stage 1 text failed", err)
		self.assertEqual(self.record()["stages_done"], [])
		self.assertEqual(self.run_tool()[0], 0)
		self.assertEqual(self.record()["stages_done"], ["text", "wizard", "desktop"])

	def test_the_cap_stops_before_the_next_stage(self):
		code, _, err = self.run_tool("--cap", "0")
		self.assertEqual(code, 2)
		self.assertIn("cap is spent", err)


if __name__ == "__main__":
	unittest.main()
