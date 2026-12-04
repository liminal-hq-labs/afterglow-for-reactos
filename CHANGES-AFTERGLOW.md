# Changes to ReactOS files in Afterglow for ReactOS

This is the notice of modification that GPL version 2, section 2(a), asks for. Afterglow for ReactOS is an unofficial ReactOS fork, based on the `0.4.16-release` tag. This table lists every file that ReactOS ships and that this repository changes, with what changed and the date. Files that Liminal HQ adds are not listed; they are `Apache-2.0 OR MIT` (see [docs/licences/README.md](docs/licences/README.md)). Rendered art committed over a ReactOS file is also recorded in [assets/afterglow/art-provenance.json](assets/afterglow/art-provenance.json).

Add a row in the same commit as any change to a ReactOS file.

| Path | What changed | Date |
|---|---|---|
| `ntoskrnl/inbv/resources/logo.bmp` | Replaced with Afterglow's 414 x 366 boot logo, rendered from the pinned afterglow-themes commit (BOOT-1) | 2026-12-04 |
| `ntoskrnl/inbv/logo.h` | The shutdown-screen constants `VID_SHUTDOWN_LOGO_LEFT`, `VID_SHUTDOWN_LOGO_TOP` and `VID_SHUTDOWN_MSG_TOP` now place the new logo where the boot screen does, with the message below it (BOOT-1) | 2026-12-04 |
