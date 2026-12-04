#!/usr/bin/env bash
# Builds the ReactOS Build Environment (RosBE) toolchain for CI, from pinned inputs.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

set -euo pipefail

# Usage: ci-rosbe.sh DIRECTORY
#
# ReactOS's own CI compiles gcc 8.4, binutils and cmake into a RosBE directory with a build script
# kept in a gist. This wrapper fetches that script at one pinned revision, checks its SHA-256,
# and pins the two Git clones it makes (RosBE and ReactOS's CMake fork) to commits, so the
# toolchain does not move under us. The script still downloads the GNU, mingw-w64, flex and ninja
# sources without checking them; AF-10 in docs/decisions.md records that as a known gap.
#
# Run it from a directory where it may create RosBE-git and the downloaded sources.

gist_revision="e583d55a89e7644780719695acb38cc9f7fd4759"
gist_sha256="ea42b032fdf9b8b51e993ebe0d1aedc8714f7eff522f4a2fbac7b9aa32a9263c"
gist_url="https://gist.githubusercontent.com/zefklop/b2d6a0b470c70183e93d5285a03f5899/raw/${gist_revision}/build_rosbe_ci.sh"
rosbe_commit="f94ba214bd0582e7cbd2ef5d0d60cd749a17aa21"
cmake_commit="07c58033d74bad5466775fb2dad7d84494a846bd"

target="${1:?usage: ci-rosbe.sh DIRECTORY}"

curl --fail --silent --show-error --location --output build_rosbe_ci.sh "$gist_url"
echo "${gist_sha256}  build_rosbe_ci.sh" | sha256sum --check --strict -

# Pin the two clones. Each substitution must hit exactly one line, or the script has changed shape.
python3 -I - "$rosbe_commit" "$cmake_commit" <<'PY'
import sys
from pathlib import Path

rosbe_commit, cmake_commit = sys.argv[1:3]
path = Path("build_rosbe_ci.sh")
text = path.read_text()
replacements = {
    "git clone --depth=1 --branch=unix_amd64 https://github.com/zefklop/RosBE.git $ROSBE_GIT_DIR":
        "git clone https://github.com/zefklop/RosBE.git $ROSBE_GIT_DIR\n"
        f"git -C $ROSBE_GIT_DIR checkout --quiet --detach {rosbe_commit}",
    "git clone --depth=1 --branch=cmake-3.17.2-reactos https://github.com/reactos/CMake.git cmake":
        "git clone https://github.com/reactos/CMake.git cmake\n"
        f"git -C cmake checkout --quiet --detach {cmake_commit}",
}
for old, new in replacements.items():
    if text.count(old) != 1:
        sys.exit(f"ci-rosbe: expected one occurrence of: {old}")
    text = text.replace(old, new)
path.write_text(text)
PY

chmod +x build_rosbe_ci.sh
./build_rosbe_ci.sh "$target"
