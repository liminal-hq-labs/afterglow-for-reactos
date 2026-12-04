#!/usr/bin/env python3
# Tests that the folder view answers the list view's info tip request and honours Folder Options' ShowInfoTip (SHELL-73).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
VIEW = (REPO / "dll" / "win32" / "shell32" / "CDefView.cpp").read_text(encoding="utf-8", errors="replace")


class InfoTips(unittest.TestCase):
	def test_the_view_answers_the_list_views_request(self):
		self.assertIn("LVS_EX_INFOTIP", VIEW)
		case = VIEW[VIEW.index("case LVN_GETINFOTIPW:"):]
		case = case[: case.index("case LVN_GETDISPINFOA:")]
		self.assertIn("SSF_SHOWINFOTIP", case)
		self.assertIn("GetItemInfoTip(", case)

	def test_the_tip_asks_the_folder_first_and_falls_back_to_the_columns(self):
		body = VIEW[VIEW.index("HRESULT CDefView::GetItemInfoTip"):]
		body = body[: body.index("LRESULT CDefView::OnNotify")]
		self.assertLess(body.index("IQueryInfo"), body.index("MapColumnToSCID"))
		for name in ("PIDSI_COMMENTS", "PID_STG_STORAGETYPE", "PID_STG_WRITETIME", "PID_STG_SIZE"):
			self.assertIn(name, body)

	def test_the_list_view_sends_the_request_and_shows_the_answer(self):
		listview = (REPO / "dll" / "win32" / "comctl32" / "listview.c").read_text(encoding="utf-8", errors="replace")
		body = listview[listview.index("static void LISTVIEW_ShowInfoTip"):]
		body = body[: body.index("static LRESULT LISTVIEW_MouseHover")]
		for name in ("LVS_EX_INFOTIP", "LVN_GETINFOTIPW", "TTM_TRACKACTIVATE"):
			self.assertIn(name, body)
		self.assertIn("case WM_MOUSELEAVE:", listview)
		hover = listview[listview.index("static LRESULT LISTVIEW_MouseHover"):]
		hover = hover[: hover.index("#define SCROLL_LEFT")]
		self.assertIn("LVS_EX_TRACKSELECT", hover)

	def test_the_default_is_on(self):
		defaults = (REPO / "dll" / "win32" / "shell32" / "dialogs" / "general.cpp").read_text(encoding="utf-8", errors="replace")
		self.assertIn("pss->fShowInfoTip = TRUE;", defaults)


if __name__ == "__main__":
	unittest.main()
