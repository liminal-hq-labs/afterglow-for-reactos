# Tests for scripts/ci-gate.py, and guards that `CI result` needs every job in ci.yml and that no job is an empty shell.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# AFTERGLOW_CI_WORKFLOW names another workflow file to check, to prove the guards against a given revision of ci.yml.
#
# Run: python3 -m unittest discover -s scripts/tests -p 'test_ci_*.py' -v

import importlib.util
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
spec = importlib.util.spec_from_file_location("ci_gate", ROOT / "scripts" / "ci-gate.py")
ci_gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci_gate)

WORKFLOW = Path(os.environ.get("AFTERGLOW_CI_WORKFLOW") or ROOT / ".github" / "workflows" / "ci.yml")


def needs(build, **results):
	"""A `needs` context: `changes` succeeded with output `build`, and the other jobs have the given results."""
	context = {"changes": {"result": "success", "outputs": {"build": build}}}
	for name, result in results.items():
		context[name.replace("_", "-")] = {"result": result, "outputs": {}}
	return context


class Gate(unittest.TestCase):
	def test_all_success_passes(self):
		self.assertEqual(ci_gate.evaluate(needs("full", markdown="success", build_i386="success")), [])

	def test_a_skipped_build_passes_when_nothing_needs_building(self):
		self.assertEqual(ci_gate.evaluate(needs("none", markdown="success", build_i386="skipped")), [])

	def test_a_skipped_build_fails_when_it_should_have_run(self):
		problems = ci_gate.evaluate(needs("full", markdown="success", build_i386="skipped"))
		self.assertEqual(len(problems), 1)
		self.assertIn("build-i386", problems[0])

	def test_a_skipped_boot_frames_job_passes_only_with_the_build(self):
		self.assertEqual(ci_gate.evaluate(needs("none", build_i386="skipped", boot_frames="skipped")), [])
		problems = ci_gate.evaluate(needs("full", build_i386="success", boot_frames="skipped"))
		self.assertEqual(len(problems), 1)
		self.assertIn("boot-frames", problems[0])

	def test_a_failed_boot_frames_job_fails(self):
		self.assertEqual(ci_gate.evaluate(needs("full", build_i386="success", boot_frames="failure")), ["boot-frames is failure"])

	def test_a_failed_or_cancelled_job_fails(self):
		for result in ("failure", "cancelled"):
			with self.subTest(result):
				self.assertTrue(ci_gate.evaluate(needs("none", markdown=result, build_i386="skipped")))

	def test_a_failed_changes_job_fails_even_though_the_build_is_skipped(self):
		context = {"changes": {"result": "failure", "outputs": {}}, "build-i386": {"result": "skipped", "outputs": {}}}
		problems = ci_gate.evaluate(context)
		self.assertTrue(any("changes is failure" in problem for problem in problems))
		self.assertTrue(any("build-i386" in problem for problem in problems))

	def test_another_skipped_job_fails(self):
		self.assertTrue(ci_gate.evaluate(needs("none", markdown="skipped", build_i386="skipped")))

	def test_the_context_must_include_changes(self):
		self.assertTrue(ci_gate.evaluate({"markdown": {"result": "success", "outputs": {}}}))


def job_blocks(text):
	"""{job id: its lines} for the top-level jobs of the workflow, read by indentation (no YAML library)."""
	inside = False
	current = None
	blocks = {}
	for line in text.splitlines():
		if re.match(r"^jobs:\s*$", line):
			inside = True
			continue
		if inside and re.match(r"^\S", line):
			break
		match = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
		if inside and match:
			current = match.group(1)
			blocks[current] = []
		elif inside and current:
			blocks[current].append(line)
	return blocks


def needed_by(lines):
	"""The names in a job's `needs:`, as a flow list, a single name or a block list."""
	names = []
	for index, line in enumerate(lines):
		match = re.match(r"^    needs:\s*(.*)$", line)
		if not match:
			continue
		rest = match.group(1).split("#")[0].strip()
		if rest.startswith("["):
			names += [name.strip() for name in rest.strip("[]").split(",") if name.strip()]
		elif rest:
			names.append(rest)
		else:
			for follower in lines[index + 1:]:
				item = re.match(r"^      - ([A-Za-z0-9_-]+)\s*(#.*)?$", follower)
				if not item:
					break
				names.append(item.group(1))
	return names


def steps_of(lines):
	"""The steps of a job, each as its lines, read from the `steps:` list (items start with `      - `)."""
	steps = []
	inside = False
	for line in lines:
		if re.match(r"^    steps:\s*$", line):
			inside = True
		elif inside and re.match(r"^    \S", line):
			break
		elif inside and re.match(r"^      - ", line):
			steps.append([line])
		elif inside and steps:
			steps[-1].append(line)
	return steps


def is_checkout(step):
	"""True when the step only checks the code out (a step that runs a command or another action is not)."""
	text = "\n".join(step)
	return bool(re.search(r"uses:\s*actions/checkout@", text)) and not re.search(r"^\s+(- )?run:", text, re.M)


class WorkflowGuard(unittest.TestCase):
	def setUp(self):
		self.text = WORKFLOW.read_text(encoding="utf-8")
		self.jobs = job_blocks(self.text)

	def test_ci_result_needs_every_other_job(self):
		self.assertIn("ci-result", self.jobs)
		missing = sorted(set(self.jobs) - {"ci-result"} - set(needed_by(self.jobs["ci-result"])))
		self.assertEqual(missing, [], "add these jobs to ci-result.needs")

	def test_ci_result_runs_after_failures_but_not_on_a_cancelled_run(self):
		# always() would run the gate on a run a newer event cancelled; it fails there, and a failed check on a commit
		# blocks the merge even when a later run passes (CI-13). !cancelled() still runs after a failed job.
		job = self.jobs["ci-result"]
		self.assertIn("    if: ${{ !cancelled() }}", job)
		self.assertNotIn("    if: always()", job)

	def test_every_job_does_something_beyond_checkout(self):
		empty = []
		for name, lines in self.jobs.items():
			steps = steps_of(lines)
			reusable = any(re.match(r"^    uses:", line) for line in lines)
			if not reusable and all(is_checkout(step) for step in steps):
				empty.append(name)
		self.assertEqual(empty, [], "these jobs have no step beyond checkout, so they pass while checking nothing")

	def test_ci_result_is_named_for_the_ruleset(self):
		self.assertIn("    name: CI result", self.jobs["ci-result"])

	def test_the_build_waits_for_changes(self):
		self.assertIn("changes", needed_by(self.jobs["build-i386"]))
		self.assertTrue(any(line.startswith("    if: needs.changes.outputs.build != 'none'") for line in self.jobs["build-i386"]))

	def test_boot_frames_runs_after_the_build_and_exactly_when_it_runs(self):
		job = self.jobs["boot-frames"]
		self.assertEqual(sorted(needed_by(job)), ["build-i386", "changes"])
		self.assertTrue(any(line.startswith("    if: needs.changes.outputs.build != 'none'") for line in job))
		text = "\n".join(job)
		self.assertIn("/dev/kvm", text)
		self.assertIn("check-boot-frames.py run", text)
		self.assertRegex(text, r"(?m)^        if: \$\{\{ !cancelled\(\) \}\}\n        uses: actions/upload-artifact@")

	def test_no_workflow_level_paths_filter(self):
		header = self.text.split("\njobs:")[0]
		self.assertNotRegex(header, r"(?m)^\s+paths(-ignore)?:")


if __name__ == "__main__":
	unittest.main()
