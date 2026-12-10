#!/usr/bin/env python3
# Finds branches that GCC's control-dependent dead code elimination deleted although live calls depend on them
# (SHELL-155). Reads the GIMPLE dumps of one source file; see docs/evidence.md.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Usage: check-dce.py BEFORE_DUMP AFTER_DUMP [LABEL]

BEFORE_DUMP is the dump of the pass that runs before a cddce pass (dse1, sccp, dse3) and AFTER_DUMP the
dump of that pass (cddce1, cddce2, cddce3). Prints one line per suspect branch and exits 1 if there is one.
A line is a suspect to read in the dumps, not proof: block numbers can move between passes."""

import re
import sys

CALL = re.compile(r"(?:^|= )([A-Za-z_][\w$.]*) \(.*\);")
SSA = re.compile(r"^([\w$.]*_\d+(?:\(ab\))?)(?: = |$)")


def functions(path):
	out, name, lines = {}, None, []
	with open(path, errors="replace") as dump:
		for line in dump:
			match = re.match(r";; Function (\S+)", line)
			if match:
				if name:
					out[name] = lines
				name, lines = match.group(1), []
			elif name:
				lines.append(line.rstrip("\n"))
	if name:
		out[name] = lines
	return out


def blocks(lines):
	"""The statements of each basic block and the blocks each one jumps or falls through to."""
	statements, order, labels, current = {}, [], {}, None
	for line in lines:
		match = re.match(r"\s+<bb (\d+)>.*:$", line)
		if match:
			current = int(match.group(1))
			statements[current] = []
			order.append(current)
			continue
		if current is None:
			continue
		text = line.strip()
		if text.startswith("# ") and " = PHI <" in text:
			statements[current].append(text[2:].split(" <")[0])
			continue
		if not text or text.startswith("#") or text == "}":
			continue
		match = re.match(r"^(<\w+>|[A-Za-z_$][\w$]*):(\s+\[.*)?$", text)
		if match:
			labels[match.group(1).strip("<>")] = current
			continue
		statements[current].append(text)
	successors = {}
	for index, number in enumerate(order):
		found = set()
		for text in statements[number]:
			if text.startswith("__asm__"):
				continue
			found.update(int(value) for value in re.findall(r"goto <bb (\d+)>", text))
			if text.startswith("switch"):
				found.update(labels[value] for value in re.findall(r": <(\w+)>", text) if value in labels)
		last = statements[number][-1] if statements[number] else ""
		falls = not found and not last.startswith(("goto", "return", "switch"))
		if (falls or last.startswith("__asm__")) and index + 1 < len(order):
			found.add(order[index + 1])
		successors[number] = found
	return statements, successors


def calls(statements):
	return [match.group(1) for text in statements for match in [CALL.search(text)] if match and match.group(1) not in ("if", "switch")]


def defines(statements):
	return {match.group(1) for text in statements for match in [SSA.match(text)] if match}


def branch(statements):
	return next((text for text in statements if text.startswith(("if (", "switch ("))), None)


def suspects(before, after):
	"""(function, block, condition, target, calls that the branch no longer reaches) per suspect."""
	new = functions(after)
	for name, lines in functions(before).items():
		if name not in new:
			continue
		old_blocks, old_successors = blocks(lines)
		new_blocks, new_successors = blocks(new[name])
		live = {call for statements in new_blocks.values() for call in calls(statements)}
		for number, statements in old_blocks.items():
			condition = branch(statements)
			if not condition or number not in new_blocks or branch(new_blocks[number]) or len(new_successors[number]) != 1:
				continue
			# the same block in both dumps defines a value in both
			if not defines(statements) & defines(new_blocks[number]):
				continue
			target = next(iter(new_successors[number]))
			wanted = defines(new_blocks.get(target, []))
			targets = {block for block, texts in old_blocks.items() if defines(texts) & wanted} or {target}
			seen, todo, lost = set(), [block for block in old_successors[number] if block not in targets], set()
			while todo:
				block = todo.pop()
				if block in seen or block in targets or block == number:
					continue
				seen.add(block)
				lost.update(call for call in calls(old_blocks.get(block, [])) if call in live and call in calls(new_blocks.get(block, [])))
				todo.extend(old_successors.get(block, ()))
			if lost:
				yield name, number, condition, target, sorted(lost)


def main(argv):
	if len(argv) < 3:
		sys.exit(__doc__)
	label = argv[3] + " " if len(argv) > 3 else ""
	found = list(suspects(argv[1], argv[2]))
	for name, number, condition, target, lost in found:
		print(f"{label}{name}: bb {number} '{condition}' now goes to bb {target} and no longer reaches {', '.join(lost[:8])}")
	return 1 if found else 0


if __name__ == "__main__":
	sys.exit(main(sys.argv))
