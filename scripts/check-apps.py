#!/usr/bin/env python3
# Checks that the built Liminal HQ programs committed in this tree are the ones assets/afterglow/apps.toml pins.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# assets/afterglow/apps.toml pins a commit of each repository the programs come from, a `[source.NAME]` table apiece (today
# liminal-hq-labs/afterglow-porchlight and liminal-hq-labs/afterfetch), and lists each file taken from one of them
# (`source`, `name`, `to`, `sha256`, `bytes`, two licences, and for a program a `title`). This tool requires every listed file to
# exist where `to` says, to have exactly that size and SHA-256, to be named by the CMakeLists.txt beside it, and, when the
# entry has a `title`, to carry those words, so the file the ISO build installs is the file the manifest describes. It
# does not build anything: the program's own repository builds the file, and `--measure FILE` prints the `sha256` and
# `bytes` lines for a new one. It is the savers' check (check-savers.py) without the saver list and the saver title, for
# programs that are not screen savers. It needs Python 3.11 or later and the standard library. Exit codes: 0 ok, 1 a
# difference, 2 a usage or manifest failure.

import argparse
import hashlib
import re
import sys
import tomllib
from pathlib import Path

MANIFEST = "assets/afterglow/apps.toml"
# A built file may only live inside one of ReactOS's own module folders, where the build installs it.
MODULE_ROOTS = ("base/", "boot/", "dll/", "drivers/", "hal/", "media/", "modules/", "ntoskrnl/", "sdk/", "subsystems/", "win32ss/")
FORBIDDEN_TARGETS = ("assets/", "scripts/", "docs/", ".github/")

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
REPO = re.compile(r"^[\w.-]+/[\w.-]+$")
NAME = re.compile(r"^[A-Za-z0-9_.-]+$")


class ToolError(Exception):
	def __init__(self, code, message):
		super().__init__(message)
		self.code = code


def sha256_file(path):
	digest = hashlib.sha256()
	with open(path, "rb") as handle:
		for block in iter(lambda: handle.read(1 << 20), b""):
			digest.update(block)
	return digest.hexdigest()


def safe_relative(value):
	"""True for a relative path with no backslash, no empty part and no `..`."""
	if not isinstance(value, str) or not value or value.startswith("/") or "\\" in value:
		return False
	return all(part not in ("", "..") for part in value.split("/"))


def load_manifest(root):
	path = root / MANIFEST
	try:
		with open(path, "rb") as handle:
			data = tomllib.load(handle)
	except (OSError, tomllib.TOMLDecodeError) as error:
		raise ToolError(2, f"{MANIFEST}: cannot read: {error}")
	sources = data.get("source", {})
	if not isinstance(sources, dict) or not sources:
		raise ToolError(2, f"{MANIFEST}: no [source.NAME] table")
	for key, source in sources.items():
		if not isinstance(source, dict) or not NAME.match(key):
			raise ToolError(2, f"{MANIFEST}: [source.{key}] must be a table with a plain name")
		if not REPO.match(str(source.get("repo", ""))):
			raise ToolError(2, f"{MANIFEST}: source.{key}.repo must look like owner/name")
		if not HEX40.match(str(source.get("commit", ""))):
			raise ToolError(2, f"{MANIFEST}: source.{key}.commit must be 40 lower-case hex characters")
		if not HEX64.match(str(source.get("tar_sha256", ""))):
			raise ToolError(2, f"{MANIFEST}: source.{key}.tar_sha256 must be 64 lower-case hex characters")
	files = data.get("file", [])
	if not files:
		raise ToolError(2, f"{MANIFEST}: no [[file]] entry")
	seen = set()
	for entry in files:
		name = entry.get("name")
		target = entry.get("to")
		if not isinstance(name, str) or not NAME.match(name):
			raise ToolError(2, f"{MANIFEST}: name = {name!r} must be a plain file name")
		if entry.get("source") not in sources:
			raise ToolError(2, f"{MANIFEST}: {name}: source = {entry.get('source')!r} is not one of {', '.join(sources)}")
		if not safe_relative(target) or not target.startswith(MODULE_ROOTS) or target.startswith(FORBIDDEN_TARGETS):
			raise ToolError(2, f"{MANIFEST}: {name}: to = {target!r} must be a relative path inside a ReactOS module folder, without `..`")
		if target.rsplit("/", 1)[-1] != name:
			raise ToolError(2, f"{MANIFEST}: {name}: to = {target!r} must end in the file's name")
		if target in seen:
			raise ToolError(2, f"{MANIFEST}: to = {target!r} appears twice")
		seen.add(target)
		if not HEX64.match(str(entry.get("sha256", ""))):
			raise ToolError(2, f"{MANIFEST}: {name}: sha256 must be 64 lower-case hex characters")
		size = entry.get("bytes")
		if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
			raise ToolError(2, f"{MANIFEST}: {name}: bytes must be a positive integer")
		if "title" in entry and not str(entry["title"]).strip():
			raise ToolError(2, f"{MANIFEST}: {name}: title may not be empty")
		for key in ("licence", "module_licence"):
			if not str(entry.get(key, "")).strip():
				raise ToolError(2, f"{MANIFEST}: {name}: {key} is required")
	return {"sources": sources, "files": files}


def check(root, manifest):
	problems = []
	for entry in manifest["files"]:
		target = root / entry["to"]
		if not target.is_file():
			problems.append(f"{entry['to']} is missing")
			continue
		size = target.stat().st_size
		if size != entry["bytes"]:
			problems.append(f"{entry['to']} is {size} bytes, {MANIFEST} says {entry['bytes']}")
		actual = sha256_file(target)
		if actual != entry["sha256"]:
			problems.append(f"{entry['to']} has SHA-256 {actual}, {MANIFEST} says {entry['sha256']}")
		cmake = target.parent / "CMakeLists.txt"
		if not cmake.is_file() or entry["name"] not in cmake.read_text(encoding="utf-8", errors="replace"):
			problems.append(f"{cmake.relative_to(root).as_posix()} does not name {entry['name']}, so the build would not install it")
		if "title" in entry and entry["title"].encode("utf-8") not in target.read_bytes():
			problems.append(f"{entry['to']} does not carry the title {entry['title']!r}, so it is not the program the manifest describes")
	for problem in problems:
		print(f"check-apps: {problem}")
	if problems:
		print(f"check-apps: rebuild the file from the pinned commit, or update {MANIFEST} to match it (docs/apps.md)")
		return 1
	pins = ", ".join(f"{source['repo']}@{source['commit'][:12]}" for source in manifest["sources"].values())
	print(f"check-apps: check ok ({len(manifest['files'])} file(s), source {pins})")
	return 0


def measure(path):
	target = Path(path)
	if not target.is_file():
		raise ToolError(2, f"{path}: not a file")
	print(f'sha256 = "{sha256_file(target)}"')
	print(f"bytes = {target.stat().st_size}")
	return 0


def main(argv=None):
	if sys.version_info < (3, 11):
		print("check-apps: Python 3.11 or later is required", file=sys.stderr)
		return 2
	default_root = Path(__file__).resolve().parent.parent
	parser = argparse.ArgumentParser(description="Check the committed built programs against assets/afterglow/apps.toml.")
	parser.add_argument("--check", action="store_true", help="check the committed files (the default; writes nothing)")
	parser.add_argument("--measure", metavar="FILE", help="print the sha256 and bytes lines for FILE, for a new manifest entry, and exit")
	parser.add_argument("--root", metavar="DIR", default=str(default_root), help="the repository to check (default: this one)")
	args = parser.parse_args(argv)
	try:
		if args.measure:
			return measure(args.measure)
		return check(Path(args.root).resolve(), load_manifest(Path(args.root).resolve()))
	except ToolError as error:
		print(f"check-apps: {error}", file=sys.stderr)
		return error.code


if __name__ == "__main__":
	sys.exit(main())
