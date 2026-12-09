#!/usr/bin/env python3
# Tests that every frame is recalculated after the new non-client metrics are in effect, not before (SHELL-149, SHELL-150).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
SOURCE = (REPO / "win32ss" / "user" / "ntuser" / "sysparams.c").read_text(encoding="utf-8", errors="replace")


def function(src, signature):
	"""The body of the function that starts with signature, up to the next function at column 0."""
	start = src.index(signature)
	end = re.compile(r"\n}\n").search(src, start)
	return src[start:end.end()]


class NonClientMetricsOrder(unittest.TestCase):
	def test_the_setting_does_not_recalculate_the_frames_itself(self):
		# SpiGetSet runs before InitMetrics, so a recalculation from inside it used the old caption and menu sizes
		body = function(SOURCE, "SpiGetSet(UINT uiAction")
		self.assertNotIn("SpiNotifyNCMetricsChanged", body)

	def test_the_frames_are_recalculated_after_the_metrics_are_current(self):
		body = function(SOURCE, "UserSystemParametersInfo(\n")
		metrics = body.index("InitMetrics();")
		notify = body.index("SpiNotifyNCMetricsChanged()")
		self.assertLess(metrics, notify)
		self.assertIn("SPI_SETNONCLIENTMETRICS", body[metrics:notify])


if __name__ == "__main__":
	unittest.main()
