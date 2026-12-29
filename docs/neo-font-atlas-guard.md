# Rev0 Neo atlas font dispatch and structural guard

Source-only continuation of 9d1d3f2. Clean Rev0 34903733.xbe independently
decoded from repository bytes: 3,067,904 bytes, CRC32 83A9CDC8. Addresses
are VAs. No hooks, asset replacements, save changes or binary builds.

## Newly verified native path

- The assignments at 0x1A733A and 0x1A7E4E write 0x1A5E10 and 0x1A76F0
  respectively to font+0x12C. 0x1A75A0 tail-dispatches that slot after
  conditionally setting state 9 to 2 (0x1A75AD). The raw direct-call scan
  finds the earlier 0x1802B8 and another call at 0x1A8E4B.
- The Neo text-object routine starting at 0x1A8CE0 is a better resource
  lead than the two unrelated glyph globals. It checks object+8 flags,
  manipulates transform/brush state, and at 0x1A8E4B pushes five arguments:
  in callee order, font from [object+0xC0]+4, string pointer at
  object+0xB0, float argument at +0xBC, pointer to a local two-float
  position, brush at +0xB4. The caller removes those five arguments and
  seven earlier arguments to 0x1A81D0 with ADD ESP,0x30. The function
  then calls 0x1A56C0 and restores several brush/object fields. The
  font implementation walks two-byte character units. This is not yet
  proof of an owned font/brush in R3_Menu, exact coordinate order,
  glyph coverage, text size/metric semantics or safe callback success.
- The atlas path at 0x1A76F0 pushes a 2D transform at 0x1A775E and pops
  at 0x1A7DB8. 0x1A5560 accepts depth <31 and changes 0x5AABC0; it copies
  sixteen DWORDs from the current matrix to the next slot in the pointer
  table at 0x5AAB40. It can allocate a slot. The native font caller
  ignores the push return, so full stack or failed allocation is unsafe.
  0x1A56C0 decrements the depth and clears transform cache words at
  0x5AACA0 and 0x5AACB4. Equal depth/pointer does not prove identical
  matrix contents or caches.
- 0x1A78B5 sets state 1 from the font's texture pointer at +4. The
  atlas renderer uses 0x1D4270, 0x1D4340 and 0x1D4310 to prepare,
  submit and release a shared workspace. Calls at 0x1A7884/789C/78A4
  and 0x1A7D77/7D8F/7D97 show the grouping. 0x1D4270 writes the
  vertex pointer at [0x5AB478] + 0x5AC2FC; 0x1D4310 tests that word
  and on the occupied path clears fifteen DWORDs from
  [0x5AB478] + 0x5AC2F8. It must not be called to clear someone
  else's active batch. The draw dispatcher and atlas therefore need
  state 9 and texture state 1 protection, beyond the earlier glyph
  wrapper's 6/8 restoration. Further transitive state/texture lifetime
  effects still need qualification.

## New source guard

The new neo_font_guard_rev0 module accepts only the verified atlas
dispatch, checks the owned draw has one level of transform headroom and
a non-null aligned matrix, and refuses to run with a non-idle shared
workspace. It rechecks those identities and detects mismatches after a
call. It never clears native batches, changes native matrices or calls
the renderer. These are structural checks, not proof that a pointer is
valid, that a push can allocate, or that render state was restored.
The supplied read callback must be restricted to qualified live memory;
no arbitrary native dereference is implemented. Reject unusual workspace
offsets conservatively; actual live offset remains to be sampled.

Bounded printable ASCII to terminated 16-bit conversion supports the
current Crystal English labels, up to 63 characters, without heap or
silent truncation. Other languages/encodings are not enabled by this
guard. The eventual renderer still needs the owned font/brush lifetime,
metric and independent x/y scaling, text anchor, atlas texture state
and all transform/graphics restoration. Do not install a partial
CE_NeoBackend.text callback or publish a test XBE on this evidence.

## Verification

    python tools/audit_neo_font.py source/Rev0/34903733.xbe

All eleven region CRCs and eleven direct calls independently checked
against decoded clean XBE bytes. Python audit syntax and rejection of
nonmatching data tested locally; full XBE not mounted in container.

    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror neo_font_guard_rev0.c test_neo_font_guard_rev0.c -o test_font
    ./test_font

PASS: ASCII bounds, atlas dispatch, stack headroom, idle workspace,
all ten individual read failures, stale context, unchanged output.
Freestanding i386 -Os with no PIC, stack protector or unwind tables:
618 bytes text/rodata, 0 data/BSS, no undefined symbols. A guard
snapshot is 16 bytes and the caller's optional text buffer 128 bytes.
These are source-module measurements, not final XBE RAM or FPS.
R01/R02, original assets and saves remain unchanged.
