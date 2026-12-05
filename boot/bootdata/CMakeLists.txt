# Modified 2026-12-04 for Afterglow for ReactOS (Liminal HQ): licence texts and the Afterglow readme go on the disc, the live desktop shortcut is Afterglow Read Me, and a plain-language change list goes beside the readme (REL-10, REL-11, REL-13, REL-29).

add_subdirectory(packages)

# Setup settings file
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/txtsetup.sif DESTINATION reactos NO_CAB FOR bootcd regtest)

add_custom_target(converted_caroots_inf DEPENDS ${CMAKE_CURRENT_BINARY_DIR}/caroots.inf)
utf16le_convert(${CMAKE_CURRENT_SOURCE_DIR}/caroots.inf ${CMAKE_CURRENT_BINARY_DIR}/caroots.inf)
add_cd_file(TARGET converted_caroots_inf FILE ${CMAKE_CURRENT_BINARY_DIR}/caroots.inf DESTINATION reactos NO_CAB FOR bootcd regtest)

# Common hives
add_registry_inf(
    hivecls.inf
    hivedef.inf
    hivesft.inf
    hivesys.inf
    hivebcd.inf)

# Regtest
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/bootcdregtest/regtest.cmd DESTINATION reactos/bin FOR all)

# autorun.inf
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/autorun.inf DESTINATION root NO_CAB FOR bootcd)

# icon.ico
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/icon.ico DESTINATION root NO_CAB FOR bootcd)

# readme.txt
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/readme.txt DESTINATION root NO_CAB FOR bootcd)
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/readme.txt DESTINATION reactos FOR all)

# Afterglow readme and licence texts. On the boot CD they go in the LICENSES folder at the disc root (the readme at
# the root, as readme.txt does) and, installed, in the Windows folder, because the cab has no subfolder for them.
# The ReactOS texts are the files of the source tree, verbatim. "3rd Party Files.txt" has spaces in its name, which
# the cab would carry into reactos.inf, so a byte-for-byte copy named THIRD-PARTY.txt is made at configure time.
configure_file("${REACTOS_SOURCE_DIR}/media/doc/3rd Party Files.txt" ${CMAKE_CURRENT_BINARY_DIR}/THIRD-PARTY.txt COPYONLY)

set(_afterglow_licence_files
    ${REACTOS_SOURCE_DIR}/COPYING
    ${REACTOS_SOURCE_DIR}/COPYING.LIB
    ${REACTOS_SOURCE_DIR}/COPYING3
    ${REACTOS_SOURCE_DIR}/COPYING3.LIB
    ${REACTOS_SOURCE_DIR}/COPYING.ARM
    ${REACTOS_SOURCE_DIR}/CREDITS
    ${CMAKE_CURRENT_BINARY_DIR}/THIRD-PARTY.txt
    ${REACTOS_SOURCE_DIR}/docs/licences/LICENSE-APACHE
    ${REACTOS_SOURCE_DIR}/docs/licences/LICENSE-MIT
    # the UI font's licence, SIL Open Font License 1.1 (SHELL-80)
    ${REACTOS_SOURCE_DIR}/media/fonts/doc/AfterglowUI/OFL.txt)
add_cd_file(FILE ${_afterglow_licence_files} DESTINATION LICENSES NO_CAB FOR bootcd)
add_cd_file(FILE ${_afterglow_licence_files} DESTINATION reactos FOR bootcd livecd)

add_cd_file(FILE ${REACTOS_SOURCE_DIR}/docs/disc/README-AFTERGLOW.txt DESTINATION root NO_CAB FOR bootcd)
add_cd_file(FILE ${REACTOS_SOURCE_DIR}/docs/disc/README-AFTERGLOW.txt DESTINATION reactos FOR bootcd livecd)

# The plain-language list of what Afterglow changes, beside the readme (REL-29).
add_cd_file(FILE ${REACTOS_SOURCE_DIR}/docs/disc/AFTERGLOW-CHANGES.txt DESTINATION root NO_CAB FOR bootcd)
add_cd_file(FILE ${REACTOS_SOURCE_DIR}/docs/disc/AFTERGLOW-CHANGES.txt DESTINATION reactos FOR bootcd livecd)

## NOTE: The root setup.exe file is a renamed welcome.exe for BootCD purposes.
# welcome.exe optional custom configuration (only for LiveImage)
if(EXISTS ${CMAKE_CURRENT_SOURCE_DIR}/welcome_config/)
    # Copy the main configuration file
    add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/welcome_config/welcome.ini DESTINATION reactos NO_CAB FOR livecd)

    # Convert the translation files (name format: xx-YY.ini) into UTF-16
    file(MAKE_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}/welcome_config)
    file(GLOB I18N_FILES RELATIVE ${CMAKE_CURRENT_SOURCE_DIR}/welcome_config/ ${CMAKE_CURRENT_SOURCE_DIR}/welcome_config/*-*.ini)
    foreach(_file ${I18N_FILES})
        set(_converted_file ${CMAKE_CURRENT_BINARY_DIR}/welcome_config/${_file})
        set(_source_file ${CMAKE_CURRENT_SOURCE_DIR}/welcome_config/${_file})
        utf16le_convert(${_source_file} ${_converted_file})
        add_cd_file(TARGET converted_welcome_i18n_files FILE ${_converted_file} DESTINATION reactos/welcome NO_CAB NAME_ON_CD ${_file} FOR livecd)
        list(APPEND _converted_welcome_i18n_files ${_converted_file})
    endforeach(_file)
    add_custom_target(converted_welcome_i18n_files DEPENDS ${_converted_welcome_i18n_files})
endif()

# freeldr.ini
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/bootcd.ini DESTINATION root NO_CAB NAME_ON_CD freeldr.ini FOR bootcd)
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/bootcd_regtest.ini DESTINATION root NO_CAB NAME_ON_CD freeldr.ini FOR regtest)

# Unattend
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/bootcd/unattend.inf DESTINATION reactos NO_CAB FOR bootcd)
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/bootcdregtest/unattend.inf DESTINATION reactos NO_CAB FOR regtest)
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/livecd/unattend.inf DESTINATION reactos NO_CAB FOR livecd)

# LiveImage shortcuts
add_custom_target(livecd_links)
function(add_livecd_shortcut name path)
    # Only handle DESTINATION; transfer all the other parameters verbatim to add_link()
    cmake_parse_arguments(_shortcut "" "" "DESTINATION" ${ARGN})
    if(NOT _shortcut_DESTINATION)
        message(FATAL_ERROR "You must provide at least one destination")
    endif()

    add_link(${name} ${path} ${_shortcut_UNPARSED_ARGUMENTS})
    # Only on CMake 3.20+: target_sources(livecd_links PRIVATE ...)
    set_property(TARGET livecd_links APPEND PROPERTY SOURCES "${CMAKE_CURRENT_BINARY_DIR}/${name}.lnk")

    foreach(dest ${_shortcut_DESTINATION})
        add_cd_file(FILE "${CMAKE_CURRENT_BINARY_DIR}/${name}.lnk"
                    TARGET livecd_links
                    DESTINATION ${dest}
                    FOR livecd)
    endforeach()
endfunction()

# Win32: Use pseudo-escape hacks to work-around variables expansion by CMD.EXE
if(CMAKE_HOST_WIN32)
    macro(cmdenvvar var name used_in_quotes)
        if(${used_in_quotes})
            set(${var} "%^${name}^%") # The name itself is surrounded by '^'
        else()
            set(${var} "^%${name}^%") # The '%' are pseudo-escaped to '^%'
        endif()
    endmacro()
else()
    macro(cmdenvvar var name used_in_quotes)
        set(${var} "%${name}%")
    endmacro()
endif()

cmdenvvar(envvar_systemroot "SystemRoot" FALSE)
cmdenvvar(envvar_homedrive  "HOMEDRIVE"  FALSE)
cmdenvvar(envvar_homepath   "HOMEPATH"   FALSE)

## NOTE: What would be nice is to create this list using /media/inf/shortcuts.inf
## and taking their default english translation!

set(dir_allusers_desktop        "Profiles/All Users/Desktop")
set(dir_startmenu_programs      "Profiles/All Users/Start Menu/Programs")
set(dir_startmenu_admintools    "${dir_startmenu_programs}/Administrative Tools")
set(dir_startmenu_accessories   "${dir_startmenu_programs}/Accessories")
set(dir_startmenu_games         "${dir_startmenu_programs}/Games")
set(dir_startmenu_accessibility "${dir_startmenu_accessories}/Accessibility")
set(dir_startmenu_comms         "${dir_startmenu_accessories}/Communications")
set(dir_startmenu_entertainment "${dir_startmenu_accessories}/Entertainment")
set(dir_startmenu_systemtools   "${dir_startmenu_accessories}/System Tools")
set(dir_quicklaunch             "Profiles/Default User/Application Data/Microsoft/Internet Explorer/Quick Launch")

cmdenvvar(envvar_systemdrive "SystemDrive" TRUE)
cmdenvvar(envvar_archdir     "PROCESSOR_ARCHITECTURE:x86=I386" TRUE)
add_livecd_shortcut("Install ReactOS"
    "shell:system\\cmd.exe"
    CMDLINE_ARGS "/D /E:ON /C \"start ${envvar_systemdrive}\\${envvar_archdir}\\reactos.exe\""
    ICON "${envvar_systemroot}\\system32\\msiexec.exe"
    MINIMIZE
    DESTINATION "${dir_allusers_desktop}")

add_livecd_shortcut("Afterglow Read Me"
    "shell:windows\\README-AFTERGLOW.txt"
    ICON "${envvar_systemroot}\\system32\\shell32.dll" ICON_INDEX -152
    DESTINATION "${dir_allusers_desktop}")
# Afterglow for ReactOS (Liminal HQ, 2026-12-05): the welcome tour's entry on the live disc, whose Start menu is these prebuilt links. The link
# goes through the Windows folder because mkshelllink knows no Program Files folder. AFTERGLOW_PORCHLIGHT is set later in the configure, so
# it is read as cached (SHELL-120, SHELL-122).
if(NOT "${AFTERGLOW_PORCHLIGHT}" STREQUAL "off")
    add_livecd_shortcut("Welcome to Afterglow"
        "shell:windows\\..\\Program Files\\Afterglow\\Porchlight\\AGPORCH.EXE"
        DESTINATION "${dir_startmenu_programs}")
endif()
add_livecd_shortcut("ReactOS Explorer"
    "shell:windows\\explorer.exe" ICON_INDEX 1
    WORKDIR "${envvar_homedrive}${envvar_homepath}"
    DESTINATION "${dir_startmenu_programs}" "${dir_quicklaunch}")
add_livecd_shortcut("Command Prompt"
    "shell:system\\cmd.exe" ICON_INDEX 0
    WORKDIR "${envvar_homedrive}${envvar_homepath}"
    DESTINATION "${dir_allusers_desktop}" "${dir_startmenu_accessories}" "${dir_quicklaunch}")
add_livecd_shortcut("Device Manager"
    "shell:system\\devmgmt.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_admintools}")
add_livecd_shortcut("Event Viewer"
    "shell:system\\eventvwr.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_admintools}")
add_livecd_shortcut("Service Manager"
    "shell:system\\servman.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_admintools}")
add_livecd_shortcut("System Configuration"
    "shell:system\\msconfig.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_admintools}")
add_livecd_shortcut("Accessibility Utility Manager"
    "shell:system\\utilman.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_accessibility}")
add_livecd_shortcut("Magnify"
    "shell:system\\magnify.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_accessibility}")
add_livecd_shortcut("On-Screen Keyboard"
    "shell:system\\osk.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_accessibility}")
add_livecd_shortcut("Remote Desktop Connection"
    "shell:system\\mstsc.exe" ICON_INDEX 0
    WORKDIR "${envvar_homedrive}${envvar_homepath}"
    DESTINATION "${dir_startmenu_comms}")
add_livecd_shortcut("Multimedia Player"
    "shell:system\\mplay32.exe" ICON_INDEX 0
    WORKDIR "${envvar_homedrive}${envvar_homepath}"
    DESTINATION "${dir_startmenu_entertainment}")
add_livecd_shortcut("Sound Recorder"
    "shell:system\\sndrec32.exe" ICON_INDEX 0
    WORKDIR "${envvar_homedrive}${envvar_homepath}"
    DESTINATION "${dir_startmenu_entertainment}")
add_livecd_shortcut("Volume Control"
    "shell:system\\sndvol32.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_entertainment}")
add_livecd_shortcut("Character Map"
    "shell:system\\charmap.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_systemtools}")
add_livecd_shortcut("Clipboard Viewer"
    "shell:system\\clipbrd.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_systemtools}")
add_livecd_shortcut("Keyboard Layout Switcher"
    "shell:system\\kbswitch.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_systemtools}")
add_livecd_shortcut("ReactX Diagnostic"
    "shell:system\\dxdiag.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_systemtools}")
add_livecd_shortcut("Registry Editor"
    "shell:windows\\regedit.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_systemtools}")
add_livecd_shortcut("Task Manager"
    "shell:system\\taskmgr.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_systemtools}")
add_livecd_shortcut("Calculator"
    "shell:system\\calc.exe" ICON_INDEX 0
    WORKDIR "${envvar_homedrive}${envvar_homepath}"
    DESTINATION "${dir_startmenu_accessories}")
add_livecd_shortcut("Paint"
    "shell:system\\mspaint.exe" ICON_INDEX 0
    WORKDIR "${envvar_homedrive}${envvar_homepath}"
    DESTINATION "${dir_startmenu_accessories}")
add_livecd_shortcut("Notepad"
    "shell:system\\notepad.exe" ICON_INDEX 0
    WORKDIR "${envvar_homedrive}${envvar_homepath}"
    DESTINATION "${dir_startmenu_accessories}")
add_livecd_shortcut("WordPad"
    "shell:system\\wordpad.exe" ICON_INDEX 0
    WORKDIR "${envvar_homedrive}${envvar_homepath}"
    DESTINATION "${dir_startmenu_accessories}")
add_livecd_shortcut("Solitaire"
    "shell:system\\sol.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_games}")
add_livecd_shortcut("Spider Solitaire"
    "shell:system\\spider.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_games}")
add_livecd_shortcut("WineMine"
    "shell:system\\winmine.exe" ICON_INDEX 0
    DESTINATION "${dir_startmenu_games}")
