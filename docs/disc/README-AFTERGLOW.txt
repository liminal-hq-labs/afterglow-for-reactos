Afterglow for ReactOS™
======================

Version 0.1.0 alpha 2 (based on ReactOS 0.4.16)

UNOFFICIAL. Afterglow for ReactOS is a remaster by Liminal HQ Labs, built
from the ReactOS source. It is not made, endorsed or supported by the
ReactOS project. ReactOS is a trademark of the ReactOS Project. Do not report
problems with this disc to the ReactOS project unless they also happen on
the official ReactOS.


1. What this is
---------------

This disc is the ReactOS 0.4.16 release with a series of patches that make
the boot menu, Setup and the desktop look and start the way Liminal HQ's
Afterglow theme does, from the first screen. It is experimental: anything
may change between one build and the next.

ReactOS is an open source operating system that aims to be compatible with
applications and drivers written for Windows NT. The name "ReactOS" is used
here only to say what this system is built from. ReactOS's own readme for
this release is in readme.txt on this disc.

For people who remix this disc: Setup's last page installs Wine Gecko and
WineVDM from the disc, and offers to download one that the disc lacks. A
remix that leaves one off sets the machine value
HKLM\SOFTWARE\Liminal HQ\Afterglow Setup, OfferAddons (a DWORD), to 0, in
the registry before the second stage of Setup runs. A missing add-on is then
skipped without asking. Absent or non-zero, Setup asks, as ReactOS does. This
disc does not set it.


2. Who built it
---------------

Liminal HQ Labs (Scott Morris). The project is at
https://github.com/liminal-hq-labs/afterglow-for-reactos

What this disc changes from the official ReactOS is listed in plain
language in AFTERGLOW-CHANGES.txt, next to this file.

ReactOS is the work of the ReactOS Team and its contributors, who are named
in the CREDITS file on this disc, and stays under its own copyright and
licences. Afterglow for ReactOS adds to it:

    Afterglow additions (C) 2026 Liminal HQ


3. Where to report bugs
-----------------------

Report problems with Afterglow for ReactOS in this repository's issue
tracker, not in ReactOS's JIRA:

    https://github.com/liminal-hq-labs/afterglow-for-reactos/issues

Check whether a problem also happens on the official ReactOS first. If it
does, it is a ReactOS problem and belongs with the ReactOS project.


4. Licences
-----------

ReactOS is licensed under the GNU General Public License and other
licences, module by module. Nothing in Afterglow for ReactOS changes that.
The licence texts are in the LICENSES folder at the top of this disc, and
are installed with the system in the Windows folder:

    COPYING           GNU General Public License, version 2
    COPYING.LIB       GNU Lesser General Public License, version 2.1
    COPYING3          GNU General Public License, version 3
    COPYING3.LIB      GNU Lesser General Public License, version 3
    COPYING.ARM       licence for the ARM files (BSD-style)
    CREDITS           the people who wrote ReactOS
    THIRD-PARTY.txt   third-party projects used by ReactOS (the file
                      "3rd Party Files.txt" in the ReactOS source)
    LICENSE-APACHE    Apache License, version 2.0
    LICENSE-MIT       MIT licence

The files Liminal HQ added that are not part of ReactOS (documentation,
scripts, build configuration and art) are licensed under either the Apache
License, version 2.0 or the MIT licence, at your option. Art that is part of
a ReactOS module is also under that module's licence. A change to a ReactOS
file takes that file's licence. Each file's own header says which applies.

Six programs on this disc are not part of ReactOS and are not under the GNU
General Public License: the Afterglow screen savers, AGCOLLCT.SCR, AGCRACK.SCR,
AGINK.SCR, AGLOGON.SCR (the logon screen saver), AGMAZE.SCR and AGTWILIT.SCR in the system32 folder. They are Liminal HQ's own programs,
licensed under either the Apache License,
version 2.0 or the MIT licence, at your option. Their source is at
https://github.com/liminal-hq-labs/afterglow-savers, built from commit
e4cb617b3eb8868b25a90938cc92c5f7cdbab648, and they are written in Rust. The
parts of the Rust runtime in them (core, alloc and compiler_builtins) are the
Rust project's, under the same two licences. They contain no ReactOS code.
The written offer in section 5 covers them.

Two more programs are Liminal HQ's own and are not under the GNU General Public
License. One is Afterglow Porchlight, the welcome tour ("Welcome to Afterglow"), AGPORCH.EXE
in the Program Files\Afterglow\Porchlight folder. It is licensed under either the Apache
License, version 2.0 or the MIT licence, at your option. Its source is at
https://github.com/liminal-hq-labs/afterglow-porchlight, built from commit
0ab6da2301d840755be7ce60d70b943fd74de6b1, and it is written in Rust. The parts
of the Rust runtime in it (core, alloc and compiler_builtins) are the Rust
project's, under the same two licences. It contains no ReactOS code, and the
written offer in section 5 covers it.

Another is Afterfetch, the system information command (afterfetch.exe, in the
system32 folder, with the neofetch, fastfetch, screenfetch and winfetch batch
files that run it). It is licensed under either the Apache License, version 2.0
or the MIT licence, at your option. Its source is at
https://github.com/liminal-hq-labs/afterfetch, built from commit
5cca3570b46f7c91340bed282f72652df7b17cf2, and it is written in Rust. The parts
of the Rust runtime in it (core and compiler_builtins) are the Rust project's,
under the same two licences. It contains no ReactOS code, and the written offer
in section 5 covers it.

Three files on this disc come from outside the ReactOS tree and are not
changed: Wine Gecko 2.40 (the web page engine), WineVDM (which runs 16-bit
programs) and the Droid Sans Fallback font. Each keeps its own licence: Wine
Gecko's is the Mozilla Public License with the licences of its parts, WineVDM
is under the GNU General Public License, version 2, and the font is under the
Apache License, version 2.0 with the notice that comes with it. Their source
is at https://dl.winehq.org/wine/wine-gecko/2.40/wine-mozilla-2.40-src.tar.bz2
and https://github.com/otya128/winevdm, and the written offer in section 5
covers them.


5. Corresponding source and written offer
-----------------------------------------

The complete source for this disc is the repository above: the ReactOS
0.4.16 release (tag 0.4.16-release) plus Liminal HQ's patches, on the
branch afterglow/0.4.16. The BUILD-INFO.txt that is published with each ISO
names the exact commit the ISO was built from. The repository also holds
the build scripts and the pinned toolchain image used to build it.

If you received this disc and cannot get the source from the repository,
Liminal HQ Labs will give you a copy of the corresponding source for the
programs on this disc that are under the GNU General Public License or the
GNU Lesser General Public License. Ask in the repository's issue tracker
(link in section 3), and name the disc or ISO you have. This offer is valid
for at least three years from the date you received the disc, and any
charge will be no more than the cost of physically providing the copy.

The offer also covers the source of the Afterglow screen savers, the welcome tour, Afterfetch, Wine Gecko and WineVDM, which
are at the addresses in section 4.

To build it yourself, follow the INSTALL file and the building section of
README.reactos.md in the repository.
