# Expandable native injection reserve

Status: host-side builder implemented; local synthetic structural tests
passed. An independent in-memory byte-level implementation also grew the
actual archived R02 binary twice, verified all 32 digests on each image,
and checked every existing byte outside the four permitted header fields.
The repository Python fixture tests are supplied but were not executed
against the actual fixture in the local host environment. Not a
calibration-enabled build; not emulator/hardware qualified.

Grimdoomer's [XboxImageXploder](https://github.com/grimdoomer/XboxImageXploder)
is the reference tool for adding native code/data sections. The existing
R01/R02 builder already provides a private terminal section. Grow that
section in place for now rather than adding another section-table entry
or moving the already linked payload. The XBE section digest follows the
[length-prefixed SHA-1 format](https://xboxdevwiki.net/Xbe).

| Region | Start VA | File offset | Bytes |
| --- | --- | --- | --- |
| Existing R02 page | 0x005D4000 | 0x002ED000 | 0x1000 |
| Additional injection capacity | 0x005D5000 | 0x002EE000 | 0x80000 |
| End (exclusive) | 0x00655000 | 0x0036E000 | — |

Initial capacity is 516 KiB total: 512 KiB of new capacity beyond the
existing 4 KiB page. Existing R02 helper offsets and hook targets do not
move. The new file length is 3,596,288 bytes (CRC32 1875ED29). Growing the
unchanged expanded image to 1024 KiB extra produces 4,120,576 bytes
(CRC32 B2DD2F51). These checksums apply only to the archived R02 baseline
with no further injections. All of the reserve is
file-backed, preloaded, executable and read-only (flags 6). Update image
size, section virtual/raw sizes and the affected digest only. Revalidate
all 32 section digests, original section bounds and byte preservation.
No save, certificate, EEPROM or original asset changes are needed.

## Build and grow

From the repository root, with the archived R02 binary available:

```sh
python tools/build_injection_reserve.py source/Tests/720p-R02-Radar/default.xbe reserve.xbe
python tools/build_injection_reserve.py reserve.xbe reserve-1m.xbe --reserve-kib 1024
python tools/test_injection_reserve.py
```

The option means total additional capacity beyond the first 4 KiB page,
not an incremental append amount. Capacity is page aligned, never
shrinks, and must remain the last physical and virtual section. If a
future build adds another section after this one, the builder fails
closed: plan the layout before adding it, or introduce a new append-only
bank with verified non-overlapping mappings and a new linker manifest.
Never blindly change flags or let XboxImageXploder relocate linked
addresses; verify its reported offsets, metadata and digests before use.
Keep prior reference XBE files unchanged. Only the exact R02 checksum
is accepted on first expansion; later structurally consistent reserve
derivatives are accepted for growth, not certified as correct code.

## Embedded visuals and future payloads

Screen Calibration guides (grid, corner markers, physically circular
reference, HUD-safe outline), labels, compact immutable icons and
default INI text belong inside the XBE. Prefer native line primitives
and the existing frontend text/render path to full-resolution textures.
Keep a build-time allocation/link map; allocate each module with its
actual size and alignment, verify non-overlap and update the section
digest whenever bytes are injected. Do not mark the whole reserved code
section writable; mutable config/controller state needs separate
qualified writable storage. No new textures/framebuffers just to draw
the guides. Avoid hard-wired arbitrary per-feature subdivisions.

The entire reserve is preloaded, so an additional 512 KiB may cost
approximately 512 KiB of RAM as well as file size. It is not infinite
runtime memory; the original 64 MB Xbox remains the target. Measure
free RAM, frame milliseconds and streaming pressure; consider a later
compact release or qualified non-preloaded resource section only if
needed. The development reserve is not evidence of stock hardware
compatibility. The conservative address ceiling is an overflow/size
guard, not an indication of available memory.

This change does not add the Neo menu entry, render adapter, persistence
hook or calibration visuals to the executable. The R02 candidate
remains experimental and is not the universal video-mode implementation.
