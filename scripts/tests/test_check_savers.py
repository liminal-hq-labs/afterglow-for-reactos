# Unit tests for scripts/check-savers.py, with a fake built file and no network.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Run: python3 -m unittest discover -s scripts/tests -p 'test_check_savers.py' -v

import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "check-savers.py"
REAL_ROOT = Path(__file__).resolve().parent.parent.parent
TITLE = "Afterglow Logon"
BUILT = b"MZ fake built saver\x00\x01\x02\n" + TITLE.encode("utf-16-le")
COMMIT = "b" * 40
TO = "base/applications/screensavers/aglogon/AGLOGON.SCR"


def sha(data):
	return hashlib.sha256(data).hexdigest()


def manifest(data=BUILT, to=TO, size=None, digest=None, extra=""):
	return f"""[source]
repo = "liminal-hq-labs/afterglow-savers"
commit = "{COMMIT}"
tar_sha256 = "{'c' * 64}"

[[file]]
name = "AGLOGON.SCR"
to = "{to}"
title = "{TITLE}"
sha256 = "{digest or sha(data)}"
bytes = {len(data) if size is None else size}
licence = "Apache-2.0 OR MIT"
module_licence = "Apache-2.0 OR MIT"
{extra}"""


class CheckSavers(unittest.TestCase):
	def setUp(self):
		self.work = Path(tempfile.mkdtemp(prefix="check-savers-test-"))
		self.addCleanup(shutil.rmtree, self.work, ignore_errors=True)
		self.root = self.work / "repo"
		(self.root / "base/applications/screensavers/aglogon").mkdir(parents=True)
		(self.root / "assets/afterglow").mkdir(parents=True)
		self.write(TO, BUILT)
		self.write("base/applications/screensavers/aglogon/CMakeLists.txt", b"add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/AGLOGON.SCR DESTINATION reactos/system32 FOR all)\n")
		self.write("base/applications/screensavers/CMakeLists.txt", b"# the list\nadd_subdirectory(aglogon)\n")
		self.manifest()

	def write(self, path, data):
		(self.root / path).write_bytes(data)

	def manifest(self, **kwargs):
		(self.root / "assets/afterglow/savers.toml").write_text(manifest(**kwargs), encoding="utf-8")

	def run_tool(self, *args):
		done = subprocess.run([sys.executable, "-I", str(TOOL), "--root", str(self.root), *args], capture_output=True, text=True, check=False)
		return done.returncode, done.stdout + done.stderr

	def test_a_matching_file_passes(self):
		code, output = self.run_tool("--check")
		self.assertEqual(code, 0, output)
		self.assertIn("check ok", output)

	def test_check_is_the_default(self):
		self.assertEqual(self.run_tool()[0], 0)

	def test_a_changed_byte_fails_on_the_hash(self):
		self.write(TO, BUILT[:-1] + b"X")
		code, output = self.run_tool("--check")
		self.assertEqual(code, 1)
		self.assertIn("SHA-256", output)

	def test_a_different_size_fails(self):
		self.manifest(size=len(BUILT) + 1)
		code, output = self.run_tool("--check")
		self.assertEqual(code, 1)
		self.assertIn("bytes", output)

	def test_a_missing_file_fails(self):
		(self.root / TO).unlink()
		code, output = self.run_tool("--check")
		self.assertEqual(code, 1)
		self.assertIn("is missing", output)

	def test_a_cmake_file_that_does_not_name_it_fails(self):
		self.write("base/applications/screensavers/aglogon/CMakeLists.txt", b"# nothing\n")
		code, output = self.run_tool("--check")
		self.assertEqual(code, 1)
		self.assertIn("does not name AGLOGON.SCR", output)

	def test_a_file_without_its_title_fails(self):
		self.manifest(extra="")
		text = (self.root / "assets/afterglow/savers.toml").read_text(encoding="utf-8").replace(TITLE, "Another Name")
		(self.root / "assets/afterglow/savers.toml").write_text(text, encoding="utf-8")
		code, output = self.run_tool("--check")
		self.assertEqual(code, 1)
		self.assertIn("does not carry the title", output)

	def test_a_stock_saver_in_the_module_list_fails(self):
		self.write("base/applications/screensavers/CMakeLists.txt", b"add_subdirectory(3dtext)\nadd_subdirectory(aglogon)\n")
		code, output = self.run_tool("--check")
		self.assertEqual(code, 1)
		self.assertIn("adds 3dtext", output)

	def test_a_saver_missing_from_the_module_list_fails(self):
		self.write("base/applications/screensavers/CMakeLists.txt", b"# add_subdirectory(aglogon)\n")
		code, output = self.run_tool("--check")
		self.assertEqual(code, 1)
		self.assertIn("does not add aglogon", output)

	def test_a_bad_manifest_exits_2(self):
		for label, text in (
			("short commit", manifest().replace(COMMIT, "abc")),
			("short tar hash", manifest().replace("c" * 64, "c" * 63)),
			("upper-case hash", manifest(digest=sha(BUILT).upper())),
			("a target in our own folders", manifest(to="scripts/AGLOGON.SCR")),
			("a parent folder", manifest(to="base/../AGLOGON.SCR")),
			("a name that is not the file's", manifest(to="base/applications/screensavers/aglogon/OTHER.SCR")),
			("no licence", manifest().replace('licence = "Apache-2.0 OR MIT"\n', "", 1)),
			("zero bytes", manifest(size=0)),
			("no title", manifest().replace(f'title = "{TITLE}"\n', "")),
			("not toml", "[[[ nope"),
		):
			with self.subTest(label):
				(self.root / "assets/afterglow/savers.toml").write_text(text, encoding="utf-8")
				self.assertEqual(self.run_tool("--check")[0], 2)

	def test_a_missing_manifest_exits_2(self):
		(self.root / "assets/afterglow/savers.toml").unlink()
		self.assertEqual(self.run_tool("--check")[0], 2)

	def test_measure_prints_the_manifest_lines(self):
		code, output = self.run_tool("--measure", str(self.root / TO))
		self.assertEqual(code, 0)
		self.assertIn(f'sha256 = "{sha(BUILT)}"', output)
		self.assertIn(f"bytes = {len(BUILT)}", output)

	def test_measure_of_a_missing_file_exits_2(self):
		self.assertEqual(self.run_tool("--measure", str(self.root / "nope"))[0], 2)


class ThisRepository(unittest.TestCase):
	def test_the_committed_manifest_and_file_agree(self):
		done = subprocess.run([sys.executable, "-I", str(TOOL), "--root", str(REAL_ROOT), "--check"], capture_output=True, text=True, check=False)
		self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


if __name__ == "__main__":
	unittest.main()
