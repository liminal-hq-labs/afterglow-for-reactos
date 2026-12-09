#!/usr/bin/env python3
# Tests that the tray re-activates the previous window when the Start menu is dismissed (SHELL-148).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
SOURCE = (REPO / "base" / "shell" / "explorer" / "traywnd.cpp").read_text(encoding="utf-8", errors="replace")


class StartMenuReactivate(unittest.TestCase):
	def test_the_foreground_window_is_remembered_before_the_click_activates_the_tray(self):
		# WM_ACTIVATE does not name the window the tray replaced, because it belongs to another thread
		start = SOURCE.index("LRESULT OnMouseActivate(")
		body = SOURCE[start:SOURCE.index("// WM_ACTIVATE", start)]
		self.assertIn("::GetForegroundWindow()", body)
		self.assertIn("m_PreviousActive = hwndForeground", body)

	def test_dismissal_restores_it_only_when_the_tray_still_has_the_focus(self):
		# The Start menu takes the foreground for the tray, so a window it opened (Run) or a click elsewhere must not lose it
		start = SOURCE.index("virtual HRESULT RaiseStartButton()")
		body = SOURCE[start:SOURCE.index("// *** IOleWindow methods", start)]
		self.assertIn("::GetForegroundWindow() == m_hWnd", body)
		self.assertIn("::SetForegroundWindow(hwndPrevious)", body)


if __name__ == "__main__":
	unittest.main()
