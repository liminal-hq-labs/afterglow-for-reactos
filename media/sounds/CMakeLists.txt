# Modified 2026-12-04 for Afterglow for ReactOS (Liminal HQ): the Afterglow sound scheme's 16 files are installed (ART-21, SHELL-46).

add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/ReactOS_Critical_Stop.wav DESTINATION reactos/media FOR all)
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/ReactOS_Startup.wav DESTINATION reactos/media FOR all)
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/ReactOS_Notify.wav DESTINATION reactos/media FOR all)
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/ReactOS_Recycle.wav DESTINATION reactos/media FOR all)

# The Afterglow sound scheme (ART-21, SHELL-46): prebuilt WAV files from liminal-hq/afterglow-themes (desktop/sounds/render.py), rendered
# by scripts/sync-art.py and committed. They sit beside the ReactOS ones, which stay.
foreach(_sound Default Critical_Stop Exclamation Asterisk Question Menu_Command Start Minimize Maximize Open Close Recycle Startup Logon Logoff Shutdown)
    add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/Afterglow_${_sound}.wav DESTINATION reactos/media FOR all)
endforeach()
