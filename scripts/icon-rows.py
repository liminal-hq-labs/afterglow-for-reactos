#!/usr/bin/env python3
# Writes the icon rows of assets/afterglow/art.toml from the pinned Afterglow icon map and the tree's own resource files.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# afterglow-themes keeps `desktop/icons/map.json`: for each Afterglow icon, the module and icon group (or resource
# name) of the ReactOS icon it replaces. About 400 rows of art.toml follow from it, so they are generated (ART-27)
# into the block between `# BEGIN generated icon rows` and `# END generated icon rows`, sorted by target. Rows outside
# the block are written by hand and win over a generated row for the same file.
#
# For each map reference the tool finds the `ICON` statement in the module's `.rc` files (a quoted or an unquoted
# file name, a number, a hex number or a name from the module's headers), resolves the icon file relative to the
# `.rc` and then to the module's folder, and writes a row from `desktop/icons/ico/<id>.ico` to that file. It fails,
# by name, on a reference the tree does not have and on two different pieces of art for one file. A file named in
# assets/afterglow/icons-keep.toml gets no row (the keep list says why), and a module missing from
# assets/afterglow/module-licences.toml cannot get one. `--check` writes nothing and fails when the block differs.
# Standard library only; Python 3.11 or later. Exit codes: 0 ok, 1 the block differs, 2 a refusal or a usage error.

import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

MANIFEST = "assets/afterglow/art.toml"
KEEP = "assets/afterglow/icons-keep.toml"
LICENCES = "assets/afterglow/module-licences.toml"
BEGIN = "# BEGIN generated icon rows"
END = "# END generated icon rows"
UPSTREAM_REF = "0.4.16-release"
ICON_ART = "desktop/icons/ico/{}.ico"
SKIP_FOLDERS = ("modules/rostests/", "sdk/")
SKIP_DIRS = {".git", "output-MinGW-i386", "obj", "out"}

ICON_LINE = re.compile(r'^[ \t]*([A-Za-z_][A-Za-z_0-9]*|\d+|0[xX][0-9a-fA-F]+)[ \t]+ICON\b([^\n]*)$', re.M | re.I)
ICON_FILE = re.compile(r'"([^"\n]+\.ico)"|([^\s"]+\.ico)\b', re.I)
DEFINE = re.compile(r'^[ \t]*#[ \t]*define[ \t]+(\w+)[ \t]+\(?[ \t]*(-?0[xX][0-9a-fA-F]+|-?\d+)\b', re.M)
SUBDIR = re.compile(r'^[ \t]*add_subdirectory[ \t]*\([ \t]*([^\s)]+)', re.M | re.I)
TARGET = re.compile(r'^[ \t]*add_(?:library|executable)[ \t]*\([ \t]*([\w.+-]+)', re.M | re.I)

ToolError = type("ToolError", (Exception,), {})


def load_sync_art():
	"""scripts/sync-art.py, loaded by path: its name has a hyphen and `python -I` does not put this folder on sys.path."""
	spec = importlib.util.spec_from_file_location("sync_art", Path(__file__).resolve().with_name("sync-art.py"))
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


def number(text):
	return str(int(text, 16)) if text.lower().lstrip("-").startswith("0x") else str(int(text))


def read(path):
	try:
		return path.read_text(encoding="utf-8", errors="replace")
	except OSError:
		return ""


def strip_comments(text):
	return re.sub(r'#[^\n]*', '', text)


def built_folders(root):
	"""The folders CMake reaches from the top CMakeLists.txt through add_subdirectory, whatever condition guards the call."""
	seen = set()
	pending = [Path(".")]
	while pending:
		folder = pending.pop()
		if folder in seen:
			continue
		seen.add(folder)
		for name in SUBDIR.findall(strip_comments(read(root / folder / "CMakeLists.txt"))):
			if "$" in name:
				continue
			pending.append(Path(os.path.normpath(folder / name.strip('"'))))
	return {folder.as_posix() for folder in seen}


def module_root(root, directory):
	"""The nearest folder at or above `directory` whose CMakeLists.txt builds a module."""
	current = directory
	while current != root and root in current.parents:
		if TARGET.search(strip_comments(read(current / "CMakeLists.txt"))):
			return current
		current = current.parent
	return directory


def find_defines(folder, cache):
	if folder not in cache:
		defines = {}
		for base, names, files in os.walk(folder):
			names[:] = [name for name in names if name not in SKIP_DIRS]
			for name in files:
				if name.endswith((".h", ".rc")):
					for key, value in DEFINE.findall(read(Path(base) / name)):
						defines.setdefault(key, number(value))
		cache[folder] = defines
	return cache[folder]


def scan(root):
	"""Every ICON statement in the tree's .rc files outside modules/rostests and sdk, resolved as far as the tree allows.

	A slot is {rc, ident, group, file, exists, module, target, built}: `group` is the icon group number as text (None when
	a name is not defined in the module), `file` the icon's path relative to the root (None when the .rc line names none),
	`module` the module folder, `target` the lower-case CMake target.
	"""
	root = root.resolve()
	built = built_folders(root)
	cache = {}
	targets = {}
	slots = []
	for base, names, files in os.walk(root):
		relative = Path(base).relative_to(root).as_posix()
		names[:] = sorted(name for name in names if name not in SKIP_DIRS and not (relative == "." and name == ".git"))
		if relative != "." and (relative + "/").startswith(SKIP_FOLDERS):
			names[:] = []
			continue
		for name in sorted(files):
			if not name.lower().endswith(".rc"):
				continue
			rc = Path(base) / name
			text = read(rc)
			for match in ICON_LINE.finditer(text):
				found = ICON_FILE.search(match.group(2))
				if not found:
					continue
				ident = match.group(1)
				module = module_root(root, rc.parent)
				if module not in targets:
					target = TARGET.search(strip_comments(read(module / "CMakeLists.txt")))
					targets[module] = target.group(1).lower() if target else module.name.lower()
				group = number(ident) if ident[0].isdigit() else find_defines(module, cache).get(ident)
				reference = (found.group(1) or found.group(2)).replace("\\\\", "/").replace("\\", "/")
				path = None
				for anchor in (rc.parent, module, *rc.parent.parents):
					if root not in anchor.parents and anchor != root:
						break
					candidate = Path(os.path.normpath(anchor / reference))
					if candidate.is_file():
						path = candidate
						break
				slots.append({
					"rc": rc.relative_to(root).as_posix(),
					"ident": ident,
					"group": group,
					"file": path.relative_to(root).as_posix() if path else None,
					"named": reference,
					"exists": path is not None,
					"module": module.relative_to(root).as_posix(),
					"target": targets[module],
					"built": module.relative_to(root).as_posix() in built,
				})
	return slots


def load_toml(root, name, required):
	path = root / name
	if not path.is_file():
		if required:
			raise ToolError(f"{name} is missing")
		return {}
	try:
		return tomllib.loads(path.read_text(encoding="utf-8"))
	except tomllib.TOMLDecodeError as error:
		raise ToolError(f"{name}: {error}")


def split_block(text):
	"""(before, block, after) around the fence, the fence lines themselves kept with before and after."""
	start = text.find(BEGIN)
	end = text.find(END)
	if start < 0 or end < start:
		raise ToolError(f"{MANIFEST} has no `{BEGIN}` and `{END}` lines")
	start = text.index("\n", start) + 1
	return text[:start], text[start:end], text[end:]


def references(icon_map):
	"""[(art id, module stem, group or name, kind)] from map.json: each icon's `resource` and its `also` list."""
	found = []
	for icon in icon_map["icons"]:
		for item in ([icon["resource"]] if icon.get("resource") else []) + icon.get("also", []):
			module = item.get("module")
			if not module:
				continue
			group = item.get("group")
			name = item.get("name")
			if isinstance(group, str) and not group.isdigit():
				group, name = None, group
			if group is None and name is None:
				continue
			found.append((icon["id"], module, group, name))
	return found


def stem(module):
	return module.lower().rsplit(".", 1)[0]


def row_text(row):
	lines = [
		"[[file]]",
		f'from = "{row["from"]}"',
		f'to = "{row["to"]}"  # {row["note"]}',
		f'upstream_sha256 = "{row["upstream_sha256"]}"',
		f'upstream_bytes = {row["upstream_bytes"]}',
		'licence = "Apache-2.0 OR MIT"',
		f'module_licence = "{row["module_licence"]}"',
	]
	return "\n".join(lines) + "\n"


def git_upstream(root, target):
	"""(sha256, bytes) of a file at the 0.4.16 release, or None when the tag is not in this checkout."""
	done = subprocess.run(["git", "-C", str(root), "show", f"{UPSTREAM_REF}:{target}"], capture_output=True, check=False)
	if done.returncode != 0:
		return None
	return hashlib.sha256(done.stdout).hexdigest(), len(done.stdout)


def plan(root, icon_map, sums, slots, keep, licences, hand, recorded, upstream):
	"""The rows to generate: [{from, to, note, upstream_sha256, upstream_bytes, module_licence}] sorted by target.

	`hand` is the set of targets with a hand-written row, `recorded` {target: (sha, bytes)} from the current block, and
	`upstream` a function target -> (sha, bytes) or None.
	"""
	kept = {item["file"] for item in keep.get("keep", [])}
	winners = {item["file"]: item["art"] for item in keep.get("shared", [])}
	by_stem = {}
	for slot in slots:
		by_stem.setdefault(slot["target"], []).append(slot)
		folder = slot["module"].rsplit("/", 1)[-1].lower()
		if folder != slot["target"]:
			by_stem.setdefault(folder, []).append(slot)
	errors = []
	chosen = {}
	for art, module, group, name in references(icon_map):
		if ICON_ART.format(art).removeprefix("desktop/icons/") not in sums:
			errors.append(f"map.json icon {art}: no {ICON_ART.format(art)} in SHA256SUMS")
			continue
		candidates = [slot for slot in by_stem.get(stem(module), []) if slot["built"]]
		if group is not None:
			hits = [slot for slot in candidates if slot["group"] == str(group)]
		else:
			hits = [slot for slot in candidates if slot["ident"] == name]
		if not hits and not [slot for slot in by_stem.get(stem(module), []) if not slot["built"]]:
			errors.append(f"map.json icon {art}: {module} {group if group is not None else name} is not an ICON line of any module in the tree")
		for slot in hits:
			if slot["file"] is None:
				errors.append(f"map.json icon {art}: {slot['rc']} {slot['ident']} names {slot['named']}, which is not in the tree")
				continue
			chosen.setdefault(slot["file"], {}).setdefault(art, []).append((module, slot))
	rows = []
	for file, arts in sorted(chosen.items()):
		if file in kept or file in hand:
			continue
		if len(arts) > 1:
			winner = winners.get(file)
			if winner not in arts:
				errors.append(f"{file} gets two pieces of art ({', '.join(sorted(arts))}); name the winner in a [[shared]] entry of {KEEP}")
				continue
			arts = {winner: arts[winner]}
		(art, uses), = arts.items()
		module_dir = uses[0][1]["module"]
		licence = licences.get(module_dir)
		if licence is None:
			errors.append(f"{file}: module {module_dir} is not in {LICENCES}")
			continue
		known = recorded.get(file) or upstream(file)
		if known is None:
			errors.append(f"{file}: cannot find the file at {UPSTREAM_REF} (fetch the tag) and no row records it")
			continue
		seen = []
		for module, slot in uses:
			label = f"{module} {slot['group'] or slot['ident']}"
			if label not in seen:
				seen.append(label)
		rows.append({
			"from": ICON_ART.format(art),
			"to": file,
			"note": ", ".join(seen),
			"upstream_sha256": known[0],
			"upstream_bytes": known[1],
			"module_licence": licence,
		})
	if errors:
		raise ToolError("\n".join(sorted(set(errors))))
	return rows


def block_rows(block):
	"""{target: (sha, bytes)} from the rows already in the block."""
	rows = {}
	try:
		entries = tomllib.loads(block).get("file", [])
	except tomllib.TOMLDecodeError as error:
		raise ToolError(f"the generated block of {MANIFEST} does not parse: {error}")
	for entry in entries:
		if "upstream_sha256" in entry and "upstream_bytes" in entry:
			rows[entry["to"]] = (entry["upstream_sha256"], entry["upstream_bytes"])
	return rows


def generate(root, tree, upstream=None):
	"""The new text of art.toml for the tree at `root` and the pinned Afterglow tree `tree`."""
	text = (root / MANIFEST).read_text(encoding="utf-8")
	before, block, after = split_block(text)
	hand = {entry["to"] for entry in tomllib.loads(before + after).get("file", [])}
	icon_map = json.loads(read(tree / "desktop/icons/map.json"))
	sums = {}
	for line in read(tree / "desktop/icons/SHA256SUMS").splitlines():
		fields = line.split(None, 1)
		if len(fields) == 2:
			sums[fields[1].lstrip("*")] = fields[0]
	licences = load_toml(root, LICENCES, True).get("module", {})
	keep = load_toml(root, KEEP, False)
	rows = plan(root, icon_map, sums, scan(root), keep, licences, hand, block_rows(block),
		upstream or (lambda target: git_upstream(root, target)))
	body = "\n".join(row_text(row) for row in rows)
	return before + (("\n" + body + "\n") if body else "\n") + after


def main(argv=None):
	if sys.version_info < (3, 11):
		print("icon-rows: Python 3.11 or later is required", file=sys.stderr)
		return 2
	default_root = Path(__file__).resolve().parent.parent
	default_cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "afterglow-for-reactos" / "afterglow"
	parser = argparse.ArgumentParser(description="Write the generated icon rows of art.toml from the pinned icon map.")
	parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if the generated block differs")
	parser.add_argument("--tarball", metavar="FILE", help="a local .tar.gz used instead of the download, checked the same way")
	parser.add_argument("--source", metavar="DIR", help="an already-extracted tree whose .verified holds the pinned tar hash")
	parser.add_argument("--cache", metavar="DIR", default=str(default_cache), help="where fetched trees are kept (default: %(default)s)")
	parser.add_argument("--root", metavar="DIR", default=str(default_root), help="the repository to work on (default: this one)")
	args = parser.parse_args(argv)
	root = Path(args.root).resolve()
	sync_art = load_sync_art()
	try:
		manifest = sync_art.load_manifest(root)
		source = manifest["source"]
		if args.source:
			tree = sync_art.use_source(source, Path(args.source), args.check)
		else:
			tree = sync_art.fetch_tree(source, Path(args.cache), Path(args.tarball) if args.tarball else None)
		current = (root / MANIFEST).read_text(encoding="utf-8")
		wanted = generate(root, Path(tree))
	except sync_art.ToolError as error:
		print(f"icon-rows: {error}", file=sys.stderr)
		return error.code
	except ToolError as error:
		print(f"icon-rows: {error}", file=sys.stderr)
		return 2
	if wanted == current:
		print(f"icon-rows: ok ({split_block(wanted)[1].count('[[file]]')} generated row(s))")
		return 0
	if args.check:
		print(f"icon-rows: the generated block of {MANIFEST} is out of date; run scripts/icon-rows.py", file=sys.stderr)
		return 1
	(root / MANIFEST).write_text(wanted, encoding="utf-8")
	print(f"icon-rows: wrote {split_block(wanted)[1].count('[[file]]')} generated row(s) to {MANIFEST}")
	return 0


if __name__ == "__main__":
	sys.exit(main())
