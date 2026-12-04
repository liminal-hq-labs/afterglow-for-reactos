# Installs the pointer files the Afterglow Outline and Large schemes name, prebuilt by liminal-hq/afterglow-themes (desktop/pointers/render.py).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

# Not built here: scripts/sync-art.py renders the files from the pinned afterglow-themes commit and commits them (ART-26). They go in
# Cursors (directory 21), where the schemes in hivesft.inf name them. The default set is not installed as files: it is the built-in
# resources of user32 (SHELL-38). Per set: twelve static pointers, and the two animated ones (busy and working) as .ani files.
foreach(_set outline large)
    foreach(_name arrow help cross ibeam no size-ns size-we size-nwse size-nesw move up hand)
        add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/afterglow-${_set}-${_name}.cur DESTINATION reactos/Cursors FOR all)
    endforeach()
    foreach(_name busy working)
        add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/afterglow-${_set}-${_name}.ani DESTINATION reactos/Cursors FOR all)
    endforeach()
endforeach()
