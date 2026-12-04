# Unit tests for scripts/sync-art.py, with a fake Afterglow tarball and no network.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Run: python3 -m unittest discover -s scripts/tests -v

import gzip
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "sync-art.py"
STOCK = b"stock bitmap\n"
RENDER = b"afterglow bitmap\n"
COMMIT = "a" * 40


def sha(data):
	return hashlib.sha256(data).hexdigest()


def make_tarball(path, render=RENDER, sums=None, extra=None):
	"""A fake Afterglow tree: fake-abc/desktop/boot with a render.py that writes `render` to x.bmp. Returns the tar hash."""
	script = f"import sys\nopen(sys.argv[1] + '/x.bmp', 'wb').write({render!r})\n".encode()
	listing = f"{sha(render) if sums is None else sums}  x.bmp\n".encode()
	raw = io.BytesIO()
	with tarfile.open(fileobj=raw, mode="w") as archive:
		for name, data in (
			("fake-abc/desktop/boot/render.py", script),
			("fake-abc/desktop/boot/SHA256SUMS", listing),
		):
			info = tarfile.TarInfo(name)
			info.size = len(data)
			archive.addfile(info, io.BytesIO(data))
		if extra:
			extra(archive)
	data = raw.getvalue()
	path.write_bytes(gzip.compress(data))
	return sha(data)


class SyncArt(unittest.TestCase):
	def setUp(self):
		self.work = Path(tempfile.mkdtemp(prefix="sync-art-test-"))
		self.addCleanup(shutil.rmtree, self.work, ignore_errors=True)
		self.repo = self.work / "repo"
		(self.repo / "res").mkdir(parents=True)
		(self.repo / "res" / "x.bmp").write_bytes(STOCK)
		(self.repo / "res" / "y.bmp").write_bytes(STOCK)
		(self.repo / "assets" / "afterglow").mkdir(parents=True)
		self.git("init", "-q")
		self.git("add", "res/x.bmp")
		self.cache = self.work / "cache"
		self.tarball = self.work / "fake.tar.gz"
		self.tar_sha = make_tarball(self.tarball)
		self.write_manifest()

	def git(self, *args):
		subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True)

	def write_manifest(self, to="res/x.bmp", commit=COMMIT, tar_sha=None):
		text = (
			f'[source]\nrepo = "owner/fake"\ncommit = "{commit}"\ntar_sha256 = "{tar_sha or self.tar_sha}"\n\n'
			f'[[file]]\nfrom = "desktop/boot/x.bmp"\nto = "{to}"\nupstream_sha256 = "{sha(STOCK)}"\n'
			'licence = "Apache-2.0 OR MIT"\nmodule_licence = "GPL-2.0-or-later"\n'
		)
		(self.repo / "assets" / "afterglow" / "art.toml").write_text(text)

	def run_tool(self, *args, tarball=True, env=None):
		command = [sys.executable, str(TOOL), "--root", str(self.repo), "--cache", str(self.cache)]
		if tarball:
			command += ["--tarball", str(self.tarball)]
		environment = {key: value for key, value in os.environ.items() if key != "CI"}
		environment.update(env or {})
		return subprocess.run(command + list(args), capture_output=True, text=True, env=environment, check=False)

	@property
	def target(self):
		return self.repo / "res" / "x.bmp"

	@property
	def provenance(self):
		return self.repo / "assets" / "afterglow" / "art-provenance.json"

	def test_sync_writes_then_is_idempotent(self):
		first = self.run_tool()
		self.assertEqual(first.returncode, 0, first.stderr)
		self.assertEqual(self.target.read_bytes(), RENDER)
		document = json.loads(self.provenance.read_text())
		self.assertEqual(document["files"][0]["sha256"], sha(RENDER))
		self.assertEqual(document["files"][0]["upstream_sha256"], sha(STOCK))
		before = (self.target.stat().st_mtime_ns, self.provenance.stat().st_mtime_ns, self.provenance.read_bytes())
		second = self.run_tool()
		self.assertEqual(second.returncode, 0, second.stderr)
		after = (self.target.stat().st_mtime_ns, self.provenance.stat().st_mtime_ns, self.provenance.read_bytes())
		self.assertEqual(before, after)

	def test_check_passes_after_sync(self):
		self.run_tool()
		done = self.run_tool("--check")
		self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

	def test_check_names_a_flipped_target(self):
		self.run_tool()
		self.target.write_bytes(RENDER[:-2] + b"X\n")
		done = self.run_tool("--check")
		self.assertEqual(done.returncode, 1)
		self.assertIn("res/x.bmp", done.stdout)

	def test_check_fails_on_hand_edited_provenance(self):
		self.run_tool()
		self.provenance.write_text(self.provenance.read_text().replace("fake", "faux"))
		done = self.run_tool("--check")
		self.assertEqual(done.returncode, 1)
		self.assertIn("art-provenance.json", done.stdout)

	def test_wrong_tar_hash_exits_2_and_leaves_the_cache_empty(self):
		self.write_manifest(tar_sha="0" * 64)
		done = self.run_tool()
		self.assertEqual(done.returncode, 2)
		self.assertIn("tar SHA-256", done.stderr)
		self.assertEqual(list(self.cache.iterdir()) if self.cache.exists() else [], [])
		self.assertEqual(self.target.read_bytes(), STOCK)

	def test_unsafe_members_are_refused(self):
		def parent_path(archive):
			info = tarfile.TarInfo("../evil")
			info.size = 1
			archive.addfile(info, io.BytesIO(b"x"))

		def symlink(archive):
			info = tarfile.TarInfo("fake-abc/link")
			info.type = tarfile.SYMTYPE
			info.linkname = "/etc/passwd"
			archive.addfile(info)

		for name, extra in (("parent path", parent_path), ("symlink", symlink)):
			with self.subTest(name):
				self.tar_sha = make_tarball(self.tarball, extra=extra)
				self.write_manifest()
				done = self.run_tool()
				self.assertEqual(done.returncode, 2)
				self.assertIn("archive", done.stderr)
				self.assertEqual(list(self.cache.iterdir()), [])

	def test_render_must_match_the_sums_afterglow_records(self):
		self.tar_sha = make_tarball(self.tarball, sums="1" * 64)
		self.write_manifest()
		done = self.run_tool()
		self.assertEqual(done.returncode, 2)
		self.assertIn("Afterglow records", done.stderr)
		self.assertEqual(self.target.read_bytes(), STOCK)

	def test_unexpected_target_is_refused_unless_forced(self):
		self.target.write_bytes(b"edited by hand\n")
		refused = self.run_tool()
		self.assertEqual(refused.returncode, 1)
		self.assertIn("refused", refused.stdout)
		self.assertEqual(self.target.read_bytes(), b"edited by hand\n")
		self.assertFalse(self.provenance.exists())
		forced = self.run_tool("--force")
		self.assertEqual(forced.returncode, 0, forced.stderr)
		self.assertEqual(self.target.read_bytes(), RENDER)

	def test_a_new_render_replaces_the_last_one(self):
		self.run_tool()
		newer = b"afterglow bitmap, newer\n"
		self.tar_sha = make_tarball(self.tarball, render=newer)
		self.write_manifest(commit="b" * 40)
		done = self.run_tool()
		self.assertEqual(done.returncode, 0, done.stderr)
		self.assertEqual(self.target.read_bytes(), newer)
		self.assertEqual(self.run_tool("--check").returncode, 0)

	def test_bad_targets_are_refused(self):
		for name, to in (("untracked", "res/y.bmp"), ("under scripts", "scripts/x.bmp"), ("parent path", "res/../res/x.bmp")):
			with self.subTest(name):
				self.write_manifest(to=to)
				done = self.run_tool()
				self.assertEqual(done.returncode, 2)
				self.assertIn(to, done.stderr)

	def test_source_needs_a_matching_verified_marker(self):
		tree = self.work / "tree"
		(tree / "desktop" / "boot").mkdir(parents=True)
		(tree / ".verified").write_text("0" * 64 + "\n")
		done = self.run_tool("--source", str(tree), tarball=False)
		self.assertEqual(done.returncode, 1)
		self.assertIn(".verified", done.stderr)

	def test_source_is_refused_for_check_in_ci(self):
		tree = self.work / "tree"
		tree.mkdir()
		(tree / ".verified").write_text(self.tar_sha + "\n")
		done = self.run_tool("--check", "--source", str(tree), tarball=False, env={"CI": "true"})
		self.assertEqual(done.returncode, 1)
		self.assertIn("CI", done.stderr)


if __name__ == "__main__":
	unittest.main()
