# Unit tests for the bitmap side of scripts/icon-rows.py and for scripts/check-bitmaps.py, on a small fake tree and a fake icon map (no network, no git).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Run: python3 -m unittest discover -s scripts/tests -v

import importlib.util
import json
import tempfile
import tomllib
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent


def load(name):
	spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / f"{name}.py")
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


rows = load("icon-rows")
checker = load("check-bitmaps")

SUMS = "".join(f"{'0' * 64}  {name}\n" for name in ("bmp/panel.bmp", "bmp/strip.bmp", "bmp/glyph.bmp", "go.bmp", "ico/alpha.ico"))
ART = """[source]
repo = "a/b"
commit = "{0}"
tar_sha256 = "{1}"

[[file]]
from = "desktop/x/hand.bmp"
to = "dll/win32/foo/res/hand.bmp"
upstream_sha256 = "{1}"
licence = "Apache-2.0 OR MIT"
module_licence = "GPL-2.0-or-later"

# BEGIN generated icon rows

# END generated icon rows

# BEGIN generated bitmap rows

# END generated bitmap rows
""".format("a" * 40, "b" * 64)
LICENCES = '[module]\n"dll/win32/foo" = "LGPL-2.1-or-later"\n"base/applications/bar" = "GPL-2.0-or-later"\n'
FOO_RC = """#include "resource.h"
/* IDB_COMMENTED BITMAP "res/commented.bmp" */
IDB_PANEL BITMAP "res/panel.bmp"
20 BITMAP DISCARDABLE "res\\\\strip.bmp"
IDB_HAND BITMAP "res/hand.bmp"
IDB_GO_A BITMAP "res/go_a.bmp"
IDB_GO_B BITMAP "res/go_b.bmp"
IDB_OTHER BITMAP "res/other.bmp"
160 AVI "res/copy.avi"
IDI_ICON ICON "res/alpha.ico"
"""


def make_tree(root):
	def put(path, text=""):
		target = root / path
		target.parent.mkdir(parents=True, exist_ok=True)
		target.write_text(text, encoding="utf-8")
	put("CMakeLists.txt", "add_subdirectory(dll)\nadd_subdirectory(base)\nadd_subdirectory(media)\nadd_subdirectory(sdk)\n")
	put("dll/CMakeLists.txt", "add_subdirectory(win32)\n")
	put("dll/win32/CMakeLists.txt", "add_subdirectory(foo)\n")
	put("dll/win32/foo/CMakeLists.txt", "add_library(foo MODULE foo.c foo.rc)\n")
	put("dll/win32/foo/foo.rc", FOO_RC)
	put("dll/win32/foo/resource.h", "#define IDB_PANEL 10\n#define IDB_GLYPH 30\n")
	for name in ("panel", "strip", "hand", "go_a", "go_b", "other", "commented"):
		put(f"dll/win32/foo/res/{name}.bmp", "x")
	put("dll/win32/foo/res/copy.avi", "x")
	put("dll/win32/foo/res/alpha.ico", "x")
	put("base/CMakeLists.txt", "add_subdirectory(applications)\n")
	put("base/applications/CMakeLists.txt", "add_subdirectory(bar)\n")
	put("base/applications/bar/CMakeLists.txt", "add_executable(bar WIN32 bar.c bar.rc)\n")
	put("base/applications/bar/bar.rc", 'IDB_GLYPH BITMAP "glyph.bmp"\n')
	put("base/applications/bar/glyph.bmp", "x")
	put("media/CMakeLists.txt", "add_subdirectory(themes)\n")
	put("media/themes/CMakeLists.txt", "add_library(theme MODULE theme.rc)\n")
	put("media/themes/theme.rc", 'NORMAL_BMP BITMAP "bitmaps/normal.bmp"\n')
	put("media/themes/bitmaps/normal.bmp", "x")
	put("sdk/ignored.rc", '1 BITMAP "no.bmp"\n')
	put("assets/afterglow/art.toml", ART)
	put("assets/afterglow/module-licences.toml", LICENCES)


def make_tree_with_map(root, bitmaps, keep=""):
	make_tree(root)
	tree = root.parent / (root.name + "-art")
	(tree / "desktop/icons").mkdir(parents=True, exist_ok=True)
	(tree / "desktop/icons/map.json").write_text(json.dumps({"icons": [], "bitmaps": bitmaps}), encoding="utf-8")
	(tree / "desktop/icons/SHA256SUMS").write_text(SUMS, encoding="utf-8")
	if keep:
		(root / "assets/afterglow/bitmaps-keep.toml").write_text(keep, encoding="utf-8")
	return tree


def bitmap(file, module, resource, name=None):
	return {"id": Path(file).stem, "bitmap": file, "module": module, "resource": resource, "name": name}


def generate(root, tree):
	return rows.generate(root, tree, upstream=lambda target: ("c" * 64, 7))


def bitmap_rows(text):
	block = rows.split_block(text, rows.BITMAP_BEGIN, rows.BITMAP_END)[1]
	return {entry["to"]: entry for entry in tomllib.loads(block).get("file", [])}


class Scan(unittest.TestCase):
	def setUp(self):
		self.dir = tempfile.TemporaryDirectory()
		self.root = Path(self.dir.name) / "tree"
		make_tree(self.root)
		self.slots = {(slot["rc"], slot["ident"]): slot for slot in rows.scan(self.root, ("BITMAP", "AVI"))}

	def tearDown(self):
		self.dir.cleanup()

	def test_a_named_a_numbered_and_a_discardable_bitmap(self):
		panel = self.slots[("dll/win32/foo/foo.rc", "IDB_PANEL")]
		self.assertEqual((panel["kind"], panel["group"], panel["file"]), ("BITMAP", "10", "dll/win32/foo/res/panel.bmp"))
		strip = self.slots[("dll/win32/foo/foo.rc", "20")]
		self.assertEqual((strip["group"], strip["file"]), ("20", "dll/win32/foo/res/strip.bmp"))

	def test_an_avi_line_is_an_avi_slot(self):
		avi = self.slots[("dll/win32/foo/foo.rc", "160")]
		self.assertEqual((avi["kind"], avi["file"]), ("AVI", "dll/win32/foo/res/copy.avi"))

	def test_a_commented_out_line_is_not_a_slot(self):
		self.assertNotIn(("dll/win32/foo/foo.rc", "IDB_COMMENTED"), self.slots)

	def test_the_default_scan_still_finds_icons_only(self):
		kinds = {slot["kind"] for slot in rows.scan(self.root)}
		self.assertEqual(kinds, {"ICON"})

	def test_the_stock_themes_and_the_sdk_are_skipped(self):
		self.assertFalse([key for key in self.slots if key[0].startswith(("media/themes/", "sdk/"))])


class Generate(unittest.TestCase):
	def setUp(self):
		self.dir = tempfile.TemporaryDirectory()
		self.root = Path(self.dir.name) / "tree"

	def tearDown(self):
		self.dir.cleanup()

	def build(self, bitmaps, keep=""):
		return make_tree_with_map(self.root, bitmaps, keep)

	def test_rows_for_a_resource_number_and_a_name_with_the_bmp_prefix_added_for_a_bare_name(self):
		tree = self.build([bitmap("bmp/panel.bmp", "foo.dll", 10), bitmap("bmp/strip.bmp", "foo.dll", 20), bitmap("go.bmp", "foo.dll", None, "IDB_GO_A"), bitmap("bmp/glyph.bmp", "bar.exe", None, "IDB_GLYPH")])
		got = bitmap_rows(generate(self.root, tree))
		self.assertEqual(got["dll/win32/foo/res/panel.bmp"]["from"], "desktop/icons/bmp/panel.bmp")
		self.assertEqual(got["dll/win32/foo/res/strip.bmp"]["from"], "desktop/icons/bmp/strip.bmp")
		self.assertEqual(got["dll/win32/foo/res/go_a.bmp"]["from"], "desktop/icons/go.bmp")
		self.assertEqual(got["base/applications/bar/glyph.bmp"]["module_licence"], "GPL-2.0-or-later")
		self.assertEqual(got["dll/win32/foo/res/panel.bmp"]["module_licence"], "LGPL-2.1-or-later")
		self.assertEqual(got["dll/win32/foo/res/panel.bmp"]["upstream_bytes"], 7)

	def test_rows_are_sorted_by_target_and_idempotent(self):
		tree = self.build([bitmap("bmp/strip.bmp", "foo.dll", 20), bitmap("bmp/glyph.bmp", "bar.exe", None, "IDB_GLYPH")])
		text = generate(self.root, tree)
		self.assertLess(text.index("base/applications/bar/glyph.bmp"), text.index("dll/win32/foo/res/strip.bmp"))
		(self.root / "assets/afterglow/art.toml").write_text(text, encoding="utf-8")
		self.assertEqual(generate(self.root, tree), text)

	def test_a_map_entry_another_folder_renders_is_left_to_its_hand_row(self):
		tree = self.build([bitmap("about-banner.bmp", "foo.dll", 10)])
		self.assertEqual(generate(self.root, tree), ART)

	def test_a_hand_row_wins_over_a_generated_one(self):
		tree = self.build([bitmap("bmp/glyph.bmp", "foo.dll", None, "IDB_HAND")])
		self.assertEqual(generate(self.root, tree), ART)

	def test_a_kept_file_gets_no_row(self):
		keep = '[[keep]]\nfile = "dll/win32/foo/res/panel.bmp"\nreason = "sweep"\npackage = "B"\n'
		tree = self.build([bitmap("bmp/panel.bmp", "foo.dll", 10)], keep)
		self.assertEqual(generate(self.root, tree), ART)

	def test_a_resource_the_tree_lacks_fails_by_name(self):
		tree = self.build([bitmap("bmp/panel.bmp", "foo.dll", 999)])
		with self.assertRaisesRegex(rows.ToolError, "panel: foo.dll 999 is not a BITMAP line"):
			generate(self.root, tree)

	def test_a_bmp_art_the_pin_does_not_render_fails(self):
		tree = self.build([bitmap("bmp/missing.bmp", "foo.dll", 10)])
		with self.assertRaisesRegex(rows.ToolError, "no desktop/icons/bmp/missing.bmp in SHA256SUMS"):
			generate(self.root, tree)

	def test_two_arts_for_one_file_fail_until_the_keep_list_names_the_winner(self):
		tree = self.build([bitmap("bmp/panel.bmp", "foo.dll", 10), bitmap("bmp/strip.bmp", "foo.dll", 10)])
		with self.assertRaisesRegex(rows.ToolError, "panel, strip"):
			generate(self.root, tree)
		keep = '[[shared]]\nfile = "dll/win32/foo/res/panel.bmp"\nart = "strip"\n'
		(self.root / "assets/afterglow/bitmaps-keep.toml").write_text(keep, encoding="utf-8")
		self.assertEqual(bitmap_rows(generate(self.root, tree))["dll/win32/foo/res/panel.bmp"]["from"], "desktop/icons/bmp/strip.bmp")

	def test_a_missing_bitmap_fence_fails(self):
		tree = self.build([bitmap("bmp/panel.bmp", "foo.dll", 10)])
		(self.root / "assets/afterglow/art.toml").write_text(ART.replace("# BEGIN generated bitmap rows", "").replace("# END generated bitmap rows", ""), encoding="utf-8")
		with self.assertRaisesRegex(rows.ToolError, "BEGIN generated bitmap rows"):
			generate(self.root, tree)

	def test_a_map_without_bitmaps_leaves_the_bitmap_block_alone(self):
		tree = self.build([])
		self.assertEqual(generate(self.root, tree), ART)


class Check(unittest.TestCase):
	def setUp(self):
		self.dir = tempfile.TemporaryDirectory()
		self.root = Path(self.dir.name) / "tree"
		make_tree(self.root)
		self.slots = rows.scan(self.root, ("BITMAP", "AVI"))

	def tearDown(self):
		self.dir.cleanup()

	def keep(self, *entries):
		return {"keep": [dict(zip(("file", "reason", "package"), entry)) for entry in entries]}

	def everything(self):
		return sorted({(slot["file"], "sweep", "B") for slot in self.slots if slot["file"] and slot["built"]})

	def test_a_full_keep_list_passes(self):
		problems, _ = checker.check_coverage(self.slots, set(), self.keep(*self.everything()), False)
		self.assertEqual(problems, [])

	def test_the_avi_file_needs_a_reason_too(self):
		listed = [entry for entry in self.everything() if not entry[0].endswith(".avi")]
		problems, _ = checker.check_coverage(self.slots, set(), self.keep(*listed), False)
		self.assertEqual(len(problems), 1)
		self.assertIn("copy.avi", problems[0])
		self.assertIn("bitmaps-keep.toml", problems[0])

	def test_a_row_covers_a_file_and_makes_its_entry_stale(self):
		everything = self.everything()
		problems, _ = checker.check_coverage(self.slots, {everything[0][0]}, self.keep(*everything[1:]), False)
		self.assertEqual(problems, [])
		problems, _ = checker.check_coverage(self.slots, {everything[0][0]}, self.keep(*everything), False)
		self.assertEqual(len(problems), 1)
		self.assertIn("has a row", problems[0])

	def test_the_reasons_are_the_bitmap_ones(self):
		everything = self.everything()
		listed = [(everything[0][0], "empty", None), (everything[1][0], "legacy", None), *everything[2:]]
		problems, _ = checker.check_coverage(self.slots, set(), self.keep(*listed), False)
		self.assertEqual(len(problems), 1)
		self.assertIn("'empty'", problems[0])

	def test_a_sweep_entry_needs_a_package_and_strict_fails_it(self):
		everything = self.everything()
		problems, _ = checker.check_coverage(self.slots, set(), self.keep((everything[0][0], "sweep", None), *everything[1:]), False)
		self.assertEqual(len(problems), 1)
		self.assertIn("needs a `package`", problems[0])
		problems, _ = checker.check_coverage(self.slots, set(), self.keep(*everything), True)
		self.assertEqual(len(problems), len(everything))

	def test_an_entry_for_a_file_no_line_names_is_stale(self):
		problems, _ = checker.check_coverage(self.slots, set(), self.keep(*self.everything(), ("nowhere.bmp", "unused", None)), False)
		self.assertEqual(len(problems), 1)
		self.assertIn("not a bitmap or AVI file", problems[0])

	def test_the_budget_catches_a_big_file_and_a_big_total(self):
		target = self.root / "dll/win32/foo/res/panel.bmp"
		target.write_bytes(b"x" * 600000)
		files = {slot["file"]: [slot] for slot in self.slots if slot["file"]}
		problems, lines = checker.check_budget(self.root, [{"to": "dll/win32/foo/res/panel.bmp", "upstream_bytes": 1000}], files)
		joined = "\n".join(problems)
		self.assertIn("byte limit for one bitmap file", joined)
		self.assertIn("dll/win32/foo: bitmap bytes grew", joined)
		self.assertIn("in total", joined)
		self.assertTrue(lines[-1].startswith("| **Total**"))

	def test_a_module_may_grow_to_128_kib_a_file_but_the_total_still_counts(self):
		target = self.root / "dll/win32/foo/res/panel.bmp"
		target.write_bytes(b"x" * 100000)
		files = {slot["file"]: [slot] for slot in self.slots if slot["file"]}
		problems, _ = checker.check_budget(self.root, [{"to": "dll/win32/foo/res/panel.bmp", "upstream_bytes": 1000}], files)
		self.assertFalse(any("dll/win32/foo: bitmap bytes grew" in problem for problem in problems))
		self.assertTrue(any("in total" in problem for problem in problems))

	def test_the_budget_passes_inside_the_limits_and_ignores_rows_with_no_recorded_size(self):
		target = self.root / "dll/win32/foo/res/panel.bmp"
		target.write_bytes(b"x" * 1100)
		files = {slot["file"]: [slot] for slot in self.slots if slot["file"]}
		manifest_rows = [{"to": "dll/win32/foo/res/panel.bmp", "upstream_bytes": 1000}, {"to": "dll/win32/foo/res/hand.bmp"}]
		problems, _ = checker.check_budget(self.root, manifest_rows, files)
		self.assertEqual(problems, [])


if __name__ == "__main__":
	unittest.main()
