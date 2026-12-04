# Installs the Afterglow logon screen saver, a prebuilt program pinned by assets/afterglow/savers.toml.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

# Not built here: AGLOGON.SCR is built from liminal-hq-labs/afterglow-savers and committed (SHELL-21).
# scripts/check-savers.py requires this file to name it.
add_cd_file(FILE ${CMAKE_CURRENT_SOURCE_DIR}/AGLOGON.SCR DESTINATION reactos/system32 FOR all)
