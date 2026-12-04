# Installs the Afterglow visual style, a prebuilt resource-only DLL made by liminal-hq/afterglow-themes (desktop/style/render.py).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

# Not built here: afterglow.msstyles is rendered by scripts/sync-art.py from the pinned afterglow-themes commit and committed (ART-18).
# It lands where the other styles do, in the Resources\Themes folder, so the Appearance page and unattend.inf name it the same way.
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/afterglow.msstyles DESTINATION reactos/Resources/Themes/Afterglow FOR all)
