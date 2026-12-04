#!/usr/bin/env bash
# Runs a ReactOS build step inside the pinned RosBE image: scripts/ci-build.sh STEP.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

set -euo pipefail

# Usage: ci-build.sh pull | optional | configure | build | bootcd | ccache-stats | versions
#
# The image is the one line in docker/rosbe/IMAGE (CI-16). The workspace is mounted at /work, with the
# ReactOS tree in src/, the build in build/ and the ccache in ccache/ beside it, so the same command works
# on a laptop from a directory laid out that way. The container runs as the caller's user, so the files it
# writes belong to the caller. The toolchain is entered the way ReactOS's CI does, by piping the command
# into RosBE.sh. Settings come from the environment: ARCH (default i386), DLL_VERSION (default 0x502),
# WORKSPACE (default GITHUB_WORKSPACE, else the current directory), and the CCACHE_* variables the
# workflow sets (CCACHE_MAXSIZE, CCACHE_SLOPPINESS, CCACHE_COMPILERCHECK).

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
image="$(head -n 1 "${here}/../docker/rosbe/IMAGE")"
workspace="$(cd "${WORKSPACE:-${GITHUB_WORKSPACE:-.}}" && pwd)"
arch="${ARCH:-i386}"
dll_version="${DLL_VERSION:-0x502}"

step="${1:?usage: ci-build.sh pull|optional|configure|build|bootcd|ccache-stats|versions}"

# in_image COMMAND...: runs the command in the image with the workspace mounted at /work. HOME is set to
# a folder that exists, because the caller's uid has no home folder in the image.
in_image() {
	docker run --rm \
		--user "$(id -u):$(id -g)" \
		--volume "${workspace}:/work" --workdir /work \
		--env HOME=/tmp \
		--env CCACHE_DIR=/work/ccache --env CCACHE_BASEDIR=/work \
		--env CCACHE_MAXSIZE --env CCACHE_SLOPPINESS --env CCACHE_COMPILERCHECK \
		"${image}" "$@"
}

# in_rosbe COMMAND: runs one shell command line inside RosBE's environment.
in_rosbe() {
	in_image bash -c 'echo "$1" | /opt/rosbe/RosBE.sh . 0 "$2"' _ "$1" "${arch}"
}

case "${step}" in
pull)
	docker pull "${image}"
	;;
optional)
	# Wine Gecko, WineVDM and the Droid fallback font come from outside the tree, hash-checked (REL-31, CI-21); this runs on the host, not in the image.
	python3 -I "${here}/fetch-optional.py" --dest "${workspace}/src/modules/optional"
	;;
configure)
	mkdir -p "${workspace}/build" "${workspace}/ccache"
	in_rosbe "cmake -S /work/src -B /work/build -G Ninja -DCMAKE_TOOLCHAIN_FILE:FILEPATH=toolchain-gcc.cmake -DARCH:STRING=${arch} -DCMAKE_BUILD_TYPE=Release -DDLL_EXPORT_VERSION=${dll_version} -DENABLE_CCACHE=1 -DENABLE_ROSAPPS=1"
	;;
build)
	in_rosbe "cmake --build /work/build -- -k0"
	;;
bootcd)
	in_rosbe "cmake --build /work/build --target bootcd"
	;;
ccache-stats)
	in_image ccache -s
	;;
versions)
	# The command is single-quoted on purpose: it expands inside the container.
	# shellcheck disable=SC2016
	# One line per tool, for BUILD-INFO.txt. gcc is the RosBE cross compiler, the one that builds ReactOS.
	in_rosbe 'echo "gcc: $(gcc --version | head -n 1)"; echo "cmake: $(cmake --version | head -n 1)"; echo "ninja: $(ninja --version)"; echo "ld: $(ld --version | head -n 1)"' | tail -n 4
	;;
*)
	echo "ci-build.sh: unknown step: ${step}" >&2
	exit 2
	;;
esac
