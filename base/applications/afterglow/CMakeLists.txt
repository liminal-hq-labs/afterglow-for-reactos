# Afterglow for ReactOS: the Liminal HQ programs that are not ReactOS's own and are not screen savers.
#
# The welcome tour, Porchlight, is built in liminal-hq-labs/afterglow-porchlight and committed as a built file (SHELL-118).
# AFTERGLOW_PORCHLIGHT chooses how much of it a disc has:
#   autostart  the program, its pictures, the Start menu entry and the Run value that opens it at each logon until it is
#              unticked (the default)
#   menu       the program, its pictures and the Start menu entry; nothing opens it by itself
#   off        nothing: a disc with no tour, as a remix that brings its own wants
# A remix that wants the tour on the disc but not on a particular machine leaves this at autostart and sets the machine value
# HKLM\Software\Liminal HQ\Afterglow Porchlight "Autostart" to 0 (docs/apps.md).
set(AFTERGLOW_PORCHLIGHT "autostart" CACHE STRING "Porchlight, the Afterglow welcome tour: autostart, menu or off")
set_property(CACHE AFTERGLOW_PORCHLIGHT PROPERTY STRINGS autostart menu off)
if(NOT AFTERGLOW_PORCHLIGHT MATCHES "^(autostart|menu|off)$")
    message(FATAL_ERROR "AFTERGLOW_PORCHLIGHT must be autostart, menu or off, not '${AFTERGLOW_PORCHLIGHT}'")
endif()

if(NOT AFTERGLOW_PORCHLIGHT STREQUAL "off")
    add_subdirectory(porchlight)
endif()
