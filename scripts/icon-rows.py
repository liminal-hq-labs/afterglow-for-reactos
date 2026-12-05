#!/usr/bin/env python3
# Writes the icon and bitmap rows of assets/afterglow/art.toml from the pinned Afterglow icon map and the tree's own resource files.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# afterglow-themes keeps `desktop/icons/map.json`: for each Afterglow icon, the module and icon group (or resource
# name) of the ReactOS icon it replaces. About 400 rows of art.toml follow from it, so they are generated (ART-27)
# into the block between `# BEGIN generated icon rows` and `# END generated icon rows`, sorted by target. Rows outside
# the block are written by hand and win over a generated row for the same file.
#
# The map's `bitmaps` list works the same way (ART-41): each entry whose file the icon renderer writes (`desktop/icons/bmp/`, listed in
# SHA256SUMS) names a module and a resource number or name; the tool finds the `BITMAP` statement in the module's `.rc` files and writes a row
# from `desktop/icons/bmp/<file>.bmp` to the bitmap file, into the block between `# BEGIN generated bitmap rows` and `# END generated bitmap rows`.
# Bitmaps that other folders of the art repository render (cards, dialogs, setup, wallpapers) keep their hand-written rows, and a bitmap file
# named in assets/afterglow/bitmaps-keep.toml gets no row.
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
BITMAP_KEEP = "assets/afterglow/bitmaps-keep.toml"
LICENCES = "assets/afterglow/module-licences.toml"
BEGIN = "# BEGIN generated icon rows"
END = "# END generated icon rows"
BITMAP_BEGIN = "# BEGIN generated bitmap rows"
BITMAP_END = "# END generated bitmap rows"
UPSTREAM_REF = "0.4.16-release"
ICON_ART = "desktop/icons/ico/{}.ico"
ICON_DIR = "desktop/icons/"
BITMAP_ART = "desktop/icons/bmp/{}.bmp"
EXTENSION = {"ICON": "ico", "BITMAP": "bmp", "AVI": "avi"}
SKIP_FOLDERS = ("media/themes/", "modules/rostests/", "sdk/")  # the stock msstyles themes hold ReactOS's own style bitmaps, which the Afterglow style replaces
SKIP_DIRS = {".git", "output-MinGW-i386", "obj", "out"}

RESOURCE_LINE = re.compile(r'^[ \t]*([A-Za-z_][A-Za-z_0-9]*|\d+|0[xX][0-9a-fA-F]+)[ \t]+(ICON|BITMAP|AVI)\b([^\n]*)$', re.M | re.I)
RESOURCE_FILE = re.compile(r'"([^"\n]+\.(?:ico|bmp|avi))"|([^\s"]+\.(?:ico|bmp|avi))\b', re.I)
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


def strip_block_comments(text):
	"""`text` without its /* ... */ comments, the line breaks kept."""
	return re.sub(r'/\*.*?\*/', lambda match: re.sub(r'[^\n]', '', match.group(0)), text, flags=re.S)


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


def scan(root, kinds=("ICON",)):
	"""Every statement of the given kinds (ICON, BITMAP, AVI) in the tree's .rc files outside media/themes, modules/rostests and sdk, resolved as far as the tree allows.

	A slot is {kind, rc, ident, group, file, exists, module, target, built}: `group` is the resource number as text (None when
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
			text = strip_block_comments(read(rc))
			for match in RESOURCE_LINE.finditer(text):
				kind = match.group(2).upper()
				if kind not in kinds:
					continue
				found = RESOURCE_FILE.search(match.group(3))
				if not found or not (found.group(1) or found.group(2)).lower().endswith("." + EXTENSION[kind]):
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
					"kind": kind,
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


def split_block(text, begin=BEGIN, end=END):
	"""(before, block, after) around the fence, the fence lines themselves kept with before and after."""
	start = text.find(begin)
	stop = text.find(end)
	if start < 0 or stop < start:
		raise ToolError(f"{MANIFEST} has no `{begin}` and `{end}` lines")
	start = text.index("\n", start) + 1
	return text[:start], text[start:stop], text[stop:]


def references(icon_map):
	"""[(art id, module stem, group or name)] from map.json: each icon's `resource` and its `also` list."""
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
			found.append((icon["id"], ICON_ART.format(icon["id"]), module, group, name))
	return found


def bitmap_references(icon_map, sums):
	"""[(art key, art path, module, resource or None, name)] for the map's bitmaps that the icon renderer writes.

	An entry whose file is in SHA256SUMS (as `bmp/<file>` or as it is named) belongs to this tool; one that another folder of the
	art repository renders (cards, dialogs, setup) keeps its hand-written row. An entry that names `bmp/` and is not in the sums is
	an error, which `plan` reports.
	"""
	found = []
	for item in icon_map.get("bitmaps", []):
		name = item["bitmap"]
		path = next((candidate for candidate in (name, "bmp/" + name) if candidate in sums), None)
		if path is None and not name.startswith("bmp/"):
			continue
		resource = item.get("resource")
		if isinstance(resource, str) and not resource.isdigit():
			resource, ident = None, resource
		else:
			ident = item.get("name")
		found.append((Path(name).stem, ICON_DIR + (path or name), item["module"], resource, ident))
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


ARTICLE = {"ICON": "an ICON", "BITMAP": "a BITMAP", "AVI": "an AVI"}


def plan(refs, sums, slots, keep, licences, hand, recorded, upstream, kind="ICON", keep_name=KEEP):
	"""The rows to generate: [{from, to, note, upstream_sha256, upstream_bytes, module_licence}] sorted by target.

	`refs` is [(art key, art path, module, group, name)], `sums` the set of rendered files (relative to desktop/icons), `slots` the
	scanned resource lines of `kind`, `hand` the set of targets with a hand-written row, `recorded` {target: (sha, bytes)} from the
	current block, and `upstream` a function target -> (sha, bytes) or None.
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
	paths = {}
	for art, path, module, group, name in refs:
		if path.removeprefix(ICON_DIR) not in sums:
			errors.append(f"map.json {kind.lower()} {art}: no {path} in SHA256SUMS")
			continue
		paths[art] = path
		candidates = [slot for slot in by_stem.get(stem(module), []) if slot["built"]]
		if group is not None:
			hits = [slot for slot in candidates if slot["group"] == str(group)]
		else:
			hits = [slot for slot in candidates if slot["ident"] == name]
		if not hits and not [slot for slot in by_stem.get(stem(module), []) if not slot["built"]]:
			errors.append(f"map.json {kind.lower()} {art}: {module} {group if group is not None else name} is not {ARTICLE[kind]} line of any module in the tree")
		for slot in hits:
			if slot["file"] is None:
				errors.append(f"map.json {kind.lower()} {art}: {slot['rc']} {slot['ident']} names {slot['named']}, which is not in the tree")
				continue
			chosen.setdefault(slot["file"], {}).setdefault(art, []).append((module, slot))
	rows = []
	for file, arts in sorted(chosen.items()):
		if file in kept or file in hand:
			continue
		if len(arts) > 1:
			winner = winners.get(file)
			if winner not in arts:
				errors.append(f"{file} gets two pieces of art ({', '.join(sorted(arts))}); name the winner in a [[shared]] entry of {keep_name}")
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
			"from": paths[art],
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


def rows_body(rows):
	body = "\n".join(row_text(row) for row in rows)
	return ("\n" + body + "\n") if body else "\n"


def generate(root, tree, upstream=None):
	"""The new text of art.toml for the tree at `root` and the pinned Afterglow tree `tree`."""
	text = (root / MANIFEST).read_text(encoding="utf-8")
	upstream = upstream or (lambda target: git_upstream(root, target))
	icon_block = split_block(text)[1]
	icon_map = json.loads(read(tree / "desktop/icons/map.json"))
	sums = {}
	for line in read(tree / "desktop/icons/SHA256SUMS").splitlines():
		fields = line.split(None, 1)
		if len(fields) == 2:
			sums[fields[1].lstrip("*")] = fields[0]
	bitmaps = bitmap_references(icon_map, sums)
	bitmap_block = split_block(text, BITMAP_BEGIN, BITMAP_END)[1] if bitmaps else ""
	try:
		hand = {entry["to"] for entry in tomllib.loads(strip_blocks(text)).get("file", [])}
	except tomllib.TOMLDecodeError as error:
		raise ToolError(f"{MANIFEST} does not parse: {error}")
	licences = load_toml(root, LICENCES, True).get("module", {})
	slots = scan(root, ("ICON", "BITMAP"))
	icon_rows = plan(references(icon_map), set(sums), [slot for slot in slots if slot["kind"] == "ICON"], load_toml(root, KEEP, False),
		licences, hand, block_rows(icon_block), upstream)
	out = replace_block(text, BEGIN, END, rows_body(icon_rows))
	if bitmaps:
		bitmap_rows = plan(bitmaps, set(sums), [slot for slot in slots if slot["kind"] == "BITMAP"], load_toml(root, BITMAP_KEEP, False),
			licences, hand, block_rows(bitmap_block), upstream, "BITMAP", BITMAP_KEEP)
		out = replace_block(out, BITMAP_BEGIN, BITMAP_END, rows_body(bitmap_rows))
	return out


def count_rows(text):
	total = split_block(text)[1].count("[[file]]")
	if BITMAP_BEGIN in text:
		total += split_block(text, BITMAP_BEGIN, BITMAP_END)[1].count("[[file]]")
	return total


def strip_blocks(text):
	"""The manifest without its generated blocks: the hand-written rows only."""
	for begin, end in ((BEGIN, END), (BITMAP_BEGIN, BITMAP_END)):
		start = text.find(begin)
		stop = text.find(end)
		if 0 <= start < stop:
			text = text[:start] + text[stop:]
	return text


def replace_block(text, begin, end, body):
	before, _, after = split_block(text, begin, end)
	return before + body + after


def main(argv=None):
	if sys.version_info < (3, 11):
		print("icon-rows: Python 3.11 or later is required", file=sys.stderr)
		return 2
	default_root = Path(__file__).resolve().parent.parent
	default_cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "afterglow-for-reactos" / "afterglow"
	parser = argparse.ArgumentParser(description="Write the generated icon and bitmap rows of art.toml from the pinned icon map.")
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
		print(f"icon-rows: ok ({count_rows(wanted)} generated row(s))")
		return 0
	if args.check:
		print(f"icon-rows: the generated block of {MANIFEST} is out of date; run scripts/icon-rows.py", file=sys.stderr)
		return 1
	(root / MANIFEST).write_text(wanted, encoding="utf-8")
	print(f"icon-rows: wrote {count_rows(wanted)} generated row(s) to {MANIFEST}")
	return 0


if __name__ == "__main__":
	sys.exit(main())
