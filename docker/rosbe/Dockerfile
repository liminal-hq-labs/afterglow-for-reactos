# syntax=docker/dockerfile:1.20@sha256:26147acbda4f14c5add9946e2fd2ed543fc402884fd75146bd342a7f6271dc1d
# The ReactOS Build Environment (RosBE 2.2.1) and the art tools, for Afterglow for ReactOS CI.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

# Two stages. The toolchain is built on Ubuntu 22.04 (gcc 11, glibc 2.35), the host ReactOS's own CI
# builds RosBE on, because gcc 8.4, flex 2.6.4 and bison 3.5.4 are old enough that a newer host
# compiler is a risk. The result runs on Ubuntu 24.04 (glibc 2.39), which has the Python 3.12 that
# Pillow 13 needs. GMP, MPFR and MPC are linked statically into the compiler; smoke-check.sh proves
# that every program in the toolchain finds its libraries.

ARG UBUNTU_BUILD=ubuntu:22.04@sha256:b000e69a50ff940390233025e7a337fb8469b509e2334fa4d018ac30f3e18cdb
ARG UBUNTU_RUNTIME=ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391
ARG APT_SNAPSHOT=20261201T000000Z

FROM ${UBUNTU_BUILD} AS toolchain
ARG APT_SNAPSHOT
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# RosBE-Builder.sh checks for exactly these (python means a "python" command, hence python-is-python3).
RUN --mount=type=bind,source=apt-snapshot.sh,target=/usr/local/sbin/apt-snapshot.sh \
	bash /usr/local/sbin/apt-snapshot.sh "${APT_SNAPSHOT}" \
	&& apt-get install --yes --no-install-recommends \
		build-essential bzip2 ca-certificates curl git m4 patch pkg-config python-is-python3 python3 texinfo xz-utils zlib1g-dev \
	&& rm -rf /var/lib/apt/lists/*

# Generic x86-64 flags for the host tools, so the toolchain runs on any runner. RosBE-Builder.sh
# would otherwise use -march=native. The flags for the code the cross compilers emit are RosBE's own.
ENV CFLAGS="-pipe -O2 -g0 -march=x86-64 -mtune=generic" \
	CXXFLAGS="-pipe -O2 -g0 -march=x86-64 -mtune=generic"

WORKDIR /src
COPY sources.lock build-toolchain.sh ./
RUN ./build-toolchain.sh /opt/rosbe /opt/rosbe-src

FROM ${UBUNTU_RUNTIME} AS runtime
ARG APT_SNAPSHOT
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# gcc 11 is the host compiler: ReactOS builds its own build tools (widl, spec2def, mkhive and others)
# for the machine it runs on before it cross-compiles anything. It is the compiler of the Ubuntu 22.04
# runner this tree was first built on, so 24.04's default gcc 13 is left out on purpose. m4 is run by
# bison and flex (the bison and flex built above do not carry it), so ReactOS's own host tools need it.
RUN --mount=type=bind,source=apt-snapshot.sh,target=/usr/local/sbin/apt-snapshot.sh \
	bash /usr/local/sbin/apt-snapshot.sh "${APT_SNAPSHOT}" \
	&& apt-get install --yes --no-install-recommends \
		bash ca-certificates ccache file fonts-dejavu-core fonts-liberation g++-11 gcc-11 git gzip libc6-dev libstdc++6 \
		libxml2-utils librsvg2-bin m4 make python3 python3-pip python3-venv tar xz-utils zstd \
	&& rm -rf /var/lib/apt/lists/*

# Ubuntu 24.04 does not allow pip into the system Python, so Pillow goes into a virtual environment.
COPY requirements.txt /tmp/requirements.txt
RUN python3 -m venv /opt/venv \
	&& /opt/venv/bin/pip install --no-cache-dir --require-hashes --only-binary=:all: --requirement /tmp/requirements.txt \
	&& rm /tmp/requirements.txt

COPY --from=toolchain /opt/rosbe /opt/rosbe

# The source that goes with the binaries above: every tarball as downloaded, the RosBE and CMake trees
# (RosBE carries the patches), and the script and hashes that built them. SOURCE-OFFER.md says how to
# get the same files from outside the image.
COPY --from=toolchain /opt/rosbe-src /usr/src/rosbe
COPY sources.lock build-toolchain.sh SOURCE-OFFER.md /usr/src/rosbe/

RUN groupadd --gid 1001 builder \
	&& useradd --create-home --uid 1001 --gid 1001 --shell /bin/bash builder \
	&& mkdir /work \
	&& chown builder:builder /work

ENV PATH=/opt/venv/bin:${PATH} \
	ROSBE_DIR=/opt/rosbe \
	CC=gcc-11 \
	CXX=g++-11

LABEL org.opencontainers.image.title="rosbe" \
	org.opencontainers.image.source="https://github.com/liminal-hq-labs/afterglow-for-reactos" \
	org.opencontainers.image.description="RosBE 2.2.1 (gcc 8.4.0, binutils 2.36 with SEH, mingw-w64 v6.0.0, ReactOS's CMake 3.17.2, ninja 1.10.0, bison 3.5.4, flex 2.6.4) and the art tools, for Afterglow for ReactOS CI. The matching source is in /usr/src/rosbe; see SOURCE-OFFER.md there." \
	org.opencontainers.image.licenses="GPL-3.0-or-later AND GPL-2.0-or-later AND LGPL-3.0-or-later AND BSD-3-Clause AND Apache-2.0 AND ZPL-2.1"

USER builder
WORKDIR /work
CMD ["bash"]
