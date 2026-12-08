#!/usr/bin/env python3
# Tests that the window manager updates the visible region of a cache DC another process is using, so a frame is clipped to the windows in front of it (SHELL-141, SHELL-142).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
NTGDI = REPO / "win32ss" / "gdi" / "ntgdi"
WINDC = (REPO / "win32ss" / "user" / "ntuser" / "windc.c").read_text(encoding="utf-8", errors="replace")
GDIOBJ = (NTGDI / "gdiobj.c").read_text(encoding="utf-8", errors="replace")
CLIPRGN = (NTGDI / "cliprgn.c").read_text(encoding="utf-8", errors="replace")


def function(src, signature):
	"""The body of the function that starts with signature, up to the next function at column 0."""
	start = src.index(signature)
	end = re.compile(r"\n}\n").search(src, start)
	return src[start:end.end()]


class FrameClip(unittest.TestCase):
	def test_the_lock_can_ignore_the_owning_process(self):
		body = function(GDIOBJ, "GDIOBJ_LockObjectEx(\n")
		self.assertIn("pentry = ENTRY_ReferenceEntryByHandle(hobj, fl);", body)
		# The plain lock still checks the owner
		self.assertIn("return GDIOBJ_LockObjectEx(hobj, objt, GDIOBJFLAG_DEFAULT);", function(GDIOBJ, "GDIOBJ_LockObject(\n"))

	def test_the_visible_region_is_set_whatever_process_uses_the_dc(self):
		body = function(CLIPRGN, "GdiSelectVisRgn(\n")
		self.assertIn("GDIOBJ_LockObjectEx(hdc, GDIObjType_DC_TYPE, GDIOBJFLAG_IGNOREPID)", body)

	def test_an_in_use_cache_dc_is_updated_when_a_window_changes(self):
		body = function(WINDC, "DceResetActiveDCEs(PWND Window)\n")
		lock = body.index("if (DCE_IN_USE(pDCE))")
		self.assertIn("GDIOBJ_LockObjectEx(pDCE->hDC, GDIObjType_DC_TYPE, GDIOBJFLAG_IGNOREPID)", body[lock:lock + 200])
		self.assertLess(lock, body.index("DceUpdateVisRgn(pDCE, CurrentWindow, pDCE->DCXFlags);"))
		self.assertIn("(DCX_CACHE | DCX_DCEBUSY)) == (DCX_CACHE | DCX_DCEBUSY)", WINDC)

	def test_another_process_clip_region_is_replaced_by_the_current_visible_region(self):
		helper = function(WINDC, "DceClipToInUseVisRgn(DCE *Dce, PREGION RgnVisible)\n")
		self.assertIn("GreGetObjectOwner(Dce->hDC) != GDI_OBJ_HMGR_RESTRICTED", helper)
		self.assertIn("IntGdiCombineRgn(RgnVisible, RgnVisible, dc->prgnVis, RGN_AND);", helper)
		body = function(WINDC, "DceUpdateVisRgn(DCE *Dce, PWND Window, ULONG Flags)\n")
		# Tried only after the region could not be locked, and before the visible region is emptied
		locked = body.index("RgnClip = REGION_LockRgn(Dce->hrgnClip);")
		fallback = body.index("DceClipToInUseVisRgn(Dce, RgnVisible)")
		self.assertLess(locked, fallback)
		self.assertLess(fallback, body.index("RgnVisible = IntSysCreateRectpRgn(0, 0, 0, 0);"))
		self.assertEqual(body.count("DceClipToInUseVisRgn(Dce, RgnVisible)"), 2)
		self.assertLess(fallback, body.index("GdiSelectVisRgn(Dce->hDC, RgnVisible);"))


if __name__ == "__main__":
	unittest.main()
