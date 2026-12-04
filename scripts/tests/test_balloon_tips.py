#!/usr/bin/env python3
# Tests that the tray's balloon queue reads the balloon setting and policy before it shows a balloon, and that nothing in the hive turns
# balloons off by default (SHELL-71).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
PAGER = (REPO / "base" / "shell" / "explorer" / "syspager.cpp").read_text(encoding="utf-8", errors="replace")


class BalloonTips(unittest.TestCase):
	def test_update_info_checks_the_setting_before_it_queues_or_shows(self):
		body = PAGER[PAGER.index("void CBalloonQueue::UpdateInfo"):]
		body = body[: body.index("void CBalloonQueue::RemoveInfo")]
		self.assertIn("AreBalloonTipsEnabled()", body)
		self.assertLess(body.index("AreBalloonTipsEnabled()"), body.index("m_queue.AddTail"))
		self.assertLess(body.index("AreBalloonTipsEnabled()"), body.index("Show(info)"))

	def test_a_missing_value_means_on(self):
		self.assertRegex(PAGER, r'L"EnableBalloonTips",\s*FALSE,\s*TRUE\)')  # SHRegGetBoolUSValueW(key, value, ignore HKCU = FALSE, default = TRUE)
		self.assertIn("TaskbarNoNotification", PAGER)

	def test_the_hive_does_not_turn_balloons_off(self):
		for name in ("hivedef.inf", "hivesft.inf"):
			text = (REPO / "boot" / "bootdata" / name).read_text(encoding="utf-8", errors="replace")
			self.assertIsNone(re.search(r'"EnableBalloonTips",[^\n]*,\s*0x0*0\s*$', text, re.M), name)


if __name__ == "__main__":
	unittest.main()
