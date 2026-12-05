#!/usr/bin/env python3
# Checks that the built Liminal HQ programs committed in this tree are the ones assets/afterglow/savers.toml pins.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# assets/afterglow/savers.toml pins a commit of liminal-hq-labs/afterglow-savers and lists each file built from it
# (`name`, `to`, `sha256`, `bytes`, two licences). This tool requires every listed file to exist where `to` says, to
# have exactly that size and SHA-256, to be named by the CMakeLists.txt beside it, and to carry its `title` (the
# description string Display Properties lists the saver under), so the file the ISO build installs is the file the
# manifest describes. The module list in base/applications/screensavers/CMakeLists.txt must add the manifest's savers and
# nothing else, so no ReactOS saver is built beside them (SHELL-28). It does not build anything: the saver repository's own build makes the file, and
# `--measure FILE` prints the `sha256` and `bytes` lines for a new one. It needs Python 3.11 or later and the standard
# library. Exit codes: 0 ok, 1 a difference, 2 a usage or manifest failure.

import argparse
import hashlib
import re
import sys
import tomllib
from pathlib import Path

MANIFEST = "assets/afterglow/savers.toml"
# A built file may only live inside one of ReactOS's own module folders, where the build installs it.
MODULE_ROOTS = ("base/", "boot/", "dll/", "drivers/", "hal/", "media/", "modules/", "ntoskrnl/", "sdk/", "subsystems/", "win32ss/")
FORBIDDEN_TARGETS = ("assets/", "scripts/", "docs/", ".github/")

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
REPO = re.compile(r"^[\w.-]+/[\w.-]+$")
NAME = re.compile(r"^[A-Za-z0-9_.-]+$")
# The module list for the savers: every saver this disc builds is a line in it.
SAVER_LIST = "base/applications/screensavers/CMakeLists.txt"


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
	source = data.get("source", {})
	if not REPO.match(str(source.get("repo", ""))):
		raise ToolError(2, f"{MANIFEST}: source.repo must look like owner/name")
	if not HEX40.match(str(source.get("commit", ""))):
		raise ToolError(2, f"{MANIFEST}: source.commit must be 40 lower-case hex characters")
	if not HEX64.match(str(source.get("tar_sha256", ""))):
		raise ToolError(2, f"{MANIFEST}: source.tar_sha256 must be 64 lower-case hex characters")
	files = data.get("file", [])
	if not files:
		raise ToolError(2, f"{MANIFEST}: no [[file]] entry")
	seen = set()
	for entry in files:
		name = entry.get("name")
		target = entry.get("to")
		if not isinstance(name, str) or not NAME.match(name):
			raise ToolError(2, f"{MANIFEST}: name = {name!r} must be a plain file name")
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
		if not str(entry.get("title", "")).strip():
			raise ToolError(2, f"{MANIFEST}: {name}: title is required (the name Display Properties lists)")
		for key in ("licence", "module_licence"):
			if not str(entry.get(key, "")).strip():
				raise ToolError(2, f"{MANIFEST}: {name}: {key} is required")
	return {"source": source, "files": files}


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
		if entry["title"].encode("utf-16-le") not in target.read_bytes():
			problems.append(f"{entry['to']} does not carry the title {entry['title']!r}, so Display Properties would list it under another name")
	problems.extend(check_module_list(root, manifest))
	for problem in problems:
		print(f"check-savers: {problem}")
	if problems:
		print(f"check-savers: rebuild the file from the pinned commit, or update {MANIFEST} to match it (docs/savers.md)")
		return 1
	print(f"check-savers: check ok ({len(manifest['files'])} file(s), source {manifest['source']['repo']}@{manifest['source']['commit'][:12]})")
	return 0


def check_module_list(root, manifest):
	"""The savers' module list adds each manifest module and no other, so no stock saver is built."""
	listing = root / SAVER_LIST
	if not listing.is_file():
		return []
	prefix = SAVER_LIST.rsplit("/", 1)[0] + "/"
	wanted = {entry["to"][len(prefix):].split("/")[0] for entry in manifest["files"] if entry["to"].startswith(prefix)}
	text = "\n".join(line.split("#", 1)[0] for line in listing.read_text(encoding="utf-8", errors="replace").splitlines())
	listed = set(re.findall(r"add_subdirectory\(\s*([^\s)]+)\s*\)", text))
	problems = [f"{SAVER_LIST} does not add {folder}" for folder in sorted(wanted - listed)]
	problems += [f"{SAVER_LIST} adds {folder}, which {MANIFEST} does not list, so a saver that is not Afterglow's would be built" for folder in sorted(listed - wanted)]
	return problems


def measure(path):
	target = Path(path)
	if not target.is_file():
		raise ToolError(2, f"{path}: not a file")
	print(f'sha256 = "{sha256_file(target)}"')
	print(f"bytes = {target.stat().st_size}")
	return 0


def main(argv=None):
	if sys.version_info < (3, 11):
		print("check-savers: Python 3.11 or later is required", file=sys.stderr)
		return 2
	default_root = Path(__file__).resolve().parent.parent
	parser = argparse.ArgumentParser(description="Check the committed built programs against assets/afterglow/savers.toml.")
	parser.add_argument("--check", action="store_true", help="check the committed files (the default; writes nothing)")
	parser.add_argument("--measure", metavar="FILE", help="print the sha256 and bytes lines for FILE, for a new manifest entry, and exit")
	parser.add_argument("--root", metavar="DIR", default=str(default_root), help="the repository to check (default: this one)")
	args = parser.parse_args(argv)
	try:
		if args.measure:
			return measure(args.measure)
		return check(Path(args.root).resolve(), load_manifest(Path(args.root).resolve()))
	except ToolError as error:
		print(f"check-savers: {error}", file=sys.stderr)
		return error.code


if __name__ == "__main__":
	sys.exit(main())
