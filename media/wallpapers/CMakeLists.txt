# Installs the twenty Afterglow wallpapers, prebuilt 24-bit 1024 x 768 BMPs made by liminal-hq/afterglow-themes (desktop/wallpapers/render.py).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

# Not built here: the BMPs are rendered by scripts/sync-art.py from the pinned afterglow-themes commit and committed (ART-20, ART-24).
# They go in Web\Wallpaper, the folder the Background page lists (WallPaperDir), named as a person sees them: the palette, then "Light"
# for the light mode and "Stepped" for the stepped style, so "Dusk.bmp", "Dusk Light.bmp", "Dusk Stepped.bmp" and "Dusk Light Stepped.bmp".
# The names hold spaces, so each is passed as one quoted item. The default Wallpaper value names Dusk.bmp. The stock wallpapers in
# modules/wallpapers stay out of the image (ENABLE_WALLPAPERS is OFF).
foreach(_palette Dusk Ember Aurora Graphite Indigo)
    foreach(_variant "" " Light" " Stepped" " Light Stepped")
        add_cd_file(FILE "${CMAKE_CURRENT_SOURCE_DIR}/${_palette}${_variant}.bmp" DESTINATION reactos/Web/Wallpaper FOR all)
    endforeach()
endforeach()
