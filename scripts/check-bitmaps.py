#!/usr/bin/env python3
# Checks that every bitmap and AVI file of every built module has an Afterglow row or a recorded reason, and that the bitmap bytes stay within budget.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Scans every `BITMAP` and `AVI` statement of every `.rc` file outside media/themes, modules/rostests and sdk (the scan scripts/icon-rows.py does) and
# requires each file of a built module to be the `to` of a row in assets/afterglow/art.toml or a `[[keep]]` entry of assets/afterglow/bitmaps-keep.toml
# (ART-42). The rules are scripts/check-icons.py's: it fails on an entry for a file that has a row (stale), for a file no BITMAP or AVI line names, for a
# file listed twice, for an unknown reason, and for a `sweep` entry without a `package`; `--strict` also fails on any `sweep` entry (the sweep is closed).
# `--budget` sums the committed bytes of every generated row's target against the stock file's recorded size (ART-43): at most +25% for one module
# (or 128 KiB for each of its files, whichever is more: a wizard panel is 308 KB 24-bit and its stock twin can be 31 KB 8-bit), 512 KiB for one file, and
# +200% in total, with a printed table per module. `--table` prints the coverage table in markdown. Standard library only; Python 3.11 or later.
# Exit codes: 0 ok, 1 a check failed, 2 a usage or manifest error.

import argparse
import importlib.util
import sys
from pathlib import Path

KEEP = "assets/afterglow/bitmaps-keep.toml"
REASONS = ("owner-kept", "identity-kept", "unused", "legacy", "not-built", "removed", "sweep")
KINDS = ("BITMAP", "AVI")
WHAT = "a bitmap or AVI file of any BITMAP or AVI line"
TOTAL_GROWTH = 2.00
MODULE_GROWTH = 0.25
FILE_ALLOWANCE = 128 * 1024
FILE_LIMIT = 512 * 1024


def load_script(name):
	"""A sibling script, loaded by path: its name has a hyphen and `python -I` does not put this folder on sys.path."""
	spec = importlib.util.spec_from_file_location(name.replace("-", "_"), Path(__file__).resolve().with_name(f"{name}.py"))
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


icons = load_script("check-icons")


def check_coverage(slots, targets, keep, strict):
	return icons.check_coverage(slots, targets, keep, strict, KEEP, REASONS, "package", WHAT)


def check_budget(root, manifest_rows, files):
	"""(problems, table lines): committed bitmap bytes against the stock sizes the rows record, for the rows that name a module's bitmap file."""
	problems = []
	modules = {}
	total_old = total_new = 0
	for row in manifest_rows:
		if "upstream_bytes" not in row or row["to"] not in files:
			continue
		target = root / row["to"]
		if not target.is_file():
			problems.append(f"{row['to']} is missing")
			continue
		size = target.stat().st_size
		old = row["upstream_bytes"]
		line = modules.setdefault(files[row["to"]][0]["module"], [0, 0, 0])
		line[0] += old
		line[1] += size
		line[2] += 1
		total_old += old
		total_new += size
		if size > FILE_LIMIT:
			problems.append(f"{row['to']} is {size} bytes, over the {FILE_LIMIT} byte limit for one bitmap file")
	lines = ["| Module | Files | Stock bytes | Afterglow bytes | Change |", "|---|---|---|---|---|"]
	for module, (old, new, count) in sorted(modules.items()):
		change = (new - old) / old if old else 0
		lines.append(f"| `{module}` | {count} | {old} | {new} | {change:+.1%} |")
		if old and new > max(old * (1 + MODULE_GROWTH), count * FILE_ALLOWANCE):
			problems.append(f"{module}: bitmap bytes grew {change:+.1%} ({new - old} bytes), over the {MODULE_GROWTH:.0%} limit")
	change = (total_new - total_old) / total_old if total_old else 0
	lines.append(f"| **Total** | {sum(m[2] for m in modules.values())} | {total_old} | {total_new} | {change:+.1%} |")
	if total_old and change > TOTAL_GROWTH:
		problems.append(f"bitmap bytes grew {change:+.1%} in total, over the {TOTAL_GROWTH:.0%} limit")
	return problems, lines


def main(argv=None):
	if sys.version_info < (3, 11):
		print("check-bitmaps: Python 3.11 or later is required", file=sys.stderr)
		return 2
	parser = argparse.ArgumentParser(description="Check that every bitmap and AVI resource has a row or a recorded reason.")
	parser.add_argument("--root", metavar="DIR", default=str(Path(__file__).resolve().parent.parent), help="the repository to check (default: this one)")
	parser.add_argument("--strict", action="store_true", help="fail on any `sweep` entry (the sweep is closed)")
	parser.add_argument("--budget", action="store_true", help="also check the bitmap byte budget and print its table")
	parser.add_argument("--table", action="store_true", help="print the coverage table in markdown")
	args = parser.parse_args(argv)
	root = Path(args.root).resolve()
	slots = icons.load_rows().scan(root, KINDS)
	manifest = icons.load(root, icons.MANIFEST)
	keep = icons.load(root, KEEP)
	manifest_rows = manifest.get("file", [])
	targets = {row["to"] for row in manifest_rows}
	problems, files = check_coverage(slots, targets, keep, args.strict)
	if args.table:
		print(icons.coverage_table(slots, files, targets, keep))
	if args.budget:
		more, lines = check_budget(root, manifest_rows, files)
		problems += more
		print("\n".join(lines))
	for problem in problems:
		print(f"check-bitmaps: {problem}", file=sys.stderr)
	if problems:
		return 1
	kept = {}
	for entry in keep.get("keep", []):
		kept[entry["reason"]] = kept.get(entry["reason"], 0) + 1
	summary = ", ".join(f"{count} {reason}" for reason, count in sorted(kept.items())) or "none kept"
	built = sum(1 for slot in slots if slot["built"])
	print(f"check-bitmaps: ok ({len(slots)} BITMAP and AVI lines, {built} in built modules, {len(files)} files; {summary})")
	return 0


if __name__ == "__main__":
	sys.exit(main())
