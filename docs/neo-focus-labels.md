# Rev0 typed authored focus labels and native lookup

Continuation of 6b64450. Source-level evidence and a host fixture only.
No native focus hook, terminal-row proof, XBE or console test is claimed.

## Retail resource and binary

Independently re-read and decoded the original Rev0 archive and XBE.
R3_Menu.anm is 579,160 bytes (CRC32 DD278B55); 34903733.xbe is
3,067,904 bytes (CRC32 83A9CDC8). The label table starts with a count of
151 at ANM offset 0x20. Each serialized record is a DWORD byte length,
a terminated name, DWORD type and signed DWORD payload. The table ends
at 0x11C8. Type populations: 38 type 1, 45 type 2, 15 type 3, 53 type 6.

| Authored label | Table ordinal | Type | Payload |
| --- | ---: | ---: | ---: |
| DisplayStart | 129 | 2 | 39 |
| BrightnessSelected | 130 | 2 | 40 |
| TrailsSelected | 131 | 2 | 41 |
| SubtitlesSelected | 132 | 2 | 42 |
| RadarSelected | 133 | 2 | 43 |
| HudSelected | 134 | 2 | 44 |
| btUp | 77 | 3 | 190 |
| btDown | 74 | 3 | 187 |
| btSelect | 72 | 3 | 186 |
| btCancel | 73 | 3 | 164 |
| btVirtualDisplay | 82 | 3 | 10 |

In the clean binary, 0x1B13D0 uses resource+0xC for the runtime
label list. Calls to 0x1DC920 and 0x1DC8C0 obtain list count and
record storage. At 0x1B1404 it loads record+4 and resolves the name
through resource+0x1C and 0x1B28D0; it compares record+0 against the
requested type and calls the name comparison. At 0x1B1431 the
record stride is 16, and at 0x1B1448 the successful lookup writes
EDI (the zero-based ordinal) to the optional out pointer. The
indexed lookup at 0x1B1460 uses the same 16-byte record stride;
the native caller at 0x1B0D75 subsequently reads record+8. The
SList helpers read +0 for data, +4 for count and +0xC for element
size (0x1DC980). These paths distinguish the table ordinal from
the authored data word. Neither is automatically a live focus.

The physical dispatcher uses the registered button ordinals at
main+0x10..0x48 (see neo-input-gate.md); do not substitute the
button payloads for them. The animation traversal 0x1AF330 uses
resource+8, 60-byte entries, and tests visibility through
record+0x20 and 0x1A9840. It temporarily writes resource+0x44
during traversal and resets it to -1. That field is not a stable
focus token. The type-2 payloads are a lead for tracing the
actual animation state and transitions, NOT proof that the last
authored label is the terminal selectable row. No visual row
coordinates or navigation wrap policy have been inferred.

## Read-only resource guard

The new native helper validates the observed label list layout,
the six type-2 records, five registered physical/virtual button
ordinals and their distinct payloads, plus the current settled
Display page and resource pointer. It rechecks the list identities
before returning. It is intended for a qualified same-thread
resource generation boundary, not every render or poll. Keep
the caller's existing owner/top/lifetime qualification; a
generation is supplied by that caller, not discovered here.
The reader must reject invalid memory. The helper validates
selected type/data pairs, not all runtime strings or asset
identity, and does not produce a live CE_NeoEntryProof.focus.
No memory is written except to the caller-owned output on success.

## Verification

    python tools/audit_neo_focus_labels.py source/Rev0/neo.zip source/Rev0/34903733.xbe

The typed table was independently decoded from the original
archive, and all eight region CRCs calculated from the original
XBE via the repository connection. The Python wrapper has not
been run against locally mounted full retail files.

    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror neo_focus_labels_rev0.c test_neo_focus_labels_rev0.c -o test_labels
    ./test_labels

Observed PASS on local source copies with matching read callback
declaration: all 41 individual read failures and 41 mismatches,
invalid inputs and all six label mappings; unchanged output on
failure. Freestanding i386 -Os build with no PIC, unwind tables
or stack protector: 888 bytes text/rodata, zero data/BSS, no
undefined symbols. Not measured console overhead. No extra
render targets, heap, save/INI/EEPROM changes.

Next: trace the type-2 payload into the active animation cursor
and prove its settled selection and transitions; then bind the
entry row geometry, focus highlight, and same-thread input
handoff. Renderer/atlas, genuine HUD art, live presentation and
transactional INI persistence remain outstanding.
