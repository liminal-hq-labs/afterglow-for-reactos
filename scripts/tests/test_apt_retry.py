# Unit tests for scripts/apt-retry.sh, with a fake apt-get on the path and no network.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Run: python3 -m unittest discover -s scripts/tests -v

import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "apt-retry.sh"

# FAKE_FAILURES install tries fail before one succeeds ("always" never does); FAKE_MESSAGE is what a failing install prints.
FAKE = """#!/usr/bin/env bash
echo "$1 $*" >> "$FAKE_LOG"
if [ "$1" = update ]; then
	[ "$(grep -c '^update' "$FAKE_LOG")" -le "${FAKE_UPDATE_FAILS:-0}" ] && exit 100
	exit 0
fi
count=$(grep -c '^install' "$FAKE_LOG")
if [ "$FAKE_FAILURES" = always ] || [ "$count" -le "$FAKE_FAILURES" ]; then
	echo "${FAKE_MESSAGE:-E: Unable to locate package ${@: -1}}"
	exit 100
fi
echo "installed $*"
"""


class AptRetry(unittest.TestCase):
	def setUp(self):
		self.work = Path(tempfile.mkdtemp(prefix="apt-retry-test-"))
		self.addCleanup(shutil.rmtree, self.work, ignore_errors=True)
		self.fake = self.work / "apt-get"
		self.fake.write_text(FAKE)
		self.fake.chmod(self.fake.stat().st_mode | stat.S_IXUSR)
		self.log = self.work / "calls.log"
		self.log.write_text("")

	def run_script(self, *packages, failures="0", update_fails="0", message=None):
		env = dict(os.environ, APT_GET=str(self.fake), APT_RETRY_SLEEP="0", FAKE_LOG=str(self.log), FAKE_FAILURES=failures, FAKE_UPDATE_FAILS=update_fails)
		if message:
			env["FAKE_MESSAGE"] = message
		return subprocess.run(["bash", str(SCRIPT), *packages], capture_output=True, text=True, env=env, check=False)

	def calls(self):
		return [line.split()[0] for line in self.log.read_text().splitlines()]

	def test_installs_once_when_apt_works(self):
		done = self.run_script("librsvg2-bin", "fonts-dejavu-core")
		self.assertEqual(done.returncode, 0, done.stderr)
		self.assertEqual(self.calls(), ["update", "install"])
		self.assertIn("install -y --no-install-recommends librsvg2-bin fonts-dejavu-core", self.log.read_text())

	def test_updates_again_when_the_package_cannot_be_located(self):
		done = self.run_script("librsvg2-bin", failures="2")
		self.assertEqual(done.returncode, 0, done.stderr)
		self.assertEqual(self.calls(), ["update", "install", "update", "install", "update", "install"])
		self.assertIn("update again", done.stderr)

	def test_retries_a_failed_update(self):
		done = self.run_script("librsvg2-bin", update_fails="2")
		self.assertEqual(done.returncode, 0, done.stderr)
		self.assertEqual(self.calls().count("update"), 3)
		self.assertEqual(self.calls().count("install"), 1)

	def test_fails_loudly_after_the_last_try(self):
		done = self.run_script("librsvg2-bin", failures="always")
		self.assertEqual(done.returncode, 1)
		self.assertEqual(self.calls(), ["update", "install"] * 3)
		self.assertIn("giving up after 3 tries", done.stderr)
		self.assertIn("Unable to locate package librsvg2-bin", done.stderr)

	def test_a_different_failure_is_retried_too(self):
		done = self.run_script("librsvg2-bin", failures="1", message="E: Failed to fetch http://example.invalid")
		self.assertEqual(done.returncode, 0, done.stderr)
		self.assertEqual(self.calls().count("install"), 2)
		self.assertNotIn("update again", done.stderr)

	def test_needs_a_package(self):
		done = self.run_script()
		self.assertEqual(done.returncode, 2)
		self.assertEqual(self.calls(), [])


if __name__ == "__main__":
	unittest.main()
