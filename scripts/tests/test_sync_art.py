# Unit tests for scripts/sync-art.py, with a fake Afterglow tarball and no network.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Run: python3 -m unittest discover -s scripts/tests -v

import gzip
import importlib.util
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

	def write_new_manifest(self, to="media/new/x.bmp", extra=""):
		"""The usual row plus a `new = true` row that creates `to`."""
		self.write_manifest()
		manifest = self.repo / "assets" / "afterglow" / "art.toml"
		manifest.write_text(
			manifest.read_text()
			+ f'\n[[file]]\nfrom = "desktop/boot/x.bmp"\nto = "{to}"\nnew = true\n{extra}'
			'licence = "Apache-2.0 OR MIT"\nmodule_licence = "Apache-2.0 OR MIT"\n'
		)

	@property
	def created(self):
		return self.repo / "media" / "new" / "x.bmp"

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

	def test_a_new_file_is_created_recorded_and_then_left_alone(self):
		self.write_new_manifest()
		first = self.run_tool()
		self.assertEqual(first.returncode, 0, first.stderr)
		self.assertEqual(self.created.read_bytes(), RENDER)
		rows = {row["path"]: row for row in json.loads(self.provenance.read_text())["files"]}
		self.assertTrue(rows["media/new/x.bmp"]["new"])
		self.assertNotIn("upstream_sha256", rows["media/new/x.bmp"])
		self.assertEqual(rows["media/new/x.bmp"]["sha256"], sha(RENDER))
		self.assertNotIn("new", rows["res/x.bmp"])
		before = (self.created.stat().st_mtime_ns, self.provenance.read_bytes())
		second = self.run_tool()
		self.assertEqual(second.returncode, 0, second.stderr)
		self.assertEqual(before, (self.created.stat().st_mtime_ns, self.provenance.read_bytes()))
		self.assertEqual(self.run_tool("--check").returncode, 0)

	def test_a_new_file_replaces_the_last_render_when_the_pin_moves(self):
		self.write_new_manifest()
		self.run_tool()
		newer = b"afterglow bitmap, newer\n"
		self.tar_sha = make_tarball(self.tarball, render=newer)
		self.write_new_manifest()
		manifest = self.repo / "assets" / "afterglow" / "art.toml"
		manifest.write_text(manifest.read_text().replace(COMMIT, "b" * 40).replace(sha(RENDER), self.tar_sha))
		done = self.run_tool()
		self.assertEqual(done.returncode, 0, done.stderr)
		self.assertEqual(self.created.read_bytes(), newer)

	def test_check_fails_while_a_new_file_is_missing(self):
		self.write_new_manifest()
		self.run_tool()
		self.created.unlink()
		done = self.run_tool("--check")
		self.assertEqual(done.returncode, 1)
		self.assertIn("media/new/x.bmp is missing", done.stdout)

	def test_check_fails_on_an_edited_new_file(self):
		self.write_new_manifest()
		self.run_tool()
		self.created.write_bytes(b"edited\n")
		done = self.run_tool("--check")
		self.assertEqual(done.returncode, 1)
		self.assertIn("media/new/x.bmp", done.stdout)

	def test_a_hand_edited_new_file_is_refused_unless_forced(self):
		self.write_new_manifest()
		self.run_tool()
		self.created.write_bytes(b"edited by hand\n")
		refused = self.run_tool()
		self.assertEqual(refused.returncode, 1)
		self.assertIn("refused", refused.stdout)
		self.assertEqual(self.created.read_bytes(), b"edited by hand\n")
		self.assertEqual(self.run_tool("--force").returncode, 0)
		self.assertEqual(self.created.read_bytes(), RENDER)

	def test_a_row_without_new_whose_target_is_missing_is_refused(self):
		self.write_manifest(to="res/z.bmp")
		done = self.run_tool()
		self.assertEqual(done.returncode, 2)
		self.assertIn("new = true", done.stderr)
		self.assertFalse((self.repo / "res" / "z.bmp").exists())

	def test_a_tracked_target_deleted_from_the_tree_is_refused(self):
		self.target.unlink()
		done = self.run_tool()
		self.assertEqual(done.returncode, 2)
		self.assertIn("missing from the working tree", done.stderr)

	def test_a_new_row_whose_target_exists_is_refused(self):
		for name, tracked in (("untracked", False), ("tracked", True)):
			with self.subTest(name):
				self.created.parent.mkdir(parents=True, exist_ok=True)
				self.created.write_bytes(STOCK)
				if tracked:
					self.git("add", "media/new/x.bmp")
				self.write_new_manifest()
				done = self.run_tool()
				self.assertEqual(done.returncode, 2)
				self.assertIn("already exists", done.stderr)
				self.assertEqual(self.created.read_bytes(), STOCK)
				if tracked:
					self.git("rm", "-q", "-f", "media/new/x.bmp")

	def test_a_new_row_cannot_claim_a_file_the_provenance_calls_a_replacement(self):
		self.created.parent.mkdir(parents=True)
		self.created.write_bytes(STOCK)
		self.git("add", "media/new/x.bmp")
		self.write_manifest(to="media/new/x.bmp")
		self.assertEqual(self.run_tool().returncode, 0)
		self.git("rm", "-q", "-f", "--cached", "media/new/x.bmp")
		self.write_new_manifest()
		manifest = self.repo / "assets" / "afterglow" / "art.toml"
		manifest.write_text(manifest.read_text().split("[[file]]")[0] + "[[file]]" + manifest.read_text().split("[[file]]")[2])
		done = self.run_tool()
		self.assertEqual(done.returncode, 2)
		self.assertIn("replaced file", done.stderr)

	def test_a_new_row_with_an_upstream_hash_is_refused(self):
		self.write_new_manifest(extra=f'upstream_sha256 = "{sha(STOCK)}"\n')
		done = self.run_tool()
		self.assertEqual(done.returncode, 2)
		self.assertIn("no upstream_sha256", done.stderr)

	def test_new_targets_outside_the_allowed_folders_are_refused(self):
		for to in ("assets/afterglow/x.bmp", "scripts/x.bmp", "docs/x.bmp", ".github/x.bmp", "misc/x.bmp", "media/../x.bmp", "/media/x.bmp"):
			with self.subTest(to):
				self.write_new_manifest(to=to)
				done = self.run_tool()
				self.assertEqual(done.returncode, 2)
				self.assertFalse((self.repo / "misc").exists())

	def test_a_new_target_git_ignores_is_refused(self):
		(self.repo / ".gitignore").write_text("media/new/\n")
		self.write_new_manifest()
		done = self.run_tool()
		self.assertEqual(done.returncode, 2)
		self.assertIn("ignores", done.stderr)
		self.assertFalse(self.created.exists())

	def subfolder_tree(self, source, top_level=False, folder="desktop/art", tool="render.py"):
		"""A pinned tree whose only renderer is `tool` in `folder` and writes sub/x.bin; the manifest row names `source`."""
		payload = b"subfolder output\n"
		script = (
			"import os, sys\nos.makedirs(sys.argv[1] + '/sub')\n"
			f"open(sys.argv[1] + '/sub/x.bin', 'wb').write({payload!r})\n"
		).encode()

		def add(archive):
			files = [
				(f"fake-abc/{folder}/{tool}", script),
				(f"fake-abc/{folder}/SHA256SUMS", f"{sha(payload)}  sub/x.bin\n".encode()),
			]
			if top_level:
				files.append(("fake-abc/render.py", script))
				files.append(("fake-abc/SHA256SUMS", f"{sha(payload)}  sub/x.bin\n".encode()))
			for name, data in files:
				info = tarfile.TarInfo(name)
				info.size = len(data)
				archive.addfile(info, io.BytesIO(data))

		self.tar_sha = make_tarball(self.tarball, extra=add)
		self.write_manifest()
		manifest = self.repo / "assets" / "afterglow" / "art.toml"
		manifest.write_text(manifest.read_text().replace('from = "desktop/boot/x.bmp"', f'from = "{source}"'))
		return payload

	def test_the_avi_folder_is_rendered_by_gen_avi(self):
		payload = self.subfolder_tree("desktop/avi/sub/x.bin", folder="desktop/avi", tool="gen_avi.py")
		done = self.run_tool()
		self.assertEqual(done.returncode, 0, done.stderr)
		self.assertEqual(self.target.read_bytes(), payload)

	def test_a_row_may_name_a_file_in_a_subfolder_of_the_art_folder(self):
		payload = self.subfolder_tree("desktop/art/sub/x.bin")
		first = self.run_tool()
		self.assertEqual(first.returncode, 0, first.stderr)
		self.assertEqual(self.target.read_bytes(), payload)
		self.assertEqual(json.loads(self.provenance.read_text())["files"][0]["from"], "desktop/art/sub/x.bin")
		before = (self.target.stat().st_mtime_ns, self.provenance.read_bytes())
		second = self.run_tool()
		self.assertEqual(second.returncode, 0, second.stderr)
		self.assertEqual(before, (self.target.stat().st_mtime_ns, self.provenance.read_bytes()))
		self.assertEqual(self.run_tool("--check").returncode, 0)

	def test_a_row_with_no_render_script_in_its_folders_is_refused(self):
		self.subfolder_tree("desktop/none/sub/x.bin")
		done = self.run_tool()
		self.assertEqual(done.returncode, 2)
		self.assertIn("desktop/none/sub/x.bin", done.stderr)
		self.assertEqual(self.target.read_bytes(), STOCK)

	def test_a_render_script_at_the_top_of_the_tree_is_never_used(self):
		self.subfolder_tree("sub/x.bin", top_level=True)
		done = self.run_tool()
		self.assertEqual(done.returncode, 2)
		self.assertIn("sub/x.bin", done.stderr)

	def test_keep_render_keeps_the_subfolder(self):
		payload = self.subfolder_tree("desktop/art/sub/x.bin")
		kept = self.work / "kept"
		done = self.run_tool("--keep-render", str(kept))
		self.assertEqual(done.returncode, 0, done.stderr)
		self.assertEqual((kept / "desktop" / "art" / "sub" / "x.bin").read_bytes(), payload)

	def test_pin_prints_the_tar_hash_without_touching_the_tree(self):
		done = self.run_tool("--pin", COMMIT)
		self.assertEqual(done.returncode, 0, done.stderr)
		self.assertEqual(done.stdout.strip(), self.tar_sha)
		self.assertEqual(self.target.read_bytes(), STOCK)
		self.assertEqual(self.run_tool("--pin", "nope").returncode, 2)


class ReadSums(unittest.TestCase):
	def test_names_with_spaces_are_kept_whole(self):
		spec = importlib.util.spec_from_file_location("sync_art", TOOL)
		module = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(module)
		with tempfile.TemporaryDirectory() as folder:
			path = Path(folder) / "SHA256SUMS"
			path.write_text("a" * 64 + "  Dusk Light Stepped.bmp\n" + "b" * 64 + " *plain.bmp\n", encoding="utf-8")
			self.assertEqual(module.read_sums(path), {"Dusk Light Stepped.bmp": "a" * 64, "plain.bmp": "b" * 64})


if __name__ == "__main__":
	unittest.main()
