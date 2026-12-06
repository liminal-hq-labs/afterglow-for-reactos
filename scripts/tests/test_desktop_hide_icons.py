#!/usr/bin/env python3
# Tests that the desktop hides its icons for HideIcons and the NoDesktop policy (SHELL-135, SHELL-136).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
DEFVIEW = REPO / "dll/win32/shell32/CDefView.cpp"
BROWSER = REPO / "dll/win32/shell32/shelldesktop/CDesktopBrowser.cpp"


def function(src, signature):
	"""The body of the function that starts with signature, up to the next function at column 0."""
	start = src.index(signature)
	end = re.compile(r"\n}\n").search(src, start)
	return src[start:end.end()]


class DesktopHideIcons(unittest.TestCase):
	def test_the_view_creates_its_list_hidden_for_fwf_noicons(self):
		src = DEFVIEW.read_text(encoding="utf-8", errors="replace")
		body = function(src, "BOOL CDefView::CreateList()")
		hide = body.index("if (m_FolderSettings.fFlags & FWF_NOICONS)")
		self.assertIn("dwStyle &= ~WS_VISIBLE;", body[hide:])
		self.assertLess(hide, body.index("m_ListView.Create("))

	def test_no_desktop_has_no_desktop_context_menu(self):
		src = DEFVIEW.read_text(encoding="utf-8", errors="replace")
		body = function(src, "LRESULT CDefView::OnContextMenu(")
		guard = body.index("if (IsDesktop() && SHRestricted(REST_NODESKTOP))")
		self.assertLess(guard, body.index("CreatePopupMenu()"))

	def test_the_desktop_asks_for_fwf_noicons_from_both_values(self):
		src = BROWSER.read_text(encoding="utf-8", errors="replace")
		helper = function(src, "static BOOL DesktopHidesIcons()")
		self.assertIn("SSF_HIDEICONS", helper)
		self.assertIn("SHRestricted(REST_NODESKTOP)", helper)
		init = function(src, "HRESULT CDesktopBrowser::Initialize(")
		self.assertIn("BOOL fHideIcons = DesktopHidesIcons();", init)
		self.assertIn("(fHideIcons ? FWF_NOICONS : 0)", init)
		# The start-up hack that shows the list view must not undo FWF_NOICONS.
		self.assertRegex(init, r"if \(!fHideIcons\)\n\s+::ShowWindow\(hwndListView, SW_SHOW\);")
		self.assertNotRegex(init, r"#if 1[^#]*\n    ::ShowWindow\(hwndListView, SW_SHOW\);")

	def test_a_setting_change_shows_or_hides_the_icons(self):
		src = BROWSER.read_text(encoding="utf-8", errors="replace")
		body = function(src, "LRESULT CDesktopBrowser::OnSettingChange(")
		invalidate = body.index("SHSettingsChanged(")
		toggle = body.index("DesktopHidesIcons() ? SW_HIDE : SW_SHOW")
		self.assertLess(invalidate, toggle)


if __name__ == "__main__":
	unittest.main()
