# Installs the Afterglow wallpaper, a prebuilt 24-bit BMP made by liminal-hq/afterglow-themes (desktop/wallpapers/render.py).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

# Not built here: Afterglow.bmp is rendered by scripts/sync-art.py from the pinned afterglow-themes commit and committed (ART-20).
# It goes in Web\Wallpaper, the folder the Background page lists (WallPaperDir) and the default Wallpaper value names. The stock
# wallpapers in modules/wallpapers stay out of the image (ENABLE_WALLPAPERS is OFF).
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/Afterglow.bmp DESTINATION reactos/Web/Wallpaper FOR all)
