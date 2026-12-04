#!/usr/bin/env python3
# Decides the result of the `CI result` job, the one check a ruleset requires, from the `needs` context of every job.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# A job skipped by its own `if:` counts as passing to GitHub, so a failed `changes` job would make everything after it
# look green. This gate therefore fails on any job that is not `success`, with one exception: a job in SKIPPABLE may be
# `skipped` when `changes` succeeded and said there is nothing to build. Standard library only.
#
#   NEEDS_JSON='${{ toJSON(needs) }}' python3 scripts/ci-gate.py

import json
import os
import sys

# Jobs that `changes` can legitimately skip: they only run when the change touches the build.
SKIPPABLE = ("build-i386", "boot-frames")


def evaluate(needs):
	"""The problems found in a `needs` context ({job: {"result": ..., "outputs": {...}}}); an empty list means pass."""
	problems = []
	changes = needs.get("changes", {})
	nothing_to_build = changes.get("result") == "success" and changes.get("outputs", {}).get("build") == "none"
	if "changes" not in needs:
		problems.append("the `changes` job is not among the needed jobs")
	for name, job in sorted(needs.items()):
		result = job.get("result")
		if result == "success":
			continue
		if result == "skipped" and name in SKIPPABLE and nothing_to_build:
			continue
		if result == "skipped" and name in SKIPPABLE:
			problems.append(f"{name} was skipped but `changes` did not say there is nothing to build")
		else:
			problems.append(f"{name} is {result}")
	return problems


def main():
	needs = json.loads(os.environ.get("NEEDS_JSON", "{}"))
	problems = evaluate(needs)
	for name, job in sorted(needs.items()):
		print(f"{name}: {job.get('result')}")
	if problems:
		print("CI result: failed", file=sys.stderr)
		for problem in problems:
			print(f"  {problem}", file=sys.stderr)
		return 1
	print("CI result: every needed job passed or was rightly skipped")
	return 0


if __name__ == "__main__":
	sys.exit(main())
