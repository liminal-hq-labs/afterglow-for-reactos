#!/usr/bin/env python3
# Checks that every icon file of every built module has an Afterglow row or a recorded reason, and that the icon bytes stay within budget.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Scans every `ICON` statement of every `.rc` file outside modules/rostests and sdk (the scan scripts/icon-rows.py does) and requires
# each icon file of a built module to be the `to` of a row in assets/afterglow/art.toml or a `[[keep]]` entry of
# assets/afterglow/icons-keep.toml (ART-29). It fails on an entry for a file that has a row (stale), for a file no ICON line names, for a file listed
# twice, for an unknown reason, and for a `sweep` entry without a `wave`. `--strict` also fails on any `sweep` entry (the sweep is closed).
# `--budget` sums the committed bytes of every generated row's target against the stock file's recorded size (ART-32): at most +5% in total,
# +15% for one module (or 16 KiB for each of its icons, whichever is more: an Afterglow icon is 15 KB and a stock one can be 1 KB), and 64 KiB for one file. `--table` prints the coverage table in markdown. Standard library only; Python 3.11 or later.
# Exit codes: 0 ok, 1 a check failed, 2 a usage or manifest error.

import argparse
import importlib.util
import sys
import tomllib
from pathlib import Path

MANIFEST = "assets/afterglow/art.toml"
KEEP = "assets/afterglow/icons-keep.toml"
REASONS = ("empty", "not-built", "not-installed", "removed", "owner-kept", "sweep")
TOTAL_GROWTH = 0.05
MODULE_GROWTH = 0.15
ICON_ALLOWANCE = 16 * 1024
FILE_LIMIT = 64 * 1024


def load_rows():
	"""scripts/icon-rows.py, loaded by path: its name has a hyphen and `python -I` does not put this folder on sys.path."""
	spec = importlib.util.spec_from_file_location("icon_rows", Path(__file__).resolve().with_name("icon-rows.py"))
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


def load(root, name, required=True):
	path = root / name
	if not path.is_file():
		if required:
			print(f"check-icons: {name} is missing", file=sys.stderr)
			raise SystemExit(2)
		return {}
	try:
		return tomllib.loads(path.read_text(encoding="utf-8"))
	except tomllib.TOMLDecodeError as error:
		print(f"check-icons: {name}: {error}", file=sys.stderr)
		raise SystemExit(2)


def check_coverage(slots, rows, keep, strict, keep_name=KEEP, reasons=REASONS, sweep_field="wave", what="an icon file of any ICON line"):
	"""(problems, per-file state): every built file has a row or a keep entry, and no entry is stale or malformed.

	`keep_name`, `reasons`, `sweep_field` and `what` let scripts/check-bitmaps.py use the same rules for its own keep list."""
	problems = []
	files = {}
	for slot in slots:
		if slot["file"]:
			files.setdefault(slot["file"], []).append(slot)
		elif slot["built"]:
			problems.append(f"{slot['rc']} {slot['ident']} names {slot['named']}, which is not in the tree")
	entries = {}
	for entry in keep.get("keep", []):
		file = entry.get("file")
		reason = entry.get("reason")
		if file in entries:
			problems.append(f"{keep_name}: {file} is listed twice")
		entries[file] = entry
		if reason not in reasons:
			problems.append(f"{keep_name}: {file}: reason {reason!r} is not one of {', '.join(reasons)}")
		if reason == "sweep" and not entry.get(sweep_field):
			problems.append(f"{keep_name}: {file}: a `sweep` entry needs a `{sweep_field}`")
		if reason == "sweep" and strict:
			problems.append(f"{keep_name}: {file}: still `sweep` ({sweep_field} {entry.get(sweep_field)}); the sweep is closed")
		if file in rows:
			problems.append(f"{keep_name}: {file} has a row in {MANIFEST}; delete its entry")
		if file not in files:
			problems.append(f"{keep_name}: {file} is not {what} in the tree")
	for file, group in sorted(files.items()):
		if any(slot["built"] for slot in group) and file not in rows and file not in entries:
			problems.append(f"{file} ({group[0]['rc']} {group[0]['ident']}) has no row in {MANIFEST} and no entry in {keep_name}")
	return problems, files


def coverage_table(slots, files, rows, keep):
	"""Markdown: per module, the ICON lines, the files, the rows and the kept files by reason."""
	reasons = {entry["file"]: entry["reason"] for entry in keep.get("keep", [])}
	table = {}
	for slot in slots:
		line = table.setdefault(slot["module"], {"slots": 0, "files": set(), "rows": set(), "kept": {}})
		line["slots"] += 1
		if slot["file"]:
			line["files"].add(slot["file"])
	for module, line in table.items():
		for file in line["files"]:
			if file in rows:
				line["rows"].add(file)
			elif file in reasons:
				line["kept"][reasons[file]] = line["kept"].get(reasons[file], 0) + 1
	out = ["| Module | ICON lines | Files | Rows | Kept |", "|---|---|---|---|---|"]
	for module in sorted(table):
		line = table[module]
		kept = ", ".join(f"{count} {reason}" for reason, count in sorted(line["kept"].items())) or "—"
		out.append(f"| `{module}` | {line['slots']} | {len(line['files'])} | {len(line['rows'])} | {kept} |")
	total_slots = sum(line["slots"] for line in table.values())
	total_rows = sum(len(line["rows"]) for line in table.values())
	out.append(f"| **Total** | {total_slots} | {len({f for line in table.values() for f in line['files']})} | {total_rows} | |")
	return "\n".join(out)


def check_budget(root, manifest_rows, files):
	"""(problems, table lines): committed icon bytes against the stock sizes the rows record."""
	problems = []
	modules = {}
	total_old = total_new = 0
	for row in manifest_rows:
		if "upstream_bytes" not in row or not row["to"].lower().endswith(".ico"):
			continue  # a generated bitmap row is checked by scripts/check-bitmaps.py
		target = root / row["to"]
		if not target.is_file():
			problems.append(f"{row['to']} is missing")
			continue
		size = target.stat().st_size
		old = row["upstream_bytes"]
		module = files[row["to"]][0]["module"] if row["to"] in files else row["to"].rsplit("/", 1)[0]
		line = modules.setdefault(module, [0, 0, 0])
		line[0] += old
		line[1] += size
		line[2] += 1
		total_old += old
		total_new += size
		if size > FILE_LIMIT:
			problems.append(f"{row['to']} is {size} bytes, over the {FILE_LIMIT} byte limit for one icon file")
	lines = ["| Module | Files | Stock bytes | Afterglow bytes | Change |", "|---|---|---|---|---|"]
	for module, (old, new, count) in sorted(modules.items()):
		change = (new - old) / old if old else 0
		lines.append(f"| `{module}` | {count} | {old} | {new} | {change:+.1%} |")
		if old and new > max(old * (1 + MODULE_GROWTH), count * ICON_ALLOWANCE):
			problems.append(f"{module}: icon bytes grew {change:+.1%} ({new - old} bytes), over the {MODULE_GROWTH:.0%} limit")
	change = (total_new - total_old) / total_old if total_old else 0
	lines.append(f"| **Total** | {sum(m[2] for m in modules.values())} | {total_old} | {total_new} | {change:+.1%} |")
	if total_old and change > TOTAL_GROWTH:
		problems.append(f"icon bytes grew {change:+.1%} in total, over the {TOTAL_GROWTH:.0%} limit")
	return problems, lines


def main(argv=None):
	if sys.version_info < (3, 11):
		print("check-icons: Python 3.11 or later is required", file=sys.stderr)
		return 2
	parser = argparse.ArgumentParser(description="Check that every icon slot has a row or a recorded reason.")
	parser.add_argument("--root", metavar="DIR", default=str(Path(__file__).resolve().parent.parent), help="the repository to check (default: this one)")
	parser.add_argument("--strict", action="store_true", help="fail on any `sweep` entry (the sweep is closed)")
	parser.add_argument("--budget", action="store_true", help="also check the icon byte budget and print its table")
	parser.add_argument("--table", action="store_true", help="print the coverage table in markdown")
	args = parser.parse_args(argv)
	root = Path(args.root).resolve()
	rows = load_rows()
	slots = rows.scan(root)
	manifest = load(root, MANIFEST)
	keep = load(root, KEEP)
	manifest_rows = manifest.get("file", [])
	targets = {row["to"] for row in manifest_rows}
	problems, files = check_coverage(slots, targets, keep, args.strict)
	if args.table:
		print(coverage_table(slots, files, targets, keep))
	if args.budget:
		more, lines = check_budget(root, manifest_rows, files)
		problems += more
		print("\n".join(lines))
	for problem in problems:
		print(f"check-icons: {problem}", file=sys.stderr)
	if problems:
		return 1
	kept = {}
	for entry in keep.get("keep", []):
		kept[entry["reason"]] = kept.get(entry["reason"], 0) + 1
	summary = ", ".join(f"{count} {reason}" for reason, count in sorted(kept.items())) or "none kept"
	built = sum(1 for slot in slots if slot["built"])
	print(f"check-icons: ok ({len(slots)} ICON lines, {built} in built modules, {len(files)} files; {summary})")
	return 0


if __name__ == "__main__":
	sys.exit(main())
