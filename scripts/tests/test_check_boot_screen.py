#!/usr/bin/env python3
# Tests for scripts/check-boot-screen.py: the RLE4 decoder, the layout checks on a copy of the tree and the PE resource reader.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import contextlib
import importlib.util
import io
import re
import shutil
import struct
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
SCRIPT = REPO / "scripts" / "check-boot-screen.py"
spec = importlib.util.spec_from_file_location("check_boot_screen", SCRIPT)
cbs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cbs)

INBV_FILES = ("bootanim.c", "logo.h")
BITMAPS = ("logo", "logo_xmas", "progress", "copyright", "afterglow_copyright", "line", "shutdown")


def copy_tree(destination):
	"""Copy the few files the check reads into a temporary repository."""
	inbv = destination / cbs.INBV
	(inbv / "resources").mkdir(parents=True)
	for name in INBV_FILES:
		shutil.copy(REPO / cbs.INBV / name, inbv / name)
	for name in BITMAPS:
		shutil.copy(REPO / cbs.RESOURCES / f"{name}.bmp", inbv / "resources" / f"{name}.bmp")
	(destination / "ntoskrnl" / "include").mkdir(parents=True)
	shutil.copy(REPO / "ntoskrnl" / "include" / "resource.h", destination / "ntoskrnl" / "include" / "resource.h")


def run(*args):
	out, err = io.StringIO(), io.StringIO()
	with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
		code = cbs.main(list(args))
	return code, out.getvalue(), err.getvalue()


def make_pe(resources):
	"""A minimal PE32 with one .rsrc section holding RT_BITMAP resources, {id: bytes}."""
	ids = sorted(resources)
	# Layout inside .rsrc: root dir, the type 2 directory, one language dir per id, then data entries, then data.
	root = 0
	type_dir = 16 + 8
	lang_dirs = type_dir + 16 + 8 * len(ids)
	entries = lang_dirs + (16 + 8) * len(ids)
	data_start = entries + 16 * len(ids)
	# root -> type 2 -> the ids -> one language directory each -> a data entry.
	blob = bytearray(data_start)
	struct.pack_into("<IIHHHH", blob, root, 0, 0, 0, 0, 0, 1)
	struct.pack_into("<II", blob, root + 16, 2, 0x80000000 | type_dir)
	struct.pack_into("<IIHHHH", blob, type_dir, 0, 0, 0, 0, 0, len(ids))
	for n, identifier in enumerate(ids):
		struct.pack_into("<II", blob, type_dir + 16 + 8 * n, identifier, 0x80000000 | (lang_dirs + 24 * n))
	for n in range(len(ids)):
		lang = lang_dirs + 24 * n
		struct.pack_into("<IIHHHH", blob, lang, 0, 0, 0, 0, 0, 1)
		struct.pack_into("<II", blob, lang + 16, 0x409, entries + 16 * n)
	rsrc_rva = 0x1000
	raw_pointer = 0x400
	payload = bytearray()
	for n, identifier in enumerate(ids):
		struct.pack_into("<IIII", blob, entries + 16 * n, rsrc_rva + data_start + len(payload), len(resources[identifier]), 0, 0)
		payload += resources[identifier]
		payload += b"\0" * (-len(payload) % 4)
	section = bytes(blob) + bytes(payload)
	header = bytearray(raw_pointer)
	header[:2] = b"MZ"
	struct.pack_into("<I", header, 0x3C, 0x80)
	pe = 0x80
	header[pe:pe + 4] = b"PE\0\0"
	struct.pack_into("<H", header, pe + 6, 1)
	struct.pack_into("<H", header, pe + 20, 224)
	optional = pe + 24
	struct.pack_into("<H", header, optional, 0x10B)
	struct.pack_into("<II", header, optional + 96 + 2 * 8, rsrc_rva, len(section))
	struct.pack_into("<8sIIII", header, optional + 224, b".rsrc", len(section), rsrc_rva, len(section), raw_pointer)
	return bytes(header) + section


class Rle4Tests(unittest.TestCase):
	def test_encoded_and_absolute_runs_and_delta(self):
		# Bottom row: 3 pixels of 1/2/1, then EOL; next row: absolute 4 pixels 3,4,5,6, EOL; EOB.
		data = bytes([3, 0x12, 0, 0, 0, 4, 0x34, 0x56, 0, 0, 0, 1])
		rows = cbs.decode_rle4(data, 4, 2)
		self.assertEqual(rows[0], [1, 2, 1, 0])
		self.assertEqual(rows[1], [3, 4, 5, 6])

	def test_delta_moves_the_cursor(self):
		data = bytes([0, 2, 2, 1, 2, 0x77, 0, 1])
		rows = cbs.decode_rle4(data, 4, 2)
		self.assertEqual(rows[1], [0, 0, 7, 7])

	def test_odd_absolute_run_is_word_aligned(self):
		# Absolute run of 3 pixels takes 2 bytes and one pad byte.
		data = bytes([0, 3, 0x12, 0x30, 0, 0, 0, 1])
		self.assertEqual(cbs.decode_rle4(data, 3, 1)[0], [1, 2, 3])


class ShownTests(unittest.TestCase):
	def test_dac_rule(self):
		self.assertEqual(cbs.shown(0), 0)
		self.assertEqual(cbs.shown(4), 7)
		self.assertEqual(cbs.shown(8), 8)
		self.assertEqual(cbs.shown(255), 255)


class LayoutTests(unittest.TestCase):
	def setUp(self):
		self.tmp = tempfile.TemporaryDirectory()
		self.addCleanup(self.tmp.cleanup)
		self.root = Path(self.tmp.name)
		copy_tree(self.root)

	def test_the_real_tree_passes(self):
		code, out, err = run("--root", str(REPO))
		self.assertEqual(code, 0, err)
		self.assertIn("the shutdown message is 16 px below the logo", out)
		self.assertIn("afterglow copyright (465, 434, 153, 26) is on screen", out)
		self.assertIn("afterglow copyright does not meet the copyright", out)

	def test_stock_shutdown_constants_fail(self):
		path = self.root / cbs.INBV / "logo.h"
		text = path.read_text(encoding="utf-8")
		for name, stock in (("LOGO_LEFT", 225), ("LOGO_TOP", 114), ("MSG_TOP", 354)):
			text = re.sub(rf"(VID_SHUTDOWN_{name}\s+)\d+", rf"\g<1>{stock}", text)
		path.write_text(text, encoding="utf-8")
		code, _out, err = run("--root", str(self.root))
		self.assertEqual(code, 1)
		self.assertIn("intersects logo", err)

	def test_logo_off_screen_fails(self):
		path = self.root / cbs.INBV / "logo.h"
		path.write_text(path.read_text(encoding="utf-8").replace("VID_SHUTDOWN_LOGO_LEFT    113", "VID_SHUTDOWN_LOGO_LEFT    300"), encoding="utf-8")
		code, _out, err = run("--root", str(self.root))
		self.assertEqual(code, 1)
		self.assertIn("runs off", err)

	def test_changed_bootanim_call_fails(self):
		path = self.root / cbs.INBV / "bootanim.c"
		path.write_text(path.read_text(encoding="utf-8", errors="replace").replace("0, 0, 0, 34);", "0, 0, 0, 40);"), encoding="utf-8")
		code, _out, err = run("--root", str(self.root))
		self.assertEqual(code, 1)
		self.assertIn("changed upstream", err)

	def test_moved_afterglow_call_fails(self):
		path = self.root / cbs.INBV / "bootanim.c"
		text = path.read_text(encoding="utf-8", errors="replace")
		self.assertIn("0, 0, 22, 20);", text)
		path.write_text(text.replace("0, 0, 22, 20);", "0, 0, 22, 120);"), encoding="utf-8")
		code, _out, err = run("--root", str(self.root))
		self.assertEqual(code, 1)
		self.assertIn("Afterglow's copyright is at the bottom right", err)

	def test_a_wide_afterglow_bitmap_meets_reactos_copyright(self):
		path = self.root / cbs.RESOURCES / "afterglow_copyright.bmp"
		data = bytearray(path.read_bytes())
		struct.pack_into("<i", data, 18, 460)  # header only: the layout reads sizes from the headers
		path.write_bytes(bytes(data))
		code, _out, err = run("--root", str(self.root))
		self.assertEqual(code, 1)
		self.assertIn("afterglow copyright (158, 434, 460, 26) overlaps the copyright", err)

	def test_a_tall_afterglow_bitmap_meets_the_logo(self):
		path = self.root / cbs.RESOURCES / "afterglow_copyright.bmp"
		data = bytearray(path.read_bytes())
		struct.pack_into("<i", data, 22, 100)  # 100 rows high: its top is at y 360, inside the logo's rows
		path.write_bytes(bytes(data))
		code, _out, err = run("--root", str(self.root))
		self.assertEqual(code, 1)
		self.assertIn("afterglow copyright (465, 360, 153, 100) overlaps the boot logo", err)

	def test_afterglow_bitmap_with_another_palette_fails(self):
		path = self.root / cbs.RESOURCES / "afterglow_copyright.bmp"
		data = bytearray(path.read_bytes())
		data[14 + 40 + 4 * 15] ^= 0x40  # one channel of palette entry 15
		path.write_bytes(bytes(data))
		code, _out, err = run("--root", str(self.root))
		self.assertEqual(code, 1)
		self.assertIn("palette differs from the logo's", err)

	def test_afterglow_bitmap_must_be_rle4(self):
		path = self.root / cbs.RESOURCES / "afterglow_copyright.bmp"
		data = bytearray(path.read_bytes())
		struct.pack_into("<H", data, 28, 8)  # 8 bpp
		path.write_bytes(bytes(data))
		code, _out, err = run("--root", str(self.root))
		self.assertEqual(code, 1)
		self.assertIn("afterglow_copyright.bmp: bpp 8", err)

	def test_the_christmas_logo_is_checked(self):
		code, out, err = run("--root", str(REPO))
		self.assertEqual(code, 0, err)
		self.assertIn("logo_xmas.bmp: the logo's size (414 x 366)", out)
		self.assertIn("progress frame lies on index 0 of logo_xmas.bmp", out)
		self.assertIn("the Christmas window is 20 to 31 December", out)

	def test_a_christmas_logo_of_another_size_fails(self):
		path = self.root / cbs.RESOURCES / "logo_xmas.bmp"
		shutil.copy(REPO / cbs.RESOURCES / "copyright.bmp", path)
		code, _out, err = run("--root", str(self.root))
		self.assertEqual(code, 1)
		self.assertIn("logo_xmas.bmp:", err)

	def test_a_christmas_logo_with_another_backdrop_fails(self):
		path = self.root / cbs.RESOURCES / "logo_xmas.bmp"
		data = bytearray(path.read_bytes())
		data[54] ^= 0x40  # palette entry 0, the backdrop the copyright bitmaps and the progress box use
		path.write_bytes(bytes(data))
		code, _out, err = run("--root", str(self.root))
		self.assertEqual(code, 1)
		self.assertIn("differs from the logo's at index 0 or 15", err)

	def test_a_moved_christmas_window_fails(self):
		path = self.root / cbs.INBV / "bootanim.c"
		path.write_text(path.read_text().replace("(20 <= Time.Day)", "(25 <= Time.Day)"))
		code, _out, err = run("--root", str(self.root))
		self.assertEqual(code, 1)
		self.assertIn("the Christmas window is 20 to 31 December", err)

	def test_wrong_logo_format_fails(self):
		path = self.root / cbs.RESOURCES / "logo.bmp"
		shutil.copy(REPO / cbs.RESOURCES / "copyright.bmp", path)
		code, _out, err = run("--root", str(self.root))
		self.assertEqual(code, 1)
		self.assertIn("logo.bmp: bpp", err)


class KernelTests(unittest.TestCase):
	def setUp(self):
		self.tmp = tempfile.TemporaryDirectory()
		self.addCleanup(self.tmp.cleanup)
		self.root = Path(self.tmp.name)
		copy_tree(self.root)
		self.logo = (self.root / cbs.RESOURCES / "logo.bmp").read_bytes()[14:]
		self.reactos_copyright = (self.root / cbs.RESOURCES / "copyright.bmp").read_bytes()[14:]
		self.ours = (self.root / cbs.RESOURCES / "afterglow_copyright.bmp").read_bytes()[14:]
		self.xmas = (self.root / cbs.RESOURCES / "logo_xmas.bmp").read_bytes()[14:]

	def resources(self, **changes):
		resources = {5: self.logo, 13: self.logo, 19: self.xmas, 22: self.reactos_copyright, 23: self.ours}
		resources.update({int(key[1:]): value for key, value in changes.items()})
		return resources

	def kernel(self, resources):
		path = self.root / "ntoskrnl.exe"
		path.write_bytes(make_pe(resources))
		return str(path)

	def test_all_four_resources_match(self):
		code, out, err = run("--root", str(self.root), "--kernel", self.kernel(self.resources()))
		self.assertEqual(code, 0, err)
		self.assertIn("RT_BITMAP 13 (IDB_SERVER_LOGO) equals logo.bmp", out)
		self.assertIn("RT_BITMAP 22 (IDB_COPYRIGHT, ReactOS's own) equals copyright.bmp", out)
		self.assertIn("RT_BITMAP 23 (IDB_AFTERGLOW_COPYRIGHT) equals afterglow_copyright.bmp", out)

	def test_the_christmas_logo_must_be_in_the_kernel_while_the_switch_is_defined(self):
		code, out, err = run("--root", str(self.root), "--kernel", self.kernel(self.resources()))
		self.assertEqual(code, 0, err)
		self.assertIn("RT_BITMAP 19 (IDB_LOGO_XMAS) equals logo_xmas.bmp", out)
		resources = self.resources()
		del resources[19]
		code, _out, err = run("--root", str(self.root), "--kernel", self.kernel(resources))
		self.assertEqual(code, 1)
		self.assertIn("RT_BITMAP 19 (IDB_LOGO_XMAS)", err)
		code, _out, err = run("--root", str(self.root), "--kernel", self.kernel(self.resources(r19=self.xmas[:-1] + b"\xff")))
		self.assertEqual(code, 1)
		self.assertIn("logo_xmas.bmp", err)

	def test_without_the_switch_the_christmas_logo_is_not_required(self):
		header = self.root / "ntoskrnl" / "include" / "resource.h"
		header.write_text(re.sub(r"^#define AFTERGLOW_XMAS_LOGO\s*$", "", header.read_text(), flags=re.M))
		resources = self.resources()
		del resources[19]
		code, out, err = run("--root", str(self.root), "--kernel", self.kernel(resources))
		self.assertEqual(code, 0, err)
		self.assertNotIn("IDB_LOGO_XMAS", out)

	def test_stale_resource_fails(self):
		code, _out, err = run("--root", str(self.root), "--kernel", self.kernel(self.resources(r13=self.logo[:-1] + b"\xff")))
		self.assertEqual(code, 1)
		self.assertIn("RT_BITMAP 13", err)
		self.assertIn("stale build", err)

	def test_missing_resource_fails(self):
		resources = self.resources()
		del resources[13]
		code, _out, err = run("--root", str(self.root), "--kernel", self.kernel(resources))
		self.assertEqual(code, 1)
		self.assertIn("resource id 13 not found", err)

	def test_kernel_without_afterglow_copyright_fails(self):
		resources = self.resources()
		del resources[23]
		code, _out, err = run("--root", str(self.root), "--kernel", self.kernel(resources))
		self.assertEqual(code, 1)
		self.assertIn("RT_BITMAP 23 (IDB_AFTERGLOW_COPYRIGHT)", err)
		self.assertIn("resource id 23 not found", err)

	def test_stale_afterglow_copyright_fails(self):
		code, _out, err = run("--root", str(self.root), "--kernel", self.kernel(self.resources(r23=self.ours[:-1] + b"\xff")))
		self.assertEqual(code, 1)
		self.assertIn("RT_BITMAP 23", err)
		self.assertIn("afterglow_copyright.bmp", err)

	def test_a_changed_reactos_copyright_fails(self):
		code, _out, err = run("--root", str(self.root), "--kernel", self.kernel(self.resources(r22=self.reactos_copyright[:-1] + b"\xff")))
		self.assertEqual(code, 1)
		self.assertIn("RT_BITMAP 22 (IDB_COPYRIGHT, ReactOS's own)", err)

	def test_not_a_pe_file_is_a_usage_failure(self):
		path = self.root / "junk.exe"
		path.write_bytes(b"not a pe file")
		code, _out, err = run("--root", str(self.root), "--kernel", str(path))
		self.assertEqual(code, 1)
		self.assertIn("not a PE file", err)


if __name__ == "__main__":
	unittest.main()
