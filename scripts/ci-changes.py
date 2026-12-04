#!/usr/bin/env python3
# Decides from a pull request's changed files whether CI builds ReactOS, and which module directories the change touches.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Each changed path is classified by the first matching rule of RULES (a table, one commented row each), and the pull
# request takes the highest class: none < targets < full. `none` skips the build job, `targets` and `full` run it.
# The build is a full build for now; the module directories in `targets` are what a later partial build will use.
# When unsure it builds everything: more than MAX_TARGETS directories, no CMakeLists.txt found for a module file, an
# unreadable CMake file list, a changed-file list that might be truncated, or a directory name it does not trust.
# Python 3.10 or later, standard library only.
#
#   python3 scripts/ci-changes.py --files LIST|- --cmake-list LIST [--parent-cmake-list LIST] [--force-full REASON]
#                                 [--top] [--label NAME]... [--explain] [--github-output]
#
# A LIST is a text file with one repository-relative path per line (`-` is standard input). The CMake lists name the
# `CMakeLists.txt` files in the tree, and those that call `add_subdirectory`. With --github-output it writes `build`,
# `targets` and `reason` to $GITHUB_OUTPUT and a table to $GITHUB_STEP_SUMMARY.

import argparse
import os
import re
import sys
from dataclasses import dataclass, field

# More module directories than this and the build is a full one.
MAX_TARGETS = 8

NONE, TARGETS, FULL = "none", "targets", "full"
ORDER = {NONE: 0, TARGETS: 1, FULL: 2}

HEADER_SUFFIXES = (".h", ".hpp", ".inc", ".idl", ".mc", ".rh")
SAFE_DIRECTORY = re.compile(r"^[A-Za-z0-9_.+/-]+$")


def _root_file(path):
	return "/" not in path


def _build_system(path, parents):
	if path in ("CMakeLists.txt", "configure.sh", "configure.cmd", "modules/CMakeLists.txt"):
		return True
	if _root_file(path) and path.endswith(".cmake"):
		return True
	return path.startswith(("sdk/", "boot/bootdata/", "media/", "dll/win32/dbghelp/")) or path in (
		"scripts/ci-build.sh",
		"scripts/fetch-optional.py",
		"assets/afterglow/optional.toml",
		"assets/afterglow/boot-frames.toml",
		"scripts/check-boot-frames.py",
		"docker/rosbe/IMAGE",
	)


def _exports(path, parents):
	return path.endswith((".spec", ".def"))


def _shared_header(path, parents):
	if not path.endswith(HEADER_SUFFIXES):
		return False
	if "include" in path.split("/")[:-1]:
		return True
	return nearest_cmake_dir(path, parents[0]) in parents[1]


def _not_built(path, parents):
	return path.startswith(("modules/rostests/", "modules/wallpapers/"))


def _house(path, parents):
	if path.startswith(("docs/", "assets/", "docker/", ".github/", "scripts/")):
		return True
	if _root_file(path) and path.endswith(".md"):
		return True
	return _root_file(path) and (
		path in ("INSTALL", "CREDITS", "Doxyfile", "apistatus.lst", ".gitattributes", ".gitignore", ".editorconfig", ".clang-format", ".hadolint.yaml", ".markdownlint.jsonc", "CODEOWNERS")
		or path.startswith("COPYING")
	)


# (name, why, class, matcher). The first matching row wins for a file. A change to this table is a reviewable diff.
RULES = [
	("build system", "root CMake files, configure scripts, the SDK, boot data, media, host tools and the toolchain scripts shape every module", FULL, _build_system),
	("exports", "an export list change relinks every importer", FULL, _exports),
	("shared header", "a header under an include/ folder, or in a directory with sub-modules, is used by more than one module", FULL, _shared_header),
	("not built", "ENABLE_ROSTESTS is off (AF-6) and wallpapers are data; rosapps is built (REL-26)", NONE, _not_built),
	("house", "documentation, art sources, Docker files, workflows and scripts we own do not change the ReactOS binaries", NONE, _house),
]


@dataclass
class FileResult:
	path: str
	cls: str
	rule: str
	target: str = ""


@dataclass
class Decision:
	build: str
	targets: list = field(default_factory=list)
	reason: str = ""
	files: list = field(default_factory=list)


def nearest_cmake_dir(path, cmake_dirs):
	"""The closest ancestor directory of `path` that holds a CMakeLists.txt, or None. The root is ''."""
	directory = path.rpartition("/")[0]
	while True:
		if directory in cmake_dirs:
			return directory
		if not directory:
			return None
		directory = directory.rpartition("/")[0]


def classify(path, cmake_dirs, parent_dirs):
	"""Classify one path. Returns a FileResult; for module source, `target` is the directory to build."""
	for name, _, cls, matcher in RULES:
		if matcher(path, (cmake_dirs, parent_dirs)):
			return FileResult(path, cls, name)
	directory = nearest_cmake_dir(path, cmake_dirs)
	if directory is None:
		return FileResult(path, FULL, "no CMakeLists.txt found")
	if directory == "":
		return FileResult(path, FULL, "module source at the root")
	if not SAFE_DIRECTORY.match(directory):
		return FileResult(path, FULL, "unexpected directory name")
	return FileResult(path, TARGETS, "module source", directory)


def is_top(head_ref, open_pr_bases, draft):
	"""True for a ready pull request with no open pull request stacked on it (a standalone one is its own top)."""
	return (not draft) and head_ref not in set(open_pr_bases)


def decide(paths, *, force_full="", top=False, labels=(), cmake_dirs=frozenset(), parent_dirs=frozenset()):
	"""The Decision for a list of changed paths. `top` makes a source change a full build."""
	if force_full:
		return Decision(FULL, [], force_full)
	if "full-build" in labels:
		return Decision(FULL, [], "the full-build label is set")
	results = [classify(path, cmake_dirs, parent_dirs) for path in sorted(set(paths)) if path]
	highest = max((ORDER[r.cls] for r in results), default=0)
	build = [name for name, rank in ORDER.items() if rank == highest][0]
	targets = sorted({r.target for r in results if r.cls == TARGETS})
	causes = sorted({f"{r.rule}: {r.path}" for r in results if ORDER[r.cls] == highest and r.cls != NONE})
	if build == NONE:
		reason = "no changed file touches the build" if results else "no changed files"
		return Decision(NONE, [], reason, results)
	if build == FULL:
		return Decision(FULL, [], "; ".join(causes[:3]) + (f" (+{len(causes) - 3} more)" if len(causes) > 3 else ""), results)
	if len(targets) > MAX_TARGETS:
		return Decision(FULL, [], f"{len(targets)} module directories changed, more than {MAX_TARGETS}", results)
	if top:
		return Decision(FULL, [], "top of its stack with a source change", results)
	return Decision(TARGETS, targets, "module source in " + ", ".join(targets), results)


def read_lines(source):
	handle = sys.stdin if source == "-" else open(source, encoding="utf-8", errors="surrogateescape")
	with handle:
		return [line.rstrip("\n") for line in handle if line.strip()]


def cmake_directories(paths):
	"""The directories of the CMakeLists.txt paths in a list ('' for the root)."""
	return {path.rpartition("/")[0] for path in paths if path.rsplit("/", 1)[-1] == "CMakeLists.txt"}


def one_line(text):
	return re.sub(r"[\x00-\x1f\x7f]+", " ", text)


def write_outputs(decision, count):
	reason = one_line(decision.reason)
	output = os.environ.get("GITHUB_OUTPUT")
	if output:
		with open(output, "a", encoding="utf-8") as handle:
			handle.write(f"build={decision.build}\ntargets={' '.join(decision.targets)}\nreason={reason}\n")
	summary = os.environ.get("GITHUB_STEP_SUMMARY")
	if summary:
		with open(summary, "a", encoding="utf-8") as handle:
			handle.write(
				"| Changed files | Build | Targets | Reason |\n|---|---|---|---|\n"
				f"| {count} | `{decision.build}` | {' '.join(decision.targets) or 'none'} | {reason.replace('|', '/')} |\n"
			)


def main(argv=None):
	parser = argparse.ArgumentParser(description="Decide whether CI builds ReactOS for a set of changed files.")
	parser.add_argument("--files", metavar="LIST", help="changed paths, one per line (- for standard input)")
	parser.add_argument("--cmake-list", metavar="LIST", help="every CMakeLists.txt path in the tree")
	parser.add_argument("--parent-cmake-list", metavar="LIST", help="the CMakeLists.txt paths that call add_subdirectory")
	parser.add_argument("--force-full", metavar="REASON", default="", help="build everything, for this reason")
	parser.add_argument("--top", action="store_true", help="the pull request is the top of its stack: a source change builds everything")
	parser.add_argument("--label", action="append", default=[], metavar="NAME", help="a label on the pull request")
	parser.add_argument("--explain", action="store_true", help="print each file with its class and rule")
	parser.add_argument("--github-output", action="store_true", help="write the result to $GITHUB_OUTPUT and $GITHUB_STEP_SUMMARY")
	args = parser.parse_args(argv)
	paths = read_lines(args.files) if args.files else []
	if not args.files and not args.force_full:
		parser.error("--files or --force-full is required")
	cmake_paths = read_lines(args.cmake_list) if args.cmake_list else []
	parent_paths = read_lines(args.parent_cmake_list) if args.parent_cmake_list else []
	decision = decide(
		paths,
		force_full=args.force_full,
		top=args.top,
		labels=args.label,
		cmake_dirs=cmake_directories(cmake_paths),
		parent_dirs=cmake_directories(parent_paths),
	)
	if args.explain:
		for result in decision.files:
			print(f"{result.cls:8} {result.rule:22} {result.path}")
	print(f"build={decision.build}")
	print(f"targets={' '.join(decision.targets)}")
	print(f"reason={one_line(decision.reason)}")
	if args.github_output:
		write_outputs(decision, len(paths))
	return 0


if __name__ == "__main__":
	sys.exit(main())
