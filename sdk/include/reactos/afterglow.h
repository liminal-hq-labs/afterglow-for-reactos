/*
 * PROJECT:     Afterglow for ReactOS
 * LICENSE:     GPL-2.0-or-later (see COPYING in the top level directory)
 * PURPOSE:     The Afterglow copyright line, shown after ReactOS's own
 * COPYRIGHT:   Copyright 2026 Liminal HQ, Scott Morris
 *
 * ReactOS's own copyright text is never removed or edited. This line is
 * added after it, where a user would otherwise see only ReactOS's.
 *
 * The holder and the year are set here, once. The string in
 * dll/cpl/sysdm/sysdm.rc (IDS_DEVS, resource scripts do not take these
 * macros) and the Afterglow art banners carry the same wording and are
 * changed by hand together with this file.
 */

#ifndef _AFTERGLOW_H
#define _AFTERGLOW_H

/* Fixed on purpose: not ReactOS's COPYRIGHT_YEAR, which moves with each release */
#define AFTERGLOW_COPYRIGHT_YEAR    "2026"
#define AFTERGLOW_COPYRIGHT_HOLDER  "Liminal HQ"

/* Console text: ASCII, because the OEM code pages have no copyright sign */
#define AFTERGLOW_STR_COPYRIGHT_A \
    "Afterglow additions (C) " AFTERGLOW_COPYRIGHT_YEAR " " AFTERGLOW_COPYRIGHT_HOLDER

/* Lists that are read as UTF-8 (the About box's Authors list) */
#define AFTERGLOW_STR_COPYRIGHT_U8 \
    "Afterglow additions \xC2\xA9 " AFTERGLOW_COPYRIGHT_YEAR " " AFTERGLOW_COPYRIGHT_HOLDER

#endif /* _AFTERGLOW_H */
