# Unit tests for scripts/icon-rows.py and scripts/check-icons.py, on a small fake tree and a fake icon map (no network, no git).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Run: python3 -m unittest discover -s scripts/tests -v

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent


def load(name):
	spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / f"{name}.py")
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


rows = load("icon-rows")
checker = load("check-icons")

SUMS = "".join(f"{'0' * 64}  ico/{name}.ico\n" for name in ("alpha", "beta", "gamma", "delta", "epsilon"))
ART = """[source]
repo = "a/b"
commit = "{0}"
tar_sha256 = "{1}"

[[file]]
from = "desktop/x/hand.bmp"
to = "dll/win32/foo/hand.ico"
upstream_sha256 = "{1}"
licence = "Apache-2.0 OR MIT"
module_licence = "GPL-2.0-or-later"

# BEGIN generated icon rows

# END generated icon rows
""".format("a" * 40, "b" * 64)
LICENCES = '[module]\n"dll/win32/foo" = "LGPL-2.1-or-later"\n"base/applications/bar" = "GPL-2.0-or-later"\n"dll/cpl/baz" = "GPL-2.0-or-later"\n'


def make_tree(root):
	"""A tree with three modules; returns nothing. Icon files hold one byte each, their names are what the tests look at."""
	def put(path, text=""):
		target = root / path
		target.parent.mkdir(parents=True, exist_ok=True)
		target.write_text(text, encoding="utf-8")
	put("CMakeLists.txt", "add_subdirectory(dll)\nadd_subdirectory(base)\nadd_subdirectory(sdk)\n# add_subdirectory(hidden)\n")
	put("dll/CMakeLists.txt", "add_subdirectory(win32)\nadd_subdirectory(cpl)\n")
	put("dll/win32/CMakeLists.txt", "add_subdirectory(foo)\n")
	put("dll/win32/foo/CMakeLists.txt", "add_library(foo MODULE foo.c foo.rc)\n")
	put("dll/win32/foo/foo.rc", '#include "resource.h"\nIDI_ALPHA ICON "res/alpha.ico"\n0x10 ICON DISCARDABLE "res\\\\beta.ico"\n\nPD32_GAMMA ICON "gamma.ico"\nIDI_HAND ICON "hand.ico"\n#include "lang/en-US.rc"\n')
	put("dll/win32/foo/resource.h", "#define IDI_ALPHA 100\n#define IDI_HAND 0x65\n")
	put("dll/win32/foo/lang/en-US.rc", 'IDI_FROM_LANG ICON "res/delta.ico"\n')
	put("dll/win32/foo/lang/res/delta.ico", "d")
	for name in ("res/alpha.ico", "res/beta.ico", "gamma.ico", "hand.ico", "res/delta.ico"):
		put(f"dll/win32/foo/{name}", "x")
	put("dll/cpl/CMakeLists.txt", "add_subdirectory(baz)\n")
	put("dll/cpl/baz/CMakeLists.txt", "add_library(baz MODULE baz.c baz.rc)\n")
	put("dll/cpl/baz/baz.rc", '1 ICON baz.ico\nIDD_X DIALOGEX 0, 0, 10, 10\nBEGIN\n    ICON "", IDC_X, 1, 1, 1, 1\nEND\n')
	put("dll/cpl/baz/baz.ico", "x")
	put("base/CMakeLists.txt", "add_subdirectory(applications)\n")
	put("base/applications/CMakeLists.txt", "add_subdirectory(bar)\n")
	put("base/applications/bar/CMakeLists.txt", "add_executable(bar WIN32 bar.c bar.rc)\n")
	put("base/applications/bar/bar.rc", 'IDI_BAR ICON "bar.ico"\n')
	put("base/applications/bar/bar.ico", "x")
	put("sdk/ignored.rc", '1 ICON "no.ico"\n')
	put("assets/afterglow/art.toml", ART)
	put("assets/afterglow/module-licences.toml", LICENCES)


def make_tree_with_map(root, icons, keep=""):
	make_tree(root)
	tree = root.parent / (root.name + "-art")
	(tree / "desktop/icons").mkdir(parents=True, exist_ok=True)
	(tree / "desktop/icons/map.json").write_text(json.dumps({"icons": icons}), encoding="utf-8")
	(tree / "desktop/icons/SHA256SUMS").write_text(SUMS, encoding="utf-8")
	if keep:
		(root / "assets/afterglow/icons-keep.toml").write_text(keep, encoding="utf-8")
	return tree


def icon(name, module, group, also=()):
	return {"id": name, "resource": {"module": module, "group": group}, "also": list(also)}


def generate(root, tree):
	return rows.generate(root, tree, upstream=lambda target: ("c" * 64, 7))


class Scan(unittest.TestCase):
	def setUp(self):
		self.dir = tempfile.TemporaryDirectory()
		self.root = Path(self.dir.name) / "tree"
		make_tree(self.root)
		self.slots = {(slot["rc"], slot["ident"]): slot for slot in rows.scan(self.root)}

	def tearDown(self):
		self.dir.cleanup()

	def test_quoted_and_numbered_and_named_lines(self):
		alpha = self.slots[("dll/win32/foo/foo.rc", "IDI_ALPHA")]
		self.assertEqual((alpha["group"], alpha["file"]), ("100", "dll/win32/foo/res/alpha.ico"))
		self.assertEqual(alpha["target"], "foo")
		self.assertTrue(alpha["built"])

	def test_hex_id_and_doubled_backslash(self):
		beta = self.slots[("dll/win32/foo/foo.rc", "0x10")]
		self.assertEqual((beta["group"], beta["file"]), ("16", "dll/win32/foo/res/beta.ico"))

	def test_header_define_in_hex(self):
		self.assertEqual(self.slots[("dll/win32/foo/foo.rc", "IDI_HAND")]["group"], "101")

	def test_named_group_stays_a_name(self):
		gamma = self.slots[("dll/win32/foo/foo.rc", "PD32_GAMMA")]
		self.assertIsNone(gamma["group"])
		self.assertEqual(gamma["ident"], "PD32_GAMMA")

	def test_unquoted_file_name(self):
		baz = self.slots[("dll/cpl/baz/baz.rc", "1")]
		self.assertEqual((baz["group"], baz["file"]), ("1", "dll/cpl/baz/baz.ico"))

	def test_a_dialog_icon_control_is_not_a_resource(self):
		self.assertEqual([slot for key, slot in self.slots.items() if key[0] == "dll/cpl/baz/baz.rc"].__len__(), 1)

	def test_path_relative_to_the_module_root_when_the_rc_is_in_a_subfolder(self):
		delta = self.slots[("dll/win32/foo/lang/en-US.rc", "IDI_FROM_LANG")]
		self.assertEqual(delta["file"], "dll/win32/foo/lang/res/delta.ico")
		(self.root / "dll/win32/foo/lang/res/delta.ico").unlink()
		again = {(s["rc"], s["ident"]): s for s in rows.scan(self.root)}
		self.assertEqual(again[("dll/win32/foo/lang/en-US.rc", "IDI_FROM_LANG")]["file"], "dll/win32/foo/res/delta.ico")

	def test_sdk_is_skipped(self):
		self.assertFalse([key for key in self.slots if key[0].startswith("sdk/")])


class Generate(unittest.TestCase):
	def setUp(self):
		self.dir = tempfile.TemporaryDirectory()
		self.root = Path(self.dir.name) / "tree"

	def tearDown(self):
		self.dir.cleanup()

	def build(self, icons, keep=""):
		return make_tree_with_map(self.root, icons, keep)

	def rows_of(self, text):
		import tomllib
		return {entry["to"]: entry for entry in tomllib.loads(text)["file"]}

	def test_rows_for_a_number_a_hex_number_and_a_name(self):
		tree = self.build([icon("alpha", "foo.dll", 100), icon("beta", "foo.dll", 16), icon("gamma", "foo.dll", "PD32_GAMMA"), icon("delta", "bar.exe", "IDI_BAR")])
		got = self.rows_of(generate(self.root, tree))
		self.assertEqual(got["dll/win32/foo/res/alpha.ico"]["from"], "desktop/icons/ico/alpha.ico")
		self.assertIn("dll/win32/foo/res/beta.ico", got)
		self.assertIn("dll/win32/foo/gamma.ico", got)
		self.assertEqual(got["base/applications/bar/bar.ico"]["module_licence"], "GPL-2.0-or-later")
		self.assertEqual(got["dll/win32/foo/res/alpha.ico"]["module_licence"], "LGPL-2.1-or-later")
		self.assertEqual(got["dll/win32/foo/res/alpha.ico"]["upstream_bytes"], 7)

	def test_rows_are_sorted_by_target_and_idempotent(self):
		tree = self.build([icon("delta", "bar.exe", "IDI_BAR"), icon("alpha", "foo.dll", 100)])
		text = generate(self.root, tree)
		self.assertLess(text.index("base/applications/bar/bar.ico"), text.index("dll/win32/foo/res/alpha.ico"))
		(self.root / "assets/afterglow/art.toml").write_text(text, encoding="utf-8")
		self.assertEqual(generate(self.root, tree), text)

	def test_hand_rows_stay_outside_the_fence_and_win(self):
		tree = self.build([icon("alpha", "foo.dll", 101)])
		text = generate(self.root, tree)
		self.assertEqual(text, ART)  # IDI_HAND is 101 and already has a hand row, so nothing is generated

	def test_a_group_the_tree_lacks_fails_by_name(self):
		tree = self.build([icon("alpha", "foo.dll", 999)])
		with self.assertRaisesRegex(rows.ToolError, "alpha: foo.dll 999 is not an ICON line"):
			generate(self.root, tree)

	def test_two_arts_for_one_file_fail_until_the_keep_list_names_the_winner(self):
		icons = [icon("alpha", "foo.dll", 100), icon("beta", "foo.dll", 100)]
		tree = self.build(icons)
		with self.assertRaisesRegex(rows.ToolError, "alpha, beta"):
			generate(self.root, tree)
		keep = '[[shared]]\nfile = "dll/win32/foo/res/alpha.ico"\nart = "beta"\n'
		(self.root / "assets/afterglow/icons-keep.toml").write_text(keep, encoding="utf-8")
		self.assertEqual(self.rows_of(generate(self.root, tree))["dll/win32/foo/res/alpha.ico"]["from"], "desktop/icons/ico/beta.ico")

	def test_a_module_missing_from_the_licence_table_fails(self):
		tree = self.build([icon("alpha", "foo.dll", 100)])
		(self.root / "assets/afterglow/module-licences.toml").write_text('[module]\n"base/applications/bar" = "GPL-2.0-or-later"\n', encoding="utf-8")
		with self.assertRaisesRegex(rows.ToolError, "module dll/win32/foo is not in"):
			generate(self.root, tree)

	def test_a_kept_file_gets_no_row(self):
		keep = '[[keep]]\nfile = "dll/win32/foo/res/alpha.ico"\nreason = "sweep"\nwave = "B"\n'
		tree = self.build([icon("alpha", "foo.dll", 100)], keep)
		self.assertEqual(generate(self.root, tree), ART)

	def test_an_art_the_pin_does_not_render_fails(self):
		tree = self.build([icon("zeta", "foo.dll", 100)])
		with self.assertRaisesRegex(rows.ToolError, "no desktop/icons/ico/zeta.ico in SHA256SUMS"):
			generate(self.root, tree)

	def test_a_missing_fence_fails(self):
		tree = self.build([icon("alpha", "foo.dll", 100)])
		(self.root / "assets/afterglow/art.toml").write_text("[source]\n", encoding="utf-8")
		with self.assertRaisesRegex(rows.ToolError, "BEGIN generated icon rows"):
			generate(self.root, tree)

	def test_a_module_that_is_not_built_is_skipped_without_an_error(self):
		tree = self.build([icon("alpha", "foo.dll", 100)])
		(self.root / "dll/win32/CMakeLists.txt").write_text("# add_subdirectory(foo)\n", encoding="utf-8")
		self.assertEqual(generate(self.root, tree), ART)


class Check(unittest.TestCase):
	def setUp(self):
		self.dir = tempfile.TemporaryDirectory()
		self.root = Path(self.dir.name) / "tree"
		make_tree(self.root)
		self.slots = rows.scan(self.root)

	def tearDown(self):
		self.dir.cleanup()

	def keep(self, *entries):
		return {"keep": [dict(zip(("file", "reason", "wave"), entry)) for entry in entries]}

	def everything(self):
		return [(slot["file"], "sweep", "B") for slot in self.slots if slot["file"] and slot["built"]]

	def test_a_full_keep_list_passes(self):
		problems, _ = checker.check_coverage(self.slots, set(), self.keep(*self.everything()), False)
		self.assertEqual(problems, [])

	def test_a_file_with_neither_a_row_nor_a_reason_fails(self):
		problems, _ = checker.check_coverage(self.slots, set(), self.keep(*self.everything()[1:]), False)
		self.assertEqual(len(problems), 1)
		self.assertIn("has no row", problems[0])

	def test_a_row_covers_a_file(self):
		everything = self.everything()
		problems, _ = checker.check_coverage(self.slots, {everything[0][0]}, self.keep(*everything[1:]), False)
		self.assertEqual(problems, [])

	def test_an_entry_for_a_file_that_has_a_row_is_stale(self):
		everything = self.everything()
		problems, _ = checker.check_coverage(self.slots, {everything[0][0]}, self.keep(*everything), False)
		self.assertEqual(len(problems), 1)
		self.assertIn("has a row", problems[0])

	def test_an_entry_for_a_file_no_icon_line_names_is_stale(self):
		problems, _ = checker.check_coverage(self.slots, set(), self.keep(*self.everything(), ("nowhere.ico", "empty", None)), False)
		self.assertEqual(len(problems), 1)
		self.assertIn("not an icon file", problems[0])

	def test_an_unknown_reason_and_a_sweep_without_a_wave_fail(self):
		everything = self.everything()
		listed = [(everything[0][0], "later", None), (everything[1][0], "sweep", None), *everything[2:]]
		problems, _ = checker.check_coverage(self.slots, set(), self.keep(*listed), False)
		self.assertEqual(len(problems), 2)

	def test_strict_fails_on_any_sweep_entry(self):
		problems, _ = checker.check_coverage(self.slots, set(), self.keep(*self.everything()), True)
		self.assertEqual(len(problems), len(self.everything()))

	def test_a_file_listed_twice_fails(self):
		everything = self.everything()
		problems, _ = checker.check_coverage(self.slots, set(), self.keep(*everything, everything[0]), False)
		self.assertTrue(any("listed twice" in problem for problem in problems))

	def test_the_budget_catches_a_big_file_and_a_big_module(self):
		art = self.root / "dll/win32/foo/res/alpha.ico"
		art.write_bytes(b"x" * 70000)
		files = {slot["file"]: [slot] for slot in self.slots if slot["file"]}
		manifest_rows = [{"to": "dll/win32/foo/res/alpha.ico", "upstream_bytes": 1000}]
		problems, lines = checker.check_budget(self.root, manifest_rows, files)
		joined = "\n".join(problems)
		self.assertIn("byte limit for one icon file", joined)
		self.assertIn("dll/win32/foo: icon bytes grew", joined)
		self.assertIn("in total", joined)
		self.assertTrue(lines[-1].startswith("| **Total**"))

	def test_a_module_may_grow_to_16_kib_an_icon(self):
		art = self.root / "dll/win32/foo/res/alpha.ico"
		art.write_bytes(b"x" * 3000)
		files = {slot["file"]: [slot] for slot in self.slots if slot["file"]}
		problems, _ = checker.check_budget(self.root, [{"to": "dll/win32/foo/res/alpha.ico", "upstream_bytes": 1000}], files)
		self.assertFalse(any("dll/win32/foo: icon bytes grew" in problem for problem in problems))

	def test_the_icon_budget_leaves_bitmap_rows_to_check_bitmaps(self):
		art = self.root / "dll/win32/foo/res/alpha.ico"
		art.write_bytes(b"x" * 1040)
		(self.root / "dll/win32/foo/res/panel.bmp").write_bytes(b"x" * 300000)
		files = {slot["file"]: [slot] for slot in self.slots if slot["file"]}
		manifest_rows = [{"to": "dll/win32/foo/res/alpha.ico", "upstream_bytes": 1000}, {"to": "dll/win32/foo/res/panel.bmp", "upstream_bytes": 1000}]
		problems, lines = checker.check_budget(self.root, manifest_rows, files)
		self.assertEqual(problems, [])
		self.assertIn("| 1 | 1000 | 1040 |", lines[-1])

	def test_the_budget_passes_inside_the_limits(self):
		art = self.root / "dll/win32/foo/res/alpha.ico"
		art.write_bytes(b"x" * 1040)
		files = {slot["file"]: [slot] for slot in self.slots if slot["file"]}
		problems, _ = checker.check_budget(self.root, [{"to": "dll/win32/foo/res/alpha.ico", "upstream_bytes": 1000}], files)
		self.assertEqual(problems, [])

	def test_the_coverage_table_counts_rows_and_reasons(self):
		files = {slot["file"]: [slot] for slot in self.slots if slot["file"]}
		everything = self.everything()
		table = checker.coverage_table(self.slots, files, {everything[0][0]}, self.keep(*everything[1:]))
		self.assertIn("| **Total** |", table)
		self.assertIn("sweep", table)


if __name__ == "__main__":
	unittest.main()
