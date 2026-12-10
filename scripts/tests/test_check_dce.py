#!/usr/bin/env python3
# Tests the dead code elimination checker on a cut-down form of the IntCallWindowProcW dumps (SHELL-155).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only)."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "check-dce.py"
SPEC = importlib.util.spec_from_file_location("check_dce", SCRIPT)
check_dce = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_dce)

BEFORE = """;; Function f (f, funcdef_no=0)
f (int msg)
{
  <bb 2> :
  _1 = RtlAllocateHeap (_2, 8, _3);
  if (_1 == 0B)
    goto <bb 4>; [INV]
  else
    goto <bb 3>; [INV]

  <bb 3> :
  _4 = CALL_EXTERN_WNDPROC (_5, _1);

  <bb 4> :
  _6 = _4 + 1;
  return _6;
}
"""

REMOVED = BEFORE.replace("""  if (_1 == 0B)
    goto <bb 4>; [INV]
  else
    goto <bb 3>; [INV]
""", """  goto <bb 4>; [INV]
""")


def run(after):
	with tempfile.TemporaryDirectory() as directory:
		old, new = Path(directory, "old"), Path(directory, "new")
		old.write_text(BEFORE)
		new.write_text(after)
		return list(check_dce.suspects(old, new))


class CheckDce(unittest.TestCase):
	def test_a_deleted_branch_that_a_live_call_depends_on_is_reported(self):
		self.assertEqual([(name, block, lost) for name, block, _, _, lost in run(REMOVED)], [("f", 2, ["CALL_EXTERN_WNDPROC"])])

	def test_an_unchanged_function_is_not_reported(self):
		self.assertEqual(run(BEFORE), [])


if __name__ == "__main__":
	unittest.main()
