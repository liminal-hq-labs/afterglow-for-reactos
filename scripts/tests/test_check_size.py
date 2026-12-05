#!/usr/bin/env python3
# Tests for scripts/check-size.py: a file within its budget passes, one over it fails, a missing file is a usage error.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "check-size.py"
spec = importlib.util.spec_from_file_location("check_size", SCRIPT)
check_size = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_size)


class CheckSizeTests(unittest.TestCase):
	def run_check(self, size, limit):
		with tempfile.TemporaryDirectory() as folder:
			path = Path(folder) / "file.bin"
			path.write_bytes(b"x" * size)
			with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
				return check_size.main([str(path), "--max", str(limit)])

	def test_a_file_at_the_budget_passes(self):
		self.assertEqual(self.run_check(100, 100), 0)

	def test_a_file_over_the_budget_fails(self):
		self.assertEqual(self.run_check(101, 100), 1)

	def test_a_missing_file_is_a_usage_error(self):
		with contextlib.redirect_stderr(io.StringIO()):
			self.assertEqual(check_size.main(["/nonexistent/file.bin", "--max", "1"]), 2)


if __name__ == "__main__":
	unittest.main()
