#!/usr/bin/env python3
# Tests that user32's message.c is built at -O1 in a GCC Release build (SHELL-153, SHELL-154).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
CMAKE = REPO / "win32ss" / "user" / "user32" / "CMakeLists.txt"


class User32MessageOptimisation(unittest.TestCase):
	def test_message_c_is_built_at_o1_in_a_release_build(self):
		# At -O2 GCC 8.4 miscompiles IntCallWindowProcW, and ANSI programs cannot save in the common Save As dialog
		text = "\n".join(line for line in CMAKE.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#"))
		self.assertRegex(
			text,
			re.compile(r'if\(CMAKE_BUILD_TYPE STREQUAL "Release" AND CMAKE_C_COMPILER_ID STREQUAL "GNU"\)\s*'
			           r'set_source_files_properties\(windows/message\.c PROPERTIES COMPILE_OPTIONS "-O1"\)'),
		)


if __name__ == "__main__":
	unittest.main()
