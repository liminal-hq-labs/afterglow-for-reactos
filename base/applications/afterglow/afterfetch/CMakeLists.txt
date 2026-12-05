# Installs Afterfetch, the Afterglow system information program, and the neofetch, fastfetch, screenfetch and winfetch names for it.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

# Not built here: afterfetch.exe is built from liminal-hq-labs/afterfetch and committed (SHELL-126).
# scripts/check-apps.py requires this file to name it. The four shims are ours and are named here too:
# scripts/tests/test_check_apps.py requires each of them to exist and to pass its arguments on (SHELL-128).
#
# All five files go to the system32 folder (reactos/system32 on the disc, which is %SystemRoot%\system32 once installed and on
# the live disc), where every command prompt looks, as it does for the screen savers: no PATH change, no folder of its own
# and no Start menu entry, because it is a command-line program (SHELL-127).
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/afterfetch.exe DESTINATION reactos/system32 FOR all)

foreach(_shim neofetch fastfetch screenfetch winfetch)
    add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/${_shim}.cmd DESTINATION reactos/system32 FOR all)
endforeach()
