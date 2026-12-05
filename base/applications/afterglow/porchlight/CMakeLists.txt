# Installs Porchlight, the Afterglow welcome tour: a prebuilt program pinned by assets/afterglow/apps.toml.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

# Not built here: AGPORCH.EXE is built from liminal-hq-labs/afterglow-porchlight and committed (SHELL-118).
# scripts/check-apps.py requires this file to name it and the three pointer pictures below.
#
# An installed system has the program in \Program Files\Afterglow\Porchlight (directory 83 of reactos.dff.in) and its
# pictures in the images folder under it (84): the program looks for `images\` beside itself and takes its own folder as
# the place to read a remix's pages from (WLC-43). The live disc has the same folders under its root, so the Start menu
# entry's path is the same on both. A language other than English still gets "Program Files": it is a name of ours, not
# the system's ProgramFilesDir.
set(_porchlight_installed programfiles/afterglow/porchlight)
set(_porchlight_live "Program Files/Afterglow/Porchlight")

add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/AGPORCH.EXE DESTINATION ${_porchlight_installed} FOR bootcd)
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/AGPORCH.EXE DESTINATION ${_porchlight_live} FOR livecd)

# The pictures. The pointer ones are files here; the ten palette previews are the files the Appearance page of Setup
# shows (scripts/sync-art.py renders them), copied at configure time under the names the tour's pages use, because the
# cab keeps a file's own name.
set(_porchlight_images
    ${CMAKE_CURRENT_SOURCE_DIR}/afterglow-pointer-default.bmp
    ${CMAKE_CURRENT_SOURCE_DIR}/afterglow-pointer-large.bmp
    ${CMAKE_CURRENT_SOURCE_DIR}/afterglow-pointer-outline.bmp)
foreach(_palette dusk ember aurora graphite indigo)
    foreach(_mode "" light)
        if(_mode)
            set(_suffix "-${_mode}")
        else()
            set(_suffix "")
        endif()
        set(_image ${CMAKE_CURRENT_BINARY_DIR}/images/afterglow-preview-${_palette}${_suffix}.bmp)
        configure_file("${REACTOS_SOURCE_DIR}/dll/win32/syssetup/resources/thm${_palette}${_mode}.bmp" ${_image} COPYONLY)
        list(APPEND _porchlight_images ${_image})
    endforeach()
endforeach()

foreach(_image ${_porchlight_images})
    add_cd_file(FILE ${_image} DESTINATION ${_porchlight_installed}/images FOR bootcd)
    add_cd_file(FILE ${_image} DESTINATION "${_porchlight_live}/images" FOR livecd)
endforeach()

# The Start menu entry (syssetup reads afterglow_shortcuts.inf when it is there, SHELL-120) and, for autostart, the Run value.
set(_porchlight_inf ${CMAKE_CURRENT_BINARY_DIR}/afterglow_shortcuts.inf)
utf16le_convert(${CMAKE_CURRENT_SOURCE_DIR}/afterglow_shortcuts.inf ${_porchlight_inf})
add_custom_target(afterglow_shortcuts_inf DEPENDS ${_porchlight_inf})
add_cd_file(TARGET afterglow_shortcuts_inf FILE ${_porchlight_inf} DESTINATION reactos/inf FOR all)

if(AFTERGLOW_PORCHLIGHT STREQUAL "autostart")
    add_registry_inf(porchlight_reg.inf)
endif()
