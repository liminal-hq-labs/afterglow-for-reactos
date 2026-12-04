#!/usr/bin/env bash
# Installs apt packages on a CI runner, retrying a transient failure: apt-get update, then apt-get install.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Usage: sudo bash scripts/apt-retry.sh PACKAGE...
#
# Runs `apt-get update` and `apt-get install -y --no-install-recommends PACKAGE...` up to three times, waiting a little longer between
# tries. A try fails when either command fails, and also when the install says `Unable to locate package`: that is a runner whose
# `apt-get update` fetched only some of its sources and left no Ubuntu package lists (seen once on a runner that listed only
# packages.microsoft.com), and a second update fixes it. After the last try it exits 1 with the last output, so a real failure still fails the job.
#
# APT_GET names the apt-get program (default apt-get) and APT_RETRY_SLEEP the seconds waited after the first failure (default 5, then
# twice that); the unit tests set both.

set -euo pipefail

if [ "$#" -eq 0 ]; then
	echo "usage: apt-retry.sh PACKAGE..." >&2
	exit 2
fi

apt_get=${APT_GET:-apt-get}
pause=${APT_RETRY_SLEEP:-5}
tries=3
log=$(mktemp)
trap 'rm -f "$log"' EXIT

for ((try = 1; try <= tries; try++)); do
	if "$apt_get" update >"$log" 2>&1 && "$apt_get" install -y --no-install-recommends "$@" >>"$log" 2>&1; then
		cat "$log"
		exit 0
	fi
	echo "apt-retry: try $try of $tries failed:" >&2
	tail -n 20 "$log" >&2
	if grep -q 'Unable to locate package' "$log"; then
		echo "apt-retry: the package lists are incomplete, so the next try runs apt-get update again" >&2
	fi
	if [ "$try" -lt "$tries" ]; then
		sleep $((pause * try))
	fi
done

echo "apt-retry: giving up after $tries tries; the last output is above" >&2
exit 1
