# Unit tests for scripts/check-apps.py, with fake built files and no network.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Run: python3 -m unittest discover -s scripts/tests -p 'test_check_apps.py' -v

import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "check-apps.py"
REAL_ROOT = Path(__file__).resolve().parent.parent.parent
TITLE = "Welcome to Afterglow"
BUILT = b"MZ fake built program\x00\x01\x02\n" + TITLE.encode("utf-8")
PICTURE = b"BM fake picture\x00\x01\x02"
COMMIT = "b" * 40
FOLDER = "base/applications/afterglow/porchlight"
TO = f"{FOLDER}/AGPORCH.EXE"
TO_PICTURE = f"{FOLDER}/afterglow-pointer-default.bmp"


def sha(data):
	return hashlib.sha256(data).hexdigest()


def manifest(data=BUILT, to=TO, size=None, digest=None, title=f'title = "{TITLE}"\n'):
	return f"""[source.porchlight]
repo = "liminal-hq-labs/afterglow-porchlight"
commit = "{COMMIT}"
tar_sha256 = "{'c' * 64}"

[[file]]
source = "porchlight"
name = "AGPORCH.EXE"
to = "{to}"
{title}sha256 = "{digest or sha(data)}"
bytes = {len(data) if size is None else size}
licence = "Apache-2.0 OR MIT"
module_licence = "Apache-2.0 OR MIT"

[[file]]
source = "porchlight"
name = "afterglow-pointer-default.bmp"
to = "{TO_PICTURE}"
sha256 = "{sha(PICTURE)}"
bytes = {len(PICTURE)}
licence = "Apache-2.0 OR MIT"
module_licence = "Apache-2.0 OR MIT"
"""


class CheckApps(unittest.TestCase):
	def setUp(self):
		self.work = Path(tempfile.mkdtemp(prefix="check-apps-test-"))
		self.addCleanup(shutil.rmtree, self.work, ignore_errors=True)
		self.root = self.work / "repo"
		(self.root / FOLDER).mkdir(parents=True)
		(self.root / "assets/afterglow").mkdir(parents=True)
		self.write(TO, BUILT)
		self.write(TO_PICTURE, PICTURE)
		self.write(f"{FOLDER}/CMakeLists.txt", b"add_cd_file(FILE AGPORCH.EXE)\nadd_cd_file(FILE afterglow-pointer-default.bmp)\n")
		self.manifest()

	def write(self, path, data):
		(self.root / path).write_bytes(data)

	def manifest(self, **kwargs):
		(self.root / "assets/afterglow/apps.toml").write_text(manifest(**kwargs), encoding="utf-8")

	def run_tool(self, *args):
		done = subprocess.run([sys.executable, "-I", str(TOOL), "--root", str(self.root), *args], capture_output=True, text=True, check=False)
		return done.returncode, done.stdout + done.stderr

	def test_matching_files_pass(self):
		code, output = self.run_tool("--check")
		self.assertEqual(code, 0, output)
		self.assertIn("check ok (2 file(s)", output)

	def test_check_is_the_default(self):
		self.assertEqual(self.run_tool()[0], 0)

	def test_a_changed_byte_fails_on_the_hash(self):
		self.write(TO, BUILT[:-1] + b"X")
		code, output = self.run_tool("--check")
		self.assertEqual(code, 1)
		self.assertIn("SHA-256", output)

	def test_a_changed_picture_fails_on_the_hash(self):
		self.write(TO_PICTURE, PICTURE[:-1] + b"X")
		code, output = self.run_tool("--check")
		self.assertEqual(code, 1)
		self.assertIn("afterglow-pointer-default.bmp has SHA-256", output)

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

	def test_a_cmake_file_that_does_not_name_a_file_fails(self):
		self.write(f"{FOLDER}/CMakeLists.txt", b"add_cd_file(FILE AGPORCH.EXE)\n")
		code, output = self.run_tool("--check")
		self.assertEqual(code, 1)
		self.assertIn("does not name afterglow-pointer-default.bmp", output)

	def test_a_program_without_its_title_fails(self):
		text = (self.root / "assets/afterglow/apps.toml").read_text(encoding="utf-8").replace(TITLE, "Another Name")
		(self.root / "assets/afterglow/apps.toml").write_text(text, encoding="utf-8")
		code, output = self.run_tool("--check")
		self.assertEqual(code, 1)
		self.assertIn("does not carry the title", output)

	def test_a_file_with_no_title_is_not_searched(self):
		self.manifest(title="")
		self.assertEqual(self.run_tool("--check")[0], 0)

	def test_a_bad_manifest_exits_2(self):
		for label, text in (
			("short commit", manifest().replace(COMMIT, "abc")),
			("short tar hash", manifest().replace("c" * 64, "c" * 63)),
			("upper-case hash", manifest(digest=sha(BUILT).upper())),
			("a target in our own folders", manifest(to="scripts/AGPORCH.EXE")),
			("a parent folder", manifest(to="base/../AGPORCH.EXE")),
			("a name that is not the file's", manifest(to=f"{FOLDER}/OTHER.EXE")),
			("no licence", manifest().replace('licence = "Apache-2.0 OR MIT"\n', "", 1)),
			("zero bytes", manifest(size=0)),
			("an empty title", manifest(title='title = ""\n')),
			("a file with no source", manifest().replace('source = "porchlight"\n', "", 1)),
			("a file from an unlisted source", manifest().replace('source = "porchlight"\n', 'source = "other"\n', 1)),
			("the old single source table", manifest().replace("[source.porchlight]", "[source]")),
			("not toml", "[[[ nope"),
		):
			with self.subTest(label):
				(self.root / "assets/afterglow/apps.toml").write_text(text, encoding="utf-8")
				self.assertEqual(self.run_tool("--check")[0], 2)

	def test_a_second_source_is_checked_too(self):
		other = "base/applications/afterglow/afterfetch"
		(self.root / other).mkdir(parents=True)
		self.write(f"{other}/afterfetch.exe", b"MZ fetch afterfetch: system information")
		self.write(f"{other}/CMakeLists.txt", b"add_cd_file(FILE afterfetch.exe)\n")
		extra = f"""
[source.afterfetch]
repo = "liminal-hq-labs/afterfetch"
commit = "{'d' * 40}"
tar_sha256 = "{'e' * 64}"

[[file]]
source = "afterfetch"
name = "afterfetch.exe"
to = "{other}/afterfetch.exe"
title = "afterfetch: system information"
sha256 = "{sha(b'MZ fetch afterfetch: system information')}"
bytes = {len(b'MZ fetch afterfetch: system information')}
licence = "Apache-2.0 OR MIT"
module_licence = "Apache-2.0 OR MIT"
"""
		path = self.root / "assets/afterglow/apps.toml"
		path.write_text(path.read_text(encoding="utf-8") + extra, encoding="utf-8")
		code, output = self.run_tool("--check")
		self.assertEqual(code, 0, output)
		self.assertIn("check ok (3 file(s)", output)
		self.write(f"{other}/afterfetch.exe", b"MZ fetch afterfetch: system informatioX")
		self.assertEqual(self.run_tool("--check")[0], 1)

	def test_a_missing_manifest_exits_2(self):
		(self.root / "assets/afterglow/apps.toml").unlink()
		self.assertEqual(self.run_tool("--check")[0], 2)

	def test_measure_prints_the_manifest_lines(self):
		code, output = self.run_tool("--measure", str(self.root / TO))
		self.assertEqual(code, 0)
		self.assertIn(f'sha256 = "{sha(BUILT)}"', output)
		self.assertIn(f"bytes = {len(BUILT)}", output)

	def test_measure_of_a_missing_file_exits_2(self):
		self.assertEqual(self.run_tool("--measure", str(self.root / "nope"))[0], 2)


class ThisRepository(unittest.TestCase):
	def test_the_committed_manifest_and_files_agree(self):
		done = subprocess.run([sys.executable, "-I", str(TOOL), "--root", str(REAL_ROOT), "--check"], capture_output=True, text=True, check=False)
		self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

	def test_the_afterfetch_shims_pass_their_arguments_on(self):
		folder = REAL_ROOT / "base/applications/afterglow/afterfetch"
		cmake = (folder / "CMakeLists.txt").read_text(encoding="utf-8")
		self.assertIn("afterfetch.exe", cmake)
		self.assertIn("neofetch fastfetch screenfetch winfetch", cmake)
		for name in ("neofetch", "fastfetch", "screenfetch", "winfetch"):
			lines = [line.strip() for line in (folder / f"{name}.cmd").read_text(encoding="utf-8").splitlines() if not line.strip().lower().startswith("@rem")]
			self.assertEqual(lines, ["@afterfetch.exe %*"], name)

	def test_the_installed_folders_are_in_step(self):
		dff = (REAL_ROOT / "boot/bootdata/packages/reactos.dff.in").read_text(encoding="utf-8", errors="replace")
		macros = (REAL_ROOT / "sdk/cmake/CMakeMacros.cmake").read_text(encoding="utf-8", errors="replace")
		for number, folder, name in ((83, "Program Files\\Afterglow\\Porchlight", "programfiles/afterglow/porchlight"), (84, "Program Files\\Afterglow\\Porchlight\\images", "programfiles/afterglow/porchlight/images")):
			self.assertIn(f'{number} = "\\{folder}"', dff)
			self.assertIn(f"STREQUAL {name})\n        set(${{var}} {number})", macros)


if __name__ == "__main__":
	unittest.main()
