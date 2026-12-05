#!/usr/bin/env python3
# Check that a built file is no larger than its budget.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Usage: check-size.py FILE --max BYTES [--name TEXT]
#
# Pictures grow the module that carries them one for one, so the size of `syssetup.dll` (the Appearance page's previews are resources of
# it, SETUP-56) is a check, not a promise. Exit codes: 0 within the budget, 1 over it, 2 a usage error or a missing file.

import argparse
import os
import sys


def main(argv=None):
	parser = argparse.ArgumentParser(description="Fail when a file is larger than its budget.")
	parser.add_argument("file")
	parser.add_argument("--max", type=int, required=True, help="the most bytes the file may have")
	parser.add_argument("--name", help="what to call the file in the message (default: its name)")
	args = parser.parse_args(argv)
	if not os.path.isfile(args.file):
		print(f"check-size: no such file: {args.file}", file=sys.stderr)
		return 2
	size = os.path.getsize(args.file)
	name = args.name or os.path.basename(args.file)
	if size > args.max:
		print(f"check-size: {name} is {size} bytes, {size - args.max} over its budget of {args.max}", file=sys.stderr)
		return 1
	print(f"check-size: {name} is {size} bytes, {args.max - size} under its budget of {args.max}")
	return 0


if __name__ == "__main__":
	sys.exit(main())
