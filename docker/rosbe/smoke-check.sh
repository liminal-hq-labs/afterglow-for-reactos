#!/usr/bin/env bash
# Checks a built RosBE image: tool versions, that every program finds its libraries, and that it can compile.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

# The check scripts are single-quoted on purpose: they run in the container, not here.
# shellcheck disable=SC2016
set -euo pipefail

# Usage: smoke-check.sh IMAGE
#
# IMAGE is anything `docker run` accepts: a tag or a digest. Every check runs in a fresh container as
# the image's own user, and a failed check is reported before the script exits with 1.

image="${1:?usage: smoke-check.sh IMAGE}"
failures=0

# in_image SCRIPT [ARGUMENT...]: runs a bash script in the image with the toolchain on PATH.
in_image() {
	docker run --rm "$image" bash -c 'export PATH="/opt/rosbe/i386/bin:/opt/rosbe/amd64/bin:/opt/rosbe/bin:$PATH"; '"$1" _ "${@:2}"
}

# check DESCRIPTION SCRIPT [ARGUMENT...]: passes when the script exits 0.
check() {
	local what="$1"
	shift
	local out
	if out="$(in_image "$@" 2>&1)"; then
		echo "ok    ${what}"
	else
		echo "FAIL  ${what}"
		printf '        %s\n' "${out//$'\n'/$'\n        '}"
		failures=$((failures + 1))
	fi
}

# tool_version DESCRIPTION TOOL FLAG TEXT: the first line of the tool's version output contains TEXT.
tool_version() {
	local what="$1" tool="$2" flag="$3" want="$4"
	check "${what} reports ${want}" "${tool} ${flag} 2>&1 | head -n 1 | tee /dev/stderr | grep -qF -- '${want}'"
}

tool_version "i386 gcc" i686-w64-mingw32-gcc --version "8.4.0"
tool_version "i386 ld" i686-w64-mingw32-ld --version "2.36"
tool_version "amd64 gcc" x86_64-w64-mingw32-gcc --version "8.4.0"
tool_version "amd64 ld" x86_64-w64-mingw32-ld --version "2.36"
tool_version "cmake" cmake --version "3.17.2"
tool_version "ninja" ninja --version "1.10.0"
tool_version "bison" bison --version "3.5.4"
tool_version "flex" flex --version "2.6.4"
tool_version "ccache" ccache --version "ccache version"
tool_version "rsvg-convert" rsvg-convert --version "rsvg-convert"
tool_version "xmllint" xmllint --version "xmllint"

check "RosBE.sh starts in a read-only install and reports gcc 8.4.0" \
	'echo "i686-w64-mingw32-gcc --version | head -n 1" | /opt/rosbe/RosBE.sh . 0 i386 2>&1 | tee /dev/stderr | grep -F "8.4.0"'

check "no program in /opt/rosbe has a missing library" '
	missing=0
	while IFS= read -r f; do
		[ "$(head -c 4 "$f" | od -An -c | tr -d " ")" = "177ELF" ] || continue
		if ldd "$f" 2>/dev/null | grep -F "not found"; then
			echo "  in $f"
			missing=1
		fi
	done < <(find /opt/rosbe -type f)
	exit "$missing"'

check "i386 gcc builds a 32-bit PE program" '
	cd "$(mktemp -d)"
	printf "int main(void) { return 0; }\n" > t.c
	i686-w64-mingw32-gcc -o t.exe t.c
	file t.exe | tee /dev/stderr | grep -F "PE32 executable"'

check "amd64 gcc builds a 64-bit PE program" '
	cd "$(mktemp -d)"
	printf "int main(void) { return 0; }\n" > t.c
	x86_64-w64-mingw32-gcc -o t.exe t.c
	file t.exe | tee /dev/stderr | grep -F "PE32+ executable"'

check "the patched binutils assembles a .seh_pushframe directive" '
	cd "$(mktemp -d)"
	printf "\t.text\n\t.globl f\n\t.def f; .scl 2; .type 32; .endef\n\t.seh_proc f\nf:\n\t.seh_pushframe\n\t.seh_endprologue\n\tret\n\t.seh_endproc\n" > t.s
	x86_64-w64-mingw32-as -o t.o t.s'

# The host compiler is gcc 11 from the runtime stage's Ubuntu 24.04 (11.5.0); the proven run's 22.04 had 11.4.0. Both are gcc 11, which is the point.
tool_version "host compiler (CC)" '$CC' --version ") 11."
tool_version "host C++ compiler (CXX)" '$CXX' --version ") 11."

check "the host compiler builds a program" '
	cd "$(mktemp -d)"
	printf "#include <stdio.h>\nint main(void) { puts(\"ok\"); return 0; }\n" > t.c
	"$CC" -o t t.c && ./t'

check "Pillow 13.0.0 imports" 'python3 -c "import PIL; assert PIL.__version__ == \"13.0.0\", PIL.__version__"'

tool_version "m4" m4 --version "m4"

# bison and flex run m4 as a subprocess, so their --version passing proves nothing about it. These
# generate a parser and a scanner and run them, as ReactOS's wpp tool does at build time.
check "bison generates a parser that builds and runs" '
	cd "$(mktemp -d)"
	printf "%%{\n#include <stdio.h>\nint yylex(void) { return 0; }\nvoid yyerror(const char *s) { (void)s; }\n%%}\n%%%%\nstart: ;\n" > g.y
	bison -d -o g.tab.c g.y
	printf "#include \"g.tab.c\"\nint main(void) { return yyparse(); }\n" > main.c
	"$CC" -o g main.c
	./g'

check "flex generates a scanner that builds and runs" '
	cd "$(mktemp -d)"
	printf "%%{\n#include <stdio.h>\n%%}\n%%option noyywrap\n%%%%\n[a-z]+ { puts(\"word\"); }\n[^a-z]+ { }\n%%%%\nint main(void) { yylex(); return 0; }\n" > s.l
	flex -o s.c s.l
	"$CC" -o s s.c
	echo abc | ./s | grep -qx word'

check "the user is builder (1001) and /opt/rosbe is read-only to it" '
	[ "$(id -u)" = 1001 ] && [ "$(id -g)" = 1001 ] && [ ! -w /opt/rosbe ] && [ -w /work ]'

check "the source offer and the verified tarballs are in /usr/src/rosbe" '
	cd /usr/src/rosbe
	test -f SOURCE-OFFER.md && test -f sources.lock && test -f gcc-8.4.0.tar.xz
	sha256sum --check --strict <(awk "\$1 == \"file\" { print \$3 \"  \" \$2 }" sources.lock)'

if [ "$failures" -gt 0 ]; then
	echo "smoke-check: ${failures} check(s) failed"
	exit 1
fi
echo "smoke-check: all checks passed"
