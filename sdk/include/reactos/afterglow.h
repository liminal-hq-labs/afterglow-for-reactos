/*
 * PROJECT:     Afterglow for ReactOS
 * LICENSE:     GPL-2.0-or-later (see COPYING in the top level directory)
 * PURPOSE:     The Afterglow copyright line, shown after ReactOS's own
 * COPYRIGHT:   Copyright 2026 Liminal HQ, Scott Morris
 *
 * ReactOS's own copyright text is never removed or edited. This line is
 * added after it, where a user would otherwise see only ReactOS's.
 *
 * The holder, the year and the Afterglow version are set here, once. The string in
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

/*
 * The Afterglow version, apart from ReactOS's own. A release bump is the
 * one line AFTERGLOW_VERSION_STR. AFTERGLOW_BASE_STR is the ReactOS release
 * the patch series is built on, and moves only when the series is rebased.
 * The boot screen's bitmap and the disc documents in docs/disc/ carry the
 * version in their own text and are changed by hand with this file.
 */
#define AFTERGLOW_NAME_STR          "Afterglow for ReactOS"
#define AFTERGLOW_VERSION_STR       "0.1.0 alpha 1"
#define AFTERGLOW_BASE_STR          "0.4.16"

/* "Afterglow for ReactOS 0.1.0 alpha 1": the full name, ASCII and UTF-8 alike */
#define AFTERGLOW_STR_VERSION_A \
    AFTERGLOW_NAME_STR " " AFTERGLOW_VERSION_STR

/* Console text: names the release as unofficial and what it is built on */
#define AFTERGLOW_STR_VERSION_LONG_A \
    AFTERGLOW_STR_VERSION_A " (unofficial, based on ReactOS " AFTERGLOW_BASE_STR ")"

/* A short line for the System Properties General tab: "Afterglow 0.1.0 alpha 1" */
#define AFTERGLOW_STR_VERSION_SHORT_A \
    "Afterglow " AFTERGLOW_VERSION_STR

#endif /* _AFTERGLOW_H */
