#!/usr/bin/env python3
# Download the optional files the disc takes from outside the tree, and check them against assets/afterglow/optional.toml.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Usage: fetch-optional.py [--manifest FILE] [--dest DIR] [--check]
#
# Without --check, each listed file that is missing or wrong in DIR (default modules/optional) is downloaded from the first URL that
# gives the listed size and SHA-256, and written whole or not at all. Nothing that is not listed is downloaded. With --check
# nothing is downloaded: the folder must hold every listed file, exact. Files in DIR that the manifest does not list are left
# alone and named, because the same folder may hold other optional files.
#
# Exit codes: 0 every file is right, 1 a file is missing, wrong or could not be fetched, 2 a bad manifest or arguments.
# Standard library only (Python 3.11 or newer, for tomllib).

import argparse
import hashlib
import os
import sys
import time
import tomllib
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_MANIFEST = os.path.join(ROOT, "assets", "afterglow", "optional.toml")
DEFAULT_DEST = os.path.join(ROOT, "modules", "optional")
ATTEMPTS = 3
CHUNK = 1 << 20


class ManifestError(Exception):
	pass


def load_manifest(path):
	try:
		with open(path, "rb") as f:
			data = tomllib.load(f)
	except (OSError, tomllib.TOMLDecodeError) as e:
		raise ManifestError(f"{path}: cannot read: {e}")
	files = data.get("file")
	if not isinstance(files, list) or not files:
		raise ManifestError(f"{path}: no [[file]] rows")
	seen = set()
	for row in files:
		name = row.get("name", "")
		if not name or "/" in name or "\\" in name or name.startswith("."):
			raise ManifestError(f"{path}: bad name {name!r}")
		if name in seen:
			raise ManifestError(f"{path}: {name} is listed twice")
		seen.add(name)
		digest = row.get("sha256", "")
		if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
			raise ManifestError(f"{path}: {name}: sha256 must be 64 lower-case hex characters")
		if not isinstance(row.get("bytes"), int) or row["bytes"] <= 0:
			raise ManifestError(f"{path}: {name}: bytes must be a positive number")
		urls = row.get("urls")
		if not isinstance(urls, list) or not urls or not all(u.startswith("https://") for u in urls):
			raise ManifestError(f"{path}: {name}: urls must be a list of https addresses")
		for key in ("licence", "source"):
			if not str(row.get(key, "")).strip():
				raise ManifestError(f"{path}: {name}: {key} is required")
	return files


def digest_of(path):
	h = hashlib.sha256()
	size = 0
	with open(path, "rb") as f:
		while chunk := f.read(CHUNK):
			h.update(chunk)
			size += len(chunk)
	return size, h.hexdigest()


def problem(row, dest):
	"""None when the file in dest is exactly the listed one, otherwise why not."""
	path = os.path.join(dest, row["name"])
	if not os.path.isfile(path):
		return "missing"
	size, digest = digest_of(path)
	if size != row["bytes"]:
		return f"{size} bytes, listed {row['bytes']}"
	if digest != row["sha256"]:
		return f"SHA-256 {digest}, listed {row['sha256']}"
	return None


def download(url, target, row):
	"""Fetch url to target, only if it has the listed size and hash; returns a reason on failure."""
	tmp = target + ".part"
	h = hashlib.sha256()
	size = 0
	try:
		with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "afterglow-fetch-optional"}), timeout=60) as r, open(tmp, "wb") as f:
			while chunk := r.read(CHUNK):
				size += len(chunk)
				if size > row["bytes"]:
					return f"more than the listed {row['bytes']} bytes"
				h.update(chunk)
				f.write(chunk)
		if size != row["bytes"]:
			return f"{size} bytes, listed {row['bytes']}"
		if h.hexdigest() != row["sha256"]:
			return f"SHA-256 {h.hexdigest()}, listed {row['sha256']}"
		os.replace(tmp, target)
		return None
	except OSError as e:
		return str(e)
	finally:
		if os.path.exists(tmp):
			os.remove(tmp)


def fetch_row(row, dest, sleep=time.sleep):
	target = os.path.join(dest, row["name"])
	reasons = []
	for url in row["urls"]:
		for attempt in range(ATTEMPTS):
			reason = download(url, target, row)
			if reason is None:
				return None
			reasons.append(f"{url}: {reason}")
			if reason.startswith(("SHA-256", "more than")) or "bytes, listed" in reason:
				break  # the server gave a different file: another try gives the same
			if attempt + 1 < ATTEMPTS:
				sleep(2 ** attempt)
	return "; ".join(reasons)


def main(argv=None, sleep=time.sleep):
	parser = argparse.ArgumentParser(description="Download the optional files the disc takes from outside the tree and check them against optional.toml.")
	parser.add_argument("--manifest", default=DEFAULT_MANIFEST)
	parser.add_argument("--dest", default=DEFAULT_DEST)
	parser.add_argument("--check", action="store_true", help="download nothing; every listed file must be in the folder, exact")
	args = parser.parse_args(argv)
	try:
		rows = load_manifest(args.manifest)
	except ManifestError as e:
		print(f"fetch-optional: {e}", file=sys.stderr)
		return 2
	os.makedirs(args.dest, exist_ok=True)
	failed = 0
	for row in rows:
		why = problem(row, args.dest)
		if why is None:
			print(f"fetch-optional: ok {row['name']}")
			continue
		if args.check:
			print(f"fetch-optional: {row['name']}: {why}", file=sys.stderr)
			failed += 1
			continue
		why = fetch_row(row, args.dest, sleep)
		if why is None:
			print(f"fetch-optional: fetched {row['name']} ({row['bytes']} bytes)")
		else:
			print(f"fetch-optional: {row['name']}: {why}", file=sys.stderr)
			failed += 1
	listed = {row["name"] for row in rows}
	for name in sorted(os.listdir(args.dest)):
		if name not in listed and not name.endswith(".part"):
			print(f"fetch-optional: note: {name} is in the folder and not listed (left alone)")
	return 1 if failed else 0


if __name__ == "__main__":
	sys.exit(main())
