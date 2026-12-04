#!/usr/bin/env bash
# Fetches, checks and builds the RosBE toolchain from the inputs pinned in sources.lock.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

set -euo pipefail

# Usage:
#   build-toolchain.sh --fetch-only DIRECTORY
#   build-toolchain.sh INSTALL_DIRECTORY SOURCE_DIRECTORY
#
# --fetch-only downloads every input listed in sources.lock into DIRECTORY and checks it: a tarball
# against its SHA-256, a Git repository against its commit and tree. Nothing is built. Files that are
# already there and correct are kept, so a run can be repeated.
#
# The second form does the same into SOURCE_DIRECTORY, then builds ReactOS's RosBE (gcc 8.4.0, binutils
# 2.36 with the SEH patch, mingw-w64 v6.0.0, ReactOS's CMake 3.17.2, ninja 1.10.0, bison and flex) for
# i386 and amd64 into INSTALL_DIRECTORY, which must not exist yet. The tarballs stay in SOURCE_DIRECTORY
# exactly as downloaded; the two Git trees are saved there as .tar.gz files, so the image can offer the
# corresponding source.
#
# The steps mirror the build script ReactOS's own CI uses (a gist by zefklop, revision
# e583d55a89e7644780719695acb38cc9f7fd4759): the same downloads, the same two patches and the same call
# to RosBE-Builder.sh. What is added is the hash check on every input. CFLAGS and CXXFLAGS are taken from
# the environment, because RosBE-Builder.sh otherwise builds the host tools with -march=native; the
# Dockerfile sets generic x86-64 flags. The flags for the code the cross compilers emit are RosBE's own.

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
lock="${ROSBE_LOCK:-${here}/sources.lock}"

die() {
	echo "build-toolchain: $*" >&2
	exit 1
}

sha256_of() {
	sha256sum "$1" | cut -d ' ' -f 1
}

# fetch_file NAME SHA256 URL...
fetch_file() {
	local dir="$1" name="$2" want="$3"
	shift 3
	local dest="${dir}/${name}" url

	if [ -f "$dest" ] && [ "$(sha256_of "$dest")" = "$want" ]; then
		echo "ok (kept)  ${name}"
		return 0
	fi

	for url in "$@"; do
		rm -f "${dest}.part"
		if ! curl --fail --silent --show-error --location --retry 3 --retry-delay 5 \
			--connect-timeout 30 --max-time 1200 --output "${dest}.part" "$url"; then
			echo "failed     ${name} from ${url}" >&2
			continue
		fi
		local got
		got="$(sha256_of "${dest}.part")"
		if [ "$got" = "$want" ]; then
			mv "${dest}.part" "$dest"
			echo "ok         ${name} from ${url}"
			return 0
		fi
		echo "MISMATCH   ${name} from ${url}: got ${got}, want ${want}" >&2
	done

	rm -f "${dest}.part"
	die "no source gave ${name} with SHA-256 ${want}"
}

# fetch_git DIRECTORY NAME COMMIT TREE URL
# Leaves DIRECTORY/NAME-COMMIT.tar.gz holding NAME/ without its .git folder.
fetch_git() {
	local dir="$1" name="$2" commit="$3" tree="$4" url="$5"
	local out="${dir}/${name}-${commit}.tar.gz"

	if [ -f "$out" ]; then
		echo "ok (kept)  ${name} at ${commit}"
		return 0
	fi

	local scratch
	scratch="$(mktemp -d)"
	git init --quiet "${scratch}/${name}"
	git -C "${scratch}/${name}" fetch --quiet --depth=1 "$url" "$commit"
	git -C "${scratch}/${name}" checkout --quiet --detach FETCH_HEAD

	local got_commit got_tree
	got_commit="$(git -C "${scratch}/${name}" rev-parse HEAD)"
	got_tree="$(git -C "${scratch}/${name}" rev-parse 'HEAD^{tree}')"
	[ "$got_commit" = "$commit" ] || die "${name}: commit is ${got_commit}, want ${commit}"
	[ "$got_tree" = "$tree" ] || die "${name}: tree is ${got_tree}, want ${tree}"

	tar --anchored --exclude="${name}/.git" --sort=name --owner=0 --group=0 --numeric-owner \
		-C "$scratch" -cf - "$name" | gzip -n -9 >"${out}.part"
	mv "${out}.part" "$out"
	rm -rf -- "${scratch:?}"
	echo "ok         ${name} at ${commit} (tree ${tree})"
}

# fetch_all DIRECTORY: reads sources.lock.
fetch_all() {
	local dir="$1" kind name f3 f4 f5 rest
	mkdir -p "$dir"
	[ -f "$lock" ] || die "missing ${lock}"

	while read -r kind name f3 f4 f5 rest; do
		case "$kind" in
		'' | '#'*) continue ;;
		file)
			# shellcheck disable=SC2086 # the mirror list is split on purpose
			fetch_file "$dir" "$name" "$f3" "$f4" $f5 $rest
			;;
		git) fetch_git "$dir" "$name" "$f3" "$f4" "$f5" ;;
		*) die "unknown line in sources.lock: ${kind} ${name}" ;;
		esac
	done <"$lock"
}

# lock_commit NAME: prints the pinned commit of a Git entry.
lock_commit() {
	awk -v n="$1" '$1 == "git" && $2 == n { print $3 }' "$lock"
}

if [ "${1:-}" = "--fetch-only" ]; then
	[ "$#" -eq 2 ] || die "usage: build-toolchain.sh --fetch-only DIRECTORY"
	fetch_all "$2"
	exit 0
fi

[ "$#" -eq 2 ] || die "usage: build-toolchain.sh INSTALL_DIRECTORY SOURCE_DIRECTORY | --fetch-only DIRECTORY"
install_dir="$1"
src_dir="$2"
[ ! -e "$install_dir" ] || die "${install_dir} already exists"

fetch_all "$src_dir"

work="$(mktemp -d)"
trap 'rm -rf -- "${work:?}"' EXIT

rosbe_commit="$(lock_commit RosBE)"
cmake_commit="$(lock_commit CMake)"

tar --no-same-owner -xzf "${src_dir}/RosBE-${rosbe_commit}.tar.gz" -C "$work"
builder="${work}/RosBE/RosBE-Unix/Base-i386"
sources="${builder}/sources"
stage="${work}/stage"
mkdir "$stage"

# unpack TARBALL DIRECTORY-IN-TARBALL MODULE
unpack() {
	tar --no-same-owner -xf "${src_dir}/$1" -C "$stage"
	mv "${stage}/$2" "${stage}/$3"
}

# pack MODULE: stores the module the way RosBE-Builder.sh reads it, then drops the tree.
pack() {
	tar --sort=name --owner=0 --group=0 --numeric-owner -C "$stage" -cf - "$1" | bzip2 -9 >"${sources}/$1.tar.bz2"
	rm -rf -- "${stage:?}/$1"
}

unpack binutils-2.36.tar.xz binutils-2.36 binutils
patch --quiet -d "${stage}/binutils" -p1 <"${work}/RosBE/Patches/binutils-seh_pushframe-jgardou.patch"
pack binutils

unpack gcc-8.4.0.tar.xz gcc-8.4.0 gcc
pack gcc

unpack bison-3.5.4.tar.xz bison-3.5.4 bison
pack bison

tar --no-same-owner -xzf "${src_dir}/CMake-${cmake_commit}.tar.gz" -C "$stage"
mv "${stage}/CMake" "${stage}/cmake"
pack cmake

unpack flex-2.6.4.tar.gz flex-2.6.4 flex
pack flex

unpack gmp-6.2.0.tar.xz gmp-6.2.0 gmp
patch --quiet -d "${stage}/gmp" -p2 <"${work}/RosBE/Patches/GMP-6.2.0-C89-fixes.patch"
pack gmp

unpack mingw-w64-v6.0.0.tar.bz2 mingw-w64-v6.0.0 mingw_w64
pack mingw_w64

unpack mpc-1.1.0.tar.gz mpc-1.1.0 mpc
pack mpc

unpack mpfr-4.0.2.tar.xz mpfr-4.0.2 mpfr
pack mpfr

unpack ninja-1.10.0.tar.gz ninja-1.10.0 ninja
pack ninja

cp -R "${work}/RosBE/Tools" "${builder}/tools"

echo "Building with CFLAGS=\"${CFLAGS:-}\" CXXFLAGS=\"${CXXFLAGS:-}\""
if ! echo yes | "${builder}/RosBE-Builder.sh" "$install_dir"; then
	echo "build-toolchain: RosBE-Builder.sh failed; last lines of its log:" >&2
	tail -n 80 "${sources}/build.log" >&2 || true
	exit 1
fi
