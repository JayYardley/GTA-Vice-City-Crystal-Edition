# Rev0 Display root candidate and native command-drain boundary

Continuation of 58675bf. Diagnostic source and static retail evidence
only. No installed hook or playable Crystal Config/calibration XBE.

## Retail findings

Re-read the original 3,067,904-byte Rev0 XBE, CRC32 83A9CDC8, and
re-inflated the original neo/UserInterface/models/R3_Menu.anm, 579,160
bytes, CRC32 DD278B55, from the repository archive.

Root animation 0 has 45 authored keyframes, with five Display selection
candidates at 40..44. Its entry command groups 387..391 each begin with
type 2 targeting the context animation (-1), followed by type 12, type 3,
type 12 and termination. The ten complete Up/Down command sequences
are captured in the new audit. In particular, the two seeks into HUD
(groups 52 and 38) omit type 1; the other eight include it.
Retail command dispatcher 0x1B1B00 maps type 1 to clearing bit 0 of the
target animation flags (0x1B1B2C), type 2 to setting bit 0 (0x1B1B49),
and type 5 to keyframe seek then setting bit 1 (0x1B1B98). The queue can
execute further entry commands, so neither a single animation flag nor
the absence of a next keyframe is a reliable visible-selection proof.
No audible effect of type 7 is claimed.

Native queue layout, all addresses virtual:
- 0x1B0DC0 initializes the queue via resource+0x20 and zeros DWORDs
  queue+0x400 and +0x404. 0x1B0D00 appends 16-byte commands, checks
  against capacity 64, and updates +0x404.
- 0x1B0EE0 tests resource flag bit 1 (mask 2) and returns zero on
  reentry; otherwise sets it and drains the queue using +0x400 as
  the read index, +0x404 as the queued count.
- 0x1B0F6B and 0x1B0FAB advance the read index; upon reaching the count,
  both indices are cleared. The routine invokes resource+0x28 for
  command dispatch, including additional queued commands. It clears
  resource flag bit 1 before returning on the normal path.
- Main/base Neo update calls 0x1B0EE0 at 0x182E23, before the physical
  Neo poll at 0x182E62. There are intervening calls and owner checks;
  do not assume that a sample at the drain return remains valid at
  physical dispatch or render. Other direct callers are 0x1AF6CA and
  0x1AF873. Do not globally detour the drain.

## Source and verification

ce_rev0_display_root_sample reuses the existing safe-reader cursor
sampler, fixes the candidate index to 0, requires 67 animations and
45 root keyframes, excludes root frames 0..39, and brackets the capture
with identical backing identities, no drain in progress and both queue
indices zero. It returns raw cursor flags/time, not a selection token.
The caller must own the resource lifetime on the frontend thread and
provide the existing qualified label proof. Never use a forged
generation or raw unchecked pointers. A zero queue cannot establish
visual highlight, row placement, or absence of later queued work.
No allocation, global storage, asset mutation or per-frame hook.

Host fixture on local source copies with matching existing declarations:

    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror neo_cursor_rev0.c neo_display_root_rev0.c test_neo_display_root_rev0.c -o test_root
    ./test_root

Observed PASS: five authored rows with both tested animation flags,
40 excluded root frames, 62 individual failed reads and 62 one-bit
single-read mismatches, busy/pending queue, wrong table sizes, invalid
queue pointer and unchanged output on rejection. The new object
compiled freestanding i386 -Os without PIC, stack protector or unwind
tables: 694 bytes text/rodata, zero data/BSS, sole external reference
ce_rev0_cursor_sample. No measured Xbox RAM or frame time.

    python tools/audit_neo_display_drain.py source/Rev0/neo.zip source/Rev0/34903733.xbe

Static values and CRCs above were read directly from the verified
repository binaries. The Python wrapper was not executed on locally
mounted complete retail assets.

Next runtime qualification: compare the root capture at the actual
owner-scoped update and draw boundaries against visible retail focus,
then qualify row rectangle and suppression of the frozen native
highlight. Revalidate before a physical Down intercept. Keep the
existing entry controller disabled until these proofs are in place.
No XBE, INI, save, EEPROM, or original menu asset was modified.
