# Rev0 animation cursor: authored label to native keyframe

Continuation of 3b1dfb9. Retail static evidence and a diagnostic host
fixture only. No active selection binding or retail patch.

## Native evidence

Re-read the original 3,067,904-byte XBE, CRC32 83A9CDC8, via the repository
connection. Disassembled the exact relevant bytes with GNU objdump
(i386). All addresses below are VAs.

- 0x1AF320 indexes the animation SList at resource+8; 0x1AF330 and
  0x1B1580 walk 60-byte records.
- 0x1B1540 reads an animation index from the incoming command+4,
  retrieves the animation, reads a label ordinal from command+8 and
  obtains its native 16-byte record via 0x1B1460.
- 0x1B1557 reads that label record's +8 payload. 0x1B1563 calls
  0x1B03C0 with animation record+4, record+0x20 and that payload.
  The caller ORs flag 2 into record+0.
- 0x1B03D8 computes the target keyframe address as list base + index*8.
  0x1B03DB reads animation+0x10 (record+0x14); the seek calls 0x1B01D0
  and/or 0x1B0240 to reset and advance the cursor. This is not simply
  a write of the ordinal to a menu selection variable.
- 0x1B01D0 initializes the current pointer to null and the next and
  final pointers to the first and last elements of the keyframe list.
  0x1B0240 advances by eight bytes; current, next and final pointers
  are at animation+0x10/+0x14/+0x18. At the final frame the next is null.
  Animation+8 is updated from the first DWORD of the keyframe (time).
- Native 0x1B04C0 reads current; 0x1B04E0 reads next. Both subtract
  the keyframe list base and arithmetic-shift right by 3, or return
  -1 if the corresponding pointer is null.

Therefore the type-2 payload is usable as a keyframe index in the
label-seek path, but only for the command's target animation. The
39–44 labels are NOT sufficient to identify the target animation,
visibility, stable focus, terminal option or native navigation order.

Independently re-inflated and CRC-verified the original R3_Menu.anm
(579,160 bytes, DD278B55). The post-label-table data at offset 0x11C8
begins with DWORD 0x3AF80 followed by RW chunk type 0x1A5, length
0x3AF80, version 0x1003FFFF. This is an additional authored resource
decoding lead, not a verified animation map.

## Read-only candidate sampler

The new ce_rev0_cursor_sample checks the current resource and settled
Display page, the qualified label-table identities, the animation
list stride 60 and keyframe-list stride 8. It bounds candidate indices
and address arithmetic, verifies current/next/final pointer consistency
and re-reads captured fields and backing storage before returning.
It rejects an unstarted cursor rather than treating null as focus.
Raw flags and time bits are returned for comparison, not interpreted as
proof of settled focus. Next == ~0u means no next keyframe, NOT a
terminal selectable menu item. The caller must own the same-thread
resource lifetime and supply a safe reader. The sampler does not
discover or validate the generation independently, does not guarantee
atomicity on concurrent mutation, and must not be used on stale pointers.

Use for bounded diagnostic snapshots after Display entry and after
native Up/Down (settled and transitional). Identify the target animation
from the authored command stream and compare against visible highlight
and native button transitions before mapping any CE_NeoEntryProof.
Do not scan all animations every render frame or install a hook here.
No heap, extra draw calls, render target, save/INI/EEPROM change.

## Verification

    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror neo_cursor_rev0.c test_neo_cursor_rev0.c -o test_cursor
    ./test_cursor

Observed PASS on local copies with matching prior header declarations:
40 individual read failures, 40 one-bit single-read mismatches,
candidate bounds, unstarted/misaligned cursor, inconsistent next/final,
overflow, empty list and final frame. Output remains unchanged on
failure. Freestanding i386 -Os, no PIC, stack protector or unwind
tables: 1,535 bytes text/rodata, zero data/BSS, no unresolved symbols.
This is host evidence, not measured stock-console timing or RAM.

The existing audit_neo_focus_labels.py is extended with region CRCs
calculated directly from the clean Rev0 XBE. The updated Python wrapper
has not been run against a locally mounted full retail binary.

Still outstanding: authored command target and highlight geometry,
navigation wrap/sound proof, native input/render hook installation,
genuine HUD art, live presentation and transactional INI persistence.
Do not produce a test XBE from this diagnostic alone.
