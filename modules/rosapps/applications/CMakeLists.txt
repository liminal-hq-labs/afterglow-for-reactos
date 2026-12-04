# Afterglow for ReactOS: changed by Liminal HQ, 2026-12-04. The eight rosapps screen savers (screensavers/) are not built or installed, so
# the savers in Display Properties are Afterglow's own (REL-27).
add_subdirectory(cmdutils)
add_subdirectory(devutils)
if(ARCH STREQUAL "i386")
    add_subdirectory(fraginator)
endif()
add_subdirectory(net)
add_subdirectory(notevil)
add_subdirectory(rosinternals)
add_subdirectory(sysutils)
add_subdirectory(vcdcontroltool)
