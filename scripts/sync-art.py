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
#
# A row either replaces a tracked ReactOS file (it gives that file's upstream_sha256) or, with `new = true`, creates
# a file the tree does not have yet (it gives no upstream_sha256). `--pin COMMIT` prints the tar SHA-256 to put in the
# manifest for a commit, computed the same way the check is.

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
# A new file may only be created inside one of ReactOS's own module folders.
NEW_FILE_ROOTS = ("base/", "boot/", "dll/", "drivers/", "hal/", "media/", "modules/", "ntoskrnl/", "sdk/", "subsystems/", "win32ss/")

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
REPO = re.compile(r"^[\w.-]+/[\w.-]+$")
# An art folder's renderer is `render.py`, except for the folders whose generator writes the final files itself.
RENDERERS = {"desktop/avi": "gen_avi.py"}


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


def is_tracked(root, target):
	tracked = subprocess.run(["git", "-C", str(root), "ls-files", "--error-unmatch", "--", target], capture_output=True, check=False)
	return tracked.returncode == 0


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
	recorded = recorded_entries(root)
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
		is_new = entry.get("new", False)
		if not isinstance(is_new, bool):
			raise ToolError(2, f"{MANIFEST}: {target}: new must be true or false")
		if is_new:
			if "upstream_sha256" in entry:
				raise ToolError(2, f"{MANIFEST}: {target}: a `new = true` row has no upstream_sha256; there is no upstream file")
			if not target.startswith(NEW_FILE_ROOTS):
				raise ToolError(2, f"{MANIFEST}: {target}: a new file must go under one of {', '.join(NEW_FILE_ROOTS)}")
			ignored = subprocess.run(["git", "-C", str(root), "check-ignore", "-q", "--", target], check=False)
			if ignored.returncode == 0:
				raise ToolError(2, f"{MANIFEST}: {target}: git ignores this path, so the new file would never be committed")
			earlier = recorded.get(target)
			if earlier is None:
				if (root / target).exists() or is_tracked(root, target):
					raise ToolError(2, f"{MANIFEST}: {target}: `new = true` but the file already exists; drop `new` to replace it")
			elif not earlier.get("new"):
				raise ToolError(2, f"{MANIFEST}: {target}: the provenance records this as a replaced file, not a new one")
		else:
			if not is_tracked(root, target):
				raise ToolError(2, f"{MANIFEST}: to = {target!r} is not a tracked file; add `new = true` to create it")
			if not (root / target).is_file():
				raise ToolError(2, f"{MANIFEST}: to = {target!r} is tracked but missing from the working tree")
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


def fetch_compressed(source, compressed, tarball):
	"""The pinned commit's .tar.gz, from a local file or the download."""
	if tarball is not None:
		shutil.copyfile(tarball, compressed)
		return
	url = f"https://codeload.github.com/{source['repo']}/tar.gz/{source['commit']}"
	print(f"sync-art: downloading {url}", file=sys.stderr)
	try:
		with urllib.request.urlopen(url, timeout=120) as response, open(compressed, "wb") as target:
			shutil.copyfileobj(response, target, 1 << 20)
	except OSError as error:
		raise ToolError(2, f"cannot download {url}: {error}")


def gunzip(compressed, raw):
	try:
		with gzip.open(compressed, "rb") as reader, open(raw, "wb") as writer:
			shutil.copyfileobj(reader, writer, 1 << 20)
	except (OSError, EOFError) as error:
		raise ToolError(2, f"the Afterglow download is not a gzip file: {error}")


def print_pin(root, commit, tarball):
	"""Print the tar SHA-256 of a commit, the value to put in the manifest's tar_sha256."""
	if not HEX40.match(commit):
		raise ToolError(2, "--pin needs a 40 character lower-case commit id")
	repo = "liminal-hq/afterglow-themes"
	try:
		repo = load_manifest(root)["source"]["repo"]
	except ToolError:
		pass
	scratch = Path(tempfile.mkdtemp(prefix="sync-art-pin-"))
	try:
		fetch_compressed({"repo": repo, "commit": commit}, scratch / "source.tar.gz", Path(tarball) if tarball else None)
		gunzip(scratch / "source.tar.gz", scratch / "source.tar")
		print(sha256_file(scratch / "source.tar"))
	finally:
		shutil.rmtree(scratch, ignore_errors=True)
	return 0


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
		fetch_compressed(source, compressed, tarball)
		raw = scratch / "source.tar"
		gunzip(compressed, raw)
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
		fields = line.strip().split(None, 1)  # a name may hold spaces ("Dusk Light.bmp"), so only the first space splits
		if len(fields) == 2:
			sums[fields[1].lstrip("*")] = fields[0]
	return sums


def renderer(folder):
	"""The name of the script that renders an art folder."""
	return RENDERERS.get(folder, "render.py")


def split_from(tree, source_path):
	"""Split a manifest `from` into the art folder and the output name.

	The art folder is the nearest folder above the file that holds its renderer (render.py, or the script RENDERERS names), so `desktop/icons/ico/error.ico` is the
	output `ico/error.ico` of `desktop/icons`. The tree's top level is never an art folder.
	"""
	parts = source_path.split("/")
	for count in range(len(parts) - 1, 0, -1):
		folder = "/".join(parts[:count])
		if (tree / folder / renderer(folder)).is_file():
			return folder, "/".join(parts[count:])
	raise ToolError(2, f"{source_path}: no folder above it in the pinned Afterglow tree has a render.py")


def render_folder(tree, folder, names, scratch):
	"""Run one art folder's render.py and return {name: path} for the outputs named, each checked against SHA256SUMS."""
	art = tree / folder
	tool = art / renderer(folder)
	sums_file = art / "SHA256SUMS"
	if not tool.is_file() or not sums_file.is_file():
		raise ToolError(2, f"{folder} needs {renderer(folder)} and SHA256SUMS in the pinned Afterglow tree")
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
		raise ToolError(2, f"{folder}/{renderer(folder)} failed: {(done.stderr or done.stdout).strip()[-400:]}")
	recorded = read_sums(sums_file)
	rendered = {}
	for name in names:
		path = output / name
		if name not in recorded:
			raise ToolError(2, f"{folder}/SHA256SUMS has no sum for {name}")
		if not path.is_file():
			raise ToolError(2, f"{folder}/{renderer(folder)} wrote no {name}")
		actual = sha256_file(path)
		if actual != recorded[name]:
			raise ToolError(
				2, f"{name} renders as {actual}, Afterglow records {recorded[name]}; the renderer or its libraries differ"
			)
		rendered[name] = path
	return rendered, output


def provenance_text(manifest, sums):
	source = manifest["source"]
	files = []
	for entry in sorted(manifest["files"], key=lambda item: item["to"]):
		record = {"path": entry["to"], "from": entry["from"], "sha256": sums[entry["to"]]}
		if entry.get("new"):
			record["new"] = True
		else:
			record["upstream_sha256"] = entry["upstream_sha256"]
		record["licence"] = entry["licence"]
		record["module_licence"] = entry["module_licence"]
		files.append(record)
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


def recorded_entries(root):
	"""{path: record} from the committed provenance file, empty when it is missing or unreadable."""
	try:
		document = json.loads((root / PROVENANCE).read_text(encoding="utf-8"))
		return {item["path"]: item for item in document.get("files", [])}
	except (OSError, ValueError, KeyError, TypeError, AttributeError):
		return {}


def recorded_hashes(root):
	"""{path: sha256} from the committed provenance file."""
	return {path: item.get("sha256") for path, item in recorded_entries(root).items()}


def run(args):
	root = Path(args.root).resolve()
	if args.pin:
		return print_pin(root, args.pin, args.tarball)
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
			folder, name = split_from(tree, entry["from"])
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
			folder, name = split_from(tree, entry["from"])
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
		elif entry.get("new"):
			# A new file may be absent or be the last render; anything else was put there by hand.
			if force or actual is None or actual == last.get(path):
				write_atomic(target, contents[path])
				print(f"sync-art: written {path} ({sums[path]}), a new file")
			else:
				refused = True
				print(f"sync-art: refused {path} is {actual}, not the last render ({last.get(path, 'none')}); it was edited by hand. Pass --force")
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
	parser.add_argument("--pin", metavar="COMMIT", help="print the tar SHA-256 for COMMIT (for tar_sha256 in the manifest) and exit")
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
