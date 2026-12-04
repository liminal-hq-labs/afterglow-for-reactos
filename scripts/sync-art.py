#!/usr/bin/env python3
# Renders the pinned Afterglow art and commits it over the ReactOS files it replaces.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# assets/afterglow/art.toml pins an afterglow-themes commit (by the SHA-256 of its uncompressed tar) and lists
# which rendered file replaces which ReactOS file. This tool fetches and checks that commit, runs Afterglow's own
# render.py for each art folder, requires every output to match the SHA256SUMS Afterglow records, copies the
# outputs over the listed files and writes assets/afterglow/art-provenance.json. With --check it writes nothing and
# fails when the tree differs from a fresh render. It needs Python 3.11 or later and the standard library; the
# renderer it runs (Pillow, rsvg-convert) is the environment's. Exit codes: 0 ok, 1 a difference or a refusal,
# 2 a usage, manifest, fetch or render failure.

import argparse
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import urllib.request
from pathlib import Path

MANIFEST = "assets/afterglow/art.toml"
PROVENANCE = "assets/afterglow/art-provenance.json"
# Targets must be ReactOS files, never our own.
FORBIDDEN_TARGETS = ("assets/", "scripts/", "docs/", ".github/")

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
REPO = re.compile(r"^[\w.-]+/[\w.-]+$")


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


def sha256_bytes(data):
	return hashlib.sha256(data).hexdigest()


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
	seen = set()
	for entry in files:
		source_path = entry.get("from")
		target = entry.get("to")
		if not safe_relative(source_path) or "/" not in source_path:
			raise ToolError(2, f"{MANIFEST}: from = {source_path!r} must be <folder>/<name>, relative, without `..`")
		if not safe_relative(target):
			raise ToolError(2, f"{MANIFEST}: to = {target!r} must be a relative path inside the repository, without `..`")
		if target.startswith(FORBIDDEN_TARGETS):
			raise ToolError(2, f"{MANIFEST}: to = {target!r} is one of our own files; art replaces ReactOS files only")
		if target in seen:
			raise ToolError(2, f"{MANIFEST}: to = {target!r} appears twice")
		seen.add(target)
		tracked = subprocess.run(
			["git", "-C", str(root), "ls-files", "--error-unmatch", "--", target],
			capture_output=True,
			check=False,
		)
		if tracked.returncode != 0:
			raise ToolError(2, f"{MANIFEST}: to = {target!r} is not a tracked file")
		if not HEX64.match(str(entry.get("upstream_sha256", ""))):
			raise ToolError(2, f"{MANIFEST}: {target}: upstream_sha256 must be 64 lower-case hex characters")
		for key in ("licence", "module_licence"):
			if not str(entry.get(key, "")).strip():
				raise ToolError(2, f"{MANIFEST}: {target}: {key} is required")
	return {"source": source, "files": files}


def check_members(archive):
	for member in archive.getmembers():
		parts = member.name.split("/")
		if member.name.startswith("/") or ".." in parts:
			raise ToolError(2, f"the Afterglow archive has an unsafe path: {member.name!r}")
		if member.issym() or member.islnk() or member.isdev():
			raise ToolError(2, f"the Afterglow archive holds a link or device: {member.name!r}")


def fetch_tree(source, cache, tarball):
	"""The pinned tree under cache/<commit>, fetched and checked unless a checked copy is already there."""
	destination = cache / source["commit"]
	marker = destination / ".verified"
	if marker.is_file() and marker.read_text().strip() == source["tar_sha256"]:
		return destination
	cache.mkdir(parents=True, exist_ok=True)
	scratch = cache / f".fetch-{os.getpid()}"
	shutil.rmtree(scratch, ignore_errors=True)
	scratch.mkdir()
	try:
		compressed = scratch / "source.tar.gz"
		if tarball is not None:
			shutil.copyfile(tarball, compressed)
		else:
			url = f"https://codeload.github.com/{source['repo']}/tar.gz/{source['commit']}"
			print(f"sync-art: downloading {url}")
			try:
				with urllib.request.urlopen(url, timeout=120) as response, open(compressed, "wb") as target:
					shutil.copyfileobj(response, target, 1 << 20)
			except OSError as error:
				raise ToolError(2, f"cannot download {url}: {error}")
		raw = scratch / "source.tar"
		try:
			with gzip.open(compressed, "rb") as reader, open(raw, "wb") as writer:
				shutil.copyfileobj(reader, writer, 1 << 20)
		except (OSError, EOFError) as error:
			raise ToolError(2, f"the Afterglow download is not a gzip file: {error}")
		actual = sha256_file(raw)
		if actual != source["tar_sha256"]:
			raise ToolError(
				2, f"the Afterglow tar SHA-256 is {actual}, {MANIFEST} pins {source['tar_sha256']}; the download was discarded"
			)
		extracted = scratch / "tree"
		extracted.mkdir()
		try:
			with tarfile.open(raw) as archive:
				check_members(archive)
				archive.extractall(extracted, filter="data")
		except tarfile.TarError as error:
			raise ToolError(2, f"the Afterglow archive cannot be extracted: {error}")
		top = [entry for entry in extracted.iterdir() if entry.is_dir()]
		if len(top) != 1 or len(list(extracted.iterdir())) != 1:
			raise ToolError(2, "the Afterglow archive must have exactly one top folder")
		shutil.rmtree(destination, ignore_errors=True)
		top[0].replace(destination)
		marker.write_text(actual + "\n")
	finally:
		shutil.rmtree(scratch, ignore_errors=True)
	return destination


def use_source(source, directory, checking):
	"""An already-extracted tree, accepted only when its .verified marker holds the pinned tar hash."""
	if checking and os.environ.get("CI"):
		raise ToolError(1, "--source is not allowed with --check in CI; CI always downloads and checks the pin")
	marker = directory / ".verified"
	recorded = marker.read_text().strip() if marker.is_file() else ""
	if recorded != source["tar_sha256"]:
		raise ToolError(1, f"{directory}: .verified holds {recorded or 'nothing'}, {MANIFEST} pins {source['tar_sha256']}")
	return directory


def read_sums(path):
	sums = {}
	for line in path.read_text(encoding="utf-8").splitlines():
		fields = line.split()
		if len(fields) == 2:
			sums[fields[1].lstrip("*")] = fields[0]
	return sums


def render_folder(tree, folder, names, scratch):
	"""Run one art folder's render.py and return {name: path} for the outputs named, each checked against SHA256SUMS."""
	art = tree / folder
	tool = art / "render.py"
	sums_file = art / "SHA256SUMS"
	if not tool.is_file() or not sums_file.is_file():
		raise ToolError(2, f"{folder} needs render.py and SHA256SUMS in the pinned Afterglow tree")
	masters = art / "SHA256SUMS.masters"
	if masters.is_file():
		for name, expected in read_sums(masters).items():
			if not (art / name).is_file() or sha256_file(art / name) != expected:
				raise ToolError(2, f"{folder}/{name} does not match SHA256SUMS.masters; the tree was edited after it was checked")
	output = scratch / "out" / folder
	output.mkdir(parents=True)
	environment = {
		"PATH": os.environ.get("PATH", ""),
		"HOME": str(scratch),
		"LC_ALL": "C.UTF-8",
		"TZ": "UTC",
		"PYTHONHASHSEED": "0",
	}
	done = subprocess.run(
		[sys.executable, "-I", str(tool), str(output)],
		cwd=scratch,
		env=environment,
		capture_output=True,
		text=True,
		check=False,
	)
	if done.returncode != 0:
		raise ToolError(2, f"{folder}/render.py failed: {(done.stderr or done.stdout).strip()[-400:]}")
	recorded = read_sums(sums_file)
	rendered = {}
	for name in names:
		path = output / name
		if name not in recorded:
			raise ToolError(2, f"{folder}/SHA256SUMS has no sum for {name}")
		if not path.is_file():
			raise ToolError(2, f"{folder}/render.py wrote no {name}")
		actual = sha256_file(path)
		if actual != recorded[name]:
			raise ToolError(
				2, f"{name} renders as {actual}, Afterglow records {recorded[name]}; the renderer or its libraries differ"
			)
		rendered[name] = path
	return rendered, output


def provenance_text(manifest, sums):
	source = manifest["source"]
	files = [
		{
			"path": entry["to"],
			"from": entry["from"],
			"sha256": sums[entry["to"]],
			"upstream_sha256": entry["upstream_sha256"],
			"licence": entry["licence"],
			"module_licence": entry["module_licence"],
		}
		for entry in sorted(manifest["files"], key=lambda item: item["to"])
	]
	document = {
		"generator": "scripts/sync-art.py",
		"note": "Generated; do not edit. Each file below is Afterglow art rendered from the masters at this commit and committed over the ReactOS file at path.",
		"source": {
			"repo": source["repo"],
			"commit": source["commit"],
			"tar_sha256": source["tar_sha256"],
			"url": f"https://codeload.github.com/{source['repo']}/tar.gz/{source['commit']}",
		},
		"files": files,
	}
	return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def write_atomic(path, data):
	path.parent.mkdir(parents=True, exist_ok=True)
	handle, name = tempfile.mkstemp(dir=path.parent, prefix=".art-")
	try:
		with os.fdopen(handle, "wb") as writer:
			writer.write(data)
		os.chmod(name, 0o644)
		os.replace(name, path)
	except BaseException:
		if os.path.exists(name):
			os.unlink(name)
		raise


def recorded_hashes(root):
	"""{path: sha256} from the committed provenance file, empty when it is missing or unreadable."""
	try:
		document = json.loads((root / PROVENANCE).read_text(encoding="utf-8"))
		return {item["path"]: item["sha256"] for item in document.get("files", [])}
	except (OSError, ValueError, KeyError, TypeError):
		return {}


def run(args):
	root = Path(args.root).resolve()
	manifest = load_manifest(root)
	source = manifest["source"]
	checking = args.check
	if args.source:
		tree = use_source(source, Path(args.source), checking)
	else:
		tree = fetch_tree(source, Path(args.cache), Path(args.tarball) if args.tarball else None)

	scratch = Path(tempfile.mkdtemp(prefix="sync-art-"))
	try:
		folders = {}
		for entry in manifest["files"]:
			folder, _, name = entry["from"].rpartition("/")
			folders.setdefault(folder, []).append(name)
		rendered = {}
		for folder, names in folders.items():
			outputs, output_dir = render_folder(tree, folder, sorted(set(names)), scratch)
			rendered[folder] = outputs
			if args.keep_render:
				shutil.copytree(output_dir, Path(args.keep_render) / folder, dirs_exist_ok=True)

		contents = {}
		sums = {}
		for entry in manifest["files"]:
			folder, _, name = entry["from"].rpartition("/")
			contents[entry["to"]] = rendered[folder][name].read_bytes()
			sums[entry["to"]] = sha256_bytes(contents[entry["to"]])
		expected_provenance = provenance_text(manifest, sums)
		provenance_path = root / PROVENANCE
		current_provenance = provenance_path.read_text(encoding="utf-8") if provenance_path.is_file() else None

		if checking:
			return check(root, manifest, contents, sums, expected_provenance, current_provenance)
		return sync(root, manifest, contents, sums, expected_provenance, current_provenance, args.force)
	finally:
		shutil.rmtree(scratch, ignore_errors=True)


def check(root, manifest, contents, sums, expected_provenance, current_provenance):
	problems = []
	for entry in manifest["files"]:
		target = root / entry["to"]
		actual = sha256_file(target) if target.is_file() else "missing"
		if actual != sums[entry["to"]]:
			problems.append(f"{entry['to']} is {actual}, a fresh render is {sums[entry['to']]}")
	if current_provenance != expected_provenance:
		problems.append(f"{PROVENANCE} differs from the one regenerated from {MANIFEST}; run scripts/sync-art.py")
	for problem in problems:
		print(f"sync-art: {problem}")
	if problems:
		print("sync-art: to restore a stock file instead, run `git checkout 0.4.16-release -- <path>` and remove its entry from the manifest")
		return 1
	print(f"sync-art: check ok ({len(manifest['files'])} file(s))")
	return 0


def sync(root, manifest, contents, sums, expected_provenance, current_provenance, force):
	last = recorded_hashes(root)
	refused = False
	for entry in manifest["files"]:
		path = entry["to"]
		target = root / path
		actual = sha256_file(target) if target.is_file() else None
		if actual == sums[path]:
			print(f"sync-art: unchanged {path}")
		elif force or actual in (entry["upstream_sha256"], last.get(path)):
			write_atomic(target, contents[path])
			print(f"sync-art: written {path} ({sums[path]})")
		else:
			refused = True
			print(
				f"sync-art: refused {path} is {actual}, neither the 0.4.16 file ({entry['upstream_sha256']}) "
				f"nor the last render ({last.get(path, 'none')}); upstream changed it or it was edited by hand. "
				"Update upstream_sha256 or pass --force"
			)
	if refused:
		return 1
	if current_provenance != expected_provenance:
		write_atomic(root / PROVENANCE, expected_provenance.encode("utf-8"))
		print(f"sync-art: written {PROVENANCE}")
	else:
		print(f"sync-art: unchanged {PROVENANCE}")
	return 0


def main(argv=None):
	if sys.version_info < (3, 11):
		print("sync-art: Python 3.11 or later is required", file=sys.stderr)
		return 2
	default_root = Path(__file__).resolve().parent.parent
	default_cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "afterglow-for-reactos" / "afterglow"
	parser = argparse.ArgumentParser(description="Render the pinned Afterglow art over the ReactOS files it replaces.")
	parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if the tree differs from a fresh render")
	parser.add_argument("--tarball", metavar="FILE", help="a local .tar.gz used instead of the download, checked the same way")
	parser.add_argument("--source", metavar="DIR", help="an already-extracted tree whose .verified holds the pinned tar hash")
	parser.add_argument("--cache", metavar="DIR", default=str(default_cache), help="where fetched trees are kept (default: %(default)s)")
	parser.add_argument("--keep-render", metavar="DIR", help="copy the raw render outputs, previews included, to DIR")
	parser.add_argument("--force", action="store_true", help="overwrite a target whose current hash is unexpected")
	parser.add_argument("--root", metavar="DIR", default=str(default_root), help="the repository to work on (default: this one)")
	args = parser.parse_args(argv)
	if args.tarball and args.source:
		parser.error("--tarball and --source cannot be used together")
	try:
		return run(args)
	except ToolError as error:
		print(f"sync-art: {error}", file=sys.stderr)
		return error.code


if __name__ == "__main__":
	sys.exit(main())
