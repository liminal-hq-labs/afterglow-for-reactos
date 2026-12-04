# Unit tests for scripts/ci-changes.py: the rules table, the cap, the forced cases and top-of-stack detection.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Run: python3 -m unittest discover -s scripts/tests -p 'test_ci_*.py' -v

import importlib.util
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "ci-changes.py"
spec = importlib.util.spec_from_file_location("ci_changes", SCRIPT)
ci_changes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci_changes)

# A small model of the tree's CMakeLists.txt directories. `PARENTS` are the ones that call add_subdirectory.
CMAKE = {
	"",
	"ntoskrnl",
	"drivers",
	"drivers/setup",
	"drivers/setup/blue",
	"dll",
	"dll/win32",
	"dll/win32/syssetup",
	"dll/win32/shell32",
	"base/setup/lib",
	"base/applications/screensavers/aglogon",
	"boot/freeldr/freeldr",
	"modules",
	"sdk/lib",
}
PARENTS = {"", "drivers", "drivers/setup", "dll", "dll/win32", "modules", "sdk/lib"}


def decide(paths, **options):
	return ci_changes.decide(paths, cmake_dirs=CMAKE, parent_dirs=PARENTS, **options)


class Classify(unittest.TestCase):
	def test_none_cases(self):
		for path in (
			"docs/ci.md",
			"README.md",
			"AGENTS.md",
			"assets/banner/x.svg",
			"assets/afterglow/savers.toml",
			"scripts/check-savers.py",
			".github/ISSUE_TEMPLATE/bug.yml",
			".github/workflows/ci.yml",
			"docker/rosbe/Dockerfile",
			"scripts/check-headers.sh",
			"scripts/ci-changes.py",
			".gitattributes",
			".markdownlint.jsonc",
			"CODEOWNERS",
			"COPYING.LIB",
			"modules/rostests/apitests/x.c",
		):
			with self.subTest(path):
				self.assertEqual(decide([path]).build, "none")

	def test_rosapps_source_is_built(self):
		self.assertNotEqual(decide(["modules/rosapps/applications/x.c"]).build, "none")

	def test_module_source_builds_its_directory(self):
		for path, directory in (
			("ntoskrnl/ke/i386/trap.c", "ntoskrnl"),
			("drivers/setup/blue/blue.c", "drivers/setup/blue"),
			("dll/win32/syssetup/wizard.c", "dll/win32/syssetup"),
			("base/setup/lib/setuplib.c", "base/setup/lib"),
			("base/applications/screensavers/aglogon/AGLOGON.SCR", "base/applications/screensavers/aglogon"),
			("boot/freeldr/freeldr/ui/tui.c", "boot/freeldr/freeldr"),
			("dll/win32/shell32/res/bitmaps/x.bmp", "dll/win32/shell32"),
			("dll/win32/syssetup/local.h", "dll/win32/syssetup"),
		):
			with self.subTest(path):
				decision = decide([path])
				self.assertEqual((decision.build, decision.targets), ("targets", [directory]))

	def test_full_cases(self):
		for path in (
			"sdk/include/psdk/winuser.h",
			"CMakeLists.txt",
			"toolchain-gcc.cmake",
			"configure.sh",
			"boot/bootdata/hivesys.inf",
			"media/inf/syssetup.inf",
			"dll/ntdll/def/ntdll.spec",
			"dll/win32/dbghelp/x.c",
			"scripts/ci-build.sh",
			"scripts/fetch-optional.py",
			"assets/afterglow/optional.toml",
			"assets/afterglow/boot-frames.toml",
			"scripts/check-boot-frames.py",
			"docker/rosbe/IMAGE",
			"ntoskrnl/include/internal/ke.h",
			"drivers/setup/shared.h",
			"README.txt",
		):
			with self.subTest(path):
				self.assertEqual(decide([path]).build, "full")

	def test_a_module_file_with_no_cmake_list_is_full(self):
		self.assertEqual(ci_changes.decide(["ntoskrnl/ke/x.c"], cmake_dirs=set(), parent_dirs=set()).build, "full")

	def test_nine_directories_is_full(self):
		cmake = CMAKE | {f"dll/win32/m{n}" for n in range(9)}
		paths = [f"dll/win32/m{n}/x.c" for n in range(9)]
		self.assertEqual(ci_changes.decide(paths, cmake_dirs=cmake, parent_dirs=PARENTS).build, "full")
		self.assertEqual(ci_changes.decide(paths[:8], cmake_dirs=cmake, parent_dirs=PARENTS).build, "targets")

	def test_mixed_changes_take_the_highest_class(self):
		self.assertEqual(decide(["docs/ci.md", "drivers/setup/blue/blue.c"]).targets, ["drivers/setup/blue"])
		self.assertEqual(decide(["drivers/setup/blue/blue.c", "sdk/lib/x.c"]).build, "full")

	def test_a_rename_out_of_sdk_is_full(self):
		self.assertEqual(decide(["dll/win32/syssetup/moved.c", "sdk/lib/old.c"]).build, "full")

	def test_forced_cases(self):
		self.assertEqual(decide(["docs/ci.md"], force_full="the file list was truncated").build, "full")
		self.assertEqual(decide(["docs/ci.md"], labels=["ci", "full-build"]).build, "full")
		self.assertEqual(decide(["docs/ci.md"], labels=["ci"]).build, "none")
		self.assertEqual(decide(["drivers/setup/blue/blue.c"], top=True).build, "full")
		self.assertEqual(decide(["docs/ci.md"], top=True).build, "none")

	def test_no_files_builds_nothing(self):
		self.assertEqual(decide([]).build, "none")

	def test_an_odd_directory_name_is_full(self):
		cmake = CMAKE | {"dll/win32/odd name"}
		self.assertEqual(ci_changes.decide(["dll/win32/odd name/x.c"], cmake_dirs=cmake, parent_dirs=PARENTS).build, "full")


class IsTop(unittest.TestCase):
	def test_draft_is_not_top(self):
		self.assertFalse(ci_changes.is_top("ci/a", [], True))

	def test_a_pull_request_stacked_on_it_makes_it_not_top(self):
		self.assertFalse(ci_changes.is_top("ci/a", ["main", "ci/a"], False))

	def test_ready_with_nothing_stacked_is_top(self):
		self.assertTrue(ci_changes.is_top("ci/a", ["main"], False))


class CommandLine(unittest.TestCase):
	def run_cli(self, files, *extra):
		with tempfile.TemporaryDirectory() as directory:
			root = Path(directory)
			(root / "files").write_text("\n".join(files) + "\n")
			(root / "cmake").write_text("".join(f"{d + '/' if d else ''}CMakeLists.txt\n" for d in sorted(CMAKE)))
			(root / "parents").write_text("".join(f"{d + '/' if d else ''}CMakeLists.txt\n" for d in sorted(PARENTS)))
			output = root / "output"
			summary = root / "summary"
			saved = {key: os.environ.get(key) for key in ("GITHUB_OUTPUT", "GITHUB_STEP_SUMMARY")}
			os.environ["GITHUB_OUTPUT"] = str(output)
			os.environ["GITHUB_STEP_SUMMARY"] = str(summary)
			try:
				captured = io.StringIO()
				with redirect_stdout(captured):
					code = ci_changes.main(
						["--files", str(root / "files"), "--cmake-list", str(root / "cmake"), "--parent-cmake-list", str(root / "parents"), *extra]
					)
			finally:
				for key, value in saved.items():
					if value is None:
						os.environ.pop(key, None)
					else:
						os.environ[key] = value
			return code, captured.getvalue(), output.read_text() if output.exists() else "", summary.read_text() if summary.exists() else ""

	def test_writes_outputs_and_summary(self):
		code, _, output, summary = self.run_cli(["drivers/setup/blue/blue.c"], "--github-output")
		self.assertEqual(code, 0)
		self.assertIn("build=targets\ntargets=drivers/setup/blue\n", output)
		self.assertIn("| 1 | `targets` |", summary)

	def test_explain_names_the_rule(self):
		_, printed, _, _ = self.run_cli(["docs/ci.md", "sdk/lib/x.c"], "--explain")
		self.assertIn("house", printed)
		self.assertIn("build system", printed)
		self.assertIn("build=full", printed)

	def test_reason_is_one_line(self):
		_, _, output, _ = self.run_cli(["sdk/lib/a b.c"], "--github-output")
		for line in output.splitlines():
			self.assertRegex(line, r"^(build|targets|reason)=")


if __name__ == "__main__":
	unittest.main()
