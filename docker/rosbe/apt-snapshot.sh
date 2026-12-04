#!/usr/bin/env bash
# Points apt at a fixed snapshot of the Ubuntu archive, so the same date always installs the same packages.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

set -euo pipefail

# Usage: apt-snapshot.sh TIMESTAMP   (for example 20261201T000000Z)
#
# The base images have no CA bundle and the snapshot service only answers over HTTPS, so the bundle is
# installed first from the archive the image shipped with (apt checks its signature), then the sources
# move to the snapshot. Ubuntu 22.04 keeps its sources in sources.list and 24.04 in ubuntu.sources.

snapshot="${1:?usage: apt-snapshot.sh TIMESTAMP}"
export DEBIAN_FRONTEND=noninteractive

apt-get update --quiet
apt-get install --yes --no-install-recommends ca-certificates

for list in /etc/apt/sources.list /etc/apt/sources.list.d/ubuntu.sources; do
	if [ -f "$list" ]; then
		sed -i -E "s#https?://(archive|security)\.ubuntu\.com/ubuntu/?#https://snapshot.ubuntu.com/ubuntu/${snapshot}/#" "$list"
	fi
done

# A snapshot's Release files are not renewed, so their Valid-Until date passes.
echo 'Acquire::Check-Valid-Until "false";' >/etc/apt/apt.conf.d/99snapshot

rm -rf /var/lib/apt/lists/*
apt-get update --quiet
