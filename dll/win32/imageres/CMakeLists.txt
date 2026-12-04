# Afterglow for ReactOS: a new resource-only module for the icons Windows programs look for in imageres.dll.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

add_library(imageres MODULE imageres.rc)
add_dependencies(imageres psdk)
set_module_type(imageres win32dll UNICODE ENTRYPOINT 0)

add_cd_file(TARGET imageres DESTINATION reactos/system32 FOR all)
