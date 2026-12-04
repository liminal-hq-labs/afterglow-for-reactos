#!/usr/bin/env bash
# Checks that the files Liminal HQ added carry the SPDX licence header AGENTS.md requires.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

set -euo pipefail

# The header is a one-line summary, a blank comment line, then the copyright block, within the
# first ten lines. Only the folders and files Liminal HQ owns are checked: ReactOS's own tree keeps
# its own headers and licences, and a file we add inside it takes the licence of that module
# (see docs/licences/README.md). Markdown, JSON and lockfiles are exempt. Exits 1 and lists
# offenders.

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$(dirname "${BASH_SOURCE[0]}")")"

missing=()

is_candidate() {
	case "$1" in
	*.lock | *.json | *.jsonc | *.md) return 1 ;;
	*.sh | *.py | *.js | *.mjs | *.yml | *.yaml | *.toml | *.svg) return 0 ;;
	Dockerfile | */Dockerfile) return 0 ;;
	*) return 1 ;;
	esac
}

# The Liminal HQ folders, and the files at the top level that are ours (the rest of the top level is
# ReactOS's). Add one here when the project grows one.
owned=(assets scripts docs docker .github .hadolint.yaml)

list="$(git ls-files --cached --others --exclude-standard -- "${owned[@]}")"

while IFS= read -r f; do
	[ -f "$f" ] || continue
	is_candidate "$f" || continue
	case "$f" in
	docs/licences/*) continue ;;
	esac
	head="$(head -n 10 "$f")"
	if ! grep -q 'SPDX-License-Identifier: Apache-2.0 OR MIT' <<<"$head"; then
		missing+=("$f")
	elif ! grep -q '(c) Copyright 2026 Liminal HQ, Scott Morris' <<<"$head"; then
		missing+=("$f (copyright line)")
	fi
done <<<"$list"

if [ "${#missing[@]}" -gt 0 ]; then
	echo "Missing or wrong licence header (see AGENTS.md, 'Licence headers'):"
	printf '  %s\n' "${missing[@]}"
	exit 1
fi
echo "check-headers: ok"
