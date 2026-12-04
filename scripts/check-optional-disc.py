#!/usr/bin/env python3
# Check that the optional files are in the boot CD's cabinet, by name and size, as Setup expects them.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Usage: check-optional-disc.py --iso bootcd.iso [--manifest FILE]
#
# Reads i386/reactos.cab out of the ISO with 7z, lists it, and requires every file in assets/afterglow/optional.toml to be there with the listed
# size: Wine Gecko and WineVDM are installed from the cabinet by Setup's second stage (dll/win32/syssetup/addons.c), and the Droid font and its
# notice are copied from it. Exit codes: 0 all present, 1 one missing or the wrong size, 2 a usage or tool error.

import argparse
import importlib.util
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CAB = "i386/reactos.cab"


def load_fetch():
	spec = importlib.util.spec_from_file_location("fetch_optional", os.path.join(HERE, "fetch-optional.py"))
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


def parse_listing(text):
	"""{path: size} from `7z l -slt` output."""
	files, path = {}, None
	for line in text.splitlines():
		if line.startswith("Path = "):
			path = line[7:].strip()
		elif line.startswith("Size = ") and path is not None:
			files[path] = int(line[7:].strip() or 0)
			path = None
	return files


def missing(rows, listing):
	problems = []
	for row in rows:
		size = listing.get(row["name"])
		if size is None:
			problems.append(f"{row['name']}: not in the cabinet")
		elif size != row["bytes"]:
			problems.append(f"{row['name']}: {size} bytes in the cabinet, listed {row['bytes']}")
	return problems


def main(argv=None):
	fetch = load_fetch()
	parser = argparse.ArgumentParser(description="Check the optional files are in the boot CD's cabinet.")
	parser.add_argument("--iso", required=True)
	parser.add_argument("--manifest", default=fetch.DEFAULT_MANIFEST)
	args = parser.parse_args(argv)
	try:
		rows = fetch.load_manifest(args.manifest)
		with tempfile.TemporaryDirectory() as tmp:
			subprocess.run(["7z", "x", "-y", args.iso, CAB, f"-o{tmp}"], check=True, capture_output=True, text=True)
			listing = subprocess.run(["7z", "l", "-slt", os.path.join(tmp, *CAB.split("/"))], check=True, capture_output=True, text=True).stdout
	except (fetch.ManifestError, OSError, subprocess.CalledProcessError) as e:
		print(f"check-optional-disc: {e}", file=sys.stderr)
		return 2
	problems = missing(rows, parse_listing(listing))
	for problem in problems:
		print(f"check-optional-disc: {problem}", file=sys.stderr)
	if not problems:
		print(f"check-optional-disc: all {len(rows)} optional files are in {CAB}")
	return 1 if problems else 0


if __name__ == "__main__":
	sys.exit(main())
