# Rev0 Display scene-object mapping

Continuation of a0a3110. Source-level diagnostic and static retail evidence,
not a live focus token, installed hook or playable calibration XBE.

## Retail evidence

Re-read original 34903733.xbe: 3,067,904 bytes, CRC32 83A9CDC8.
Re-inflated original R3_Menu.anm from neo.zip: 579,160 bytes, CRC32 DD278B55.
The scene chunk at ANM offset 0x11CC has ID 0x1A5, declared length
0x3AF80 and version 0x1003FFFF. The word at 0x11E0 is 0x29A;
do not infer the runtime count from this word alone.

All addresses below are virtual. The previous moving pair (serialized
object indices 7 and 8) does NOT use the resource+0x10 button table:

- 0x1B2530 allocates an SList with stride 0x90 (144), stores it in
  resource+0x10. The loader 0x1B2760 advances entries by 0x90 at
  0x1B282F and calls 0x1B2290 to read three DWORDs followed by a
  variable DWORD array into descriptor+0x10. This is the button
  descriptor domain, consistent with the existing navigation audit.
- At 0x1AFC49 the animation setup calls 0x1B2150 with its inline
  context at animation record+0x20. The context stores the scene
  pointer at +0, a stride-4 pointer SList at +4, zero at +8 and a
  state SList at +0xC. For the root animation with both parent
  fields -1, 0x1AFA3C resolves the scene from resource+0x24.
- 0x1B2177 invokes 0x1AA080 with callback 0x1B2130. The traversal
  obtains the packed child base through scene+0xB0 and uses
  scene+0xB4 as the count; it walks children at stride 0x110.
  The callback appends each supplied object pointer in that order.
- 0x1B2184 calls 0x1B28E0, which allocates matching 0xA0 (160)
  byte state entries, reads the pointer-list count, and at
  0x1B2951/2953 copies each pointer into its state entry+4.
  This is the table at context+0xC indexed by 0x1B30E0, not the
  button descriptor table. The decoded keyframe builder 0x1B2D60
  reads serialized flag/index pairs, then copies the index into
  the compact record+4; 0x1B3104 reads this index.
- 0x1B3416 calls 0x1A9850 with the scene object from state+4 and
  matrix at state+0x10 when the entry and matrix are marked pending.
  The callee copies 16 DWORDs to object+0x10 and sets object+8 bit 1.
  The caller clears the pending word. Raw object matrices are
  therefore a meaningful diagnostic sample, but not final projected
  shape bounds or proof of visibility.

The extended audit checks the exact regions and relative calls on the
unmodified XBE. The original moving pair audit remains independent.

## Read-only candidate resolver

ce_rev0_display_objects resolves indices 7 and 8 against all three
live lookup domains (packed children, ordered pointers, animation
state) under the existing drained-root sampler. The caller still owns
resource lifetime and the same-thread safe reader. It checks root parent
fields, root scene identity, conservative packed layout/count/stride
and bounds, pointer agreement and stable duplicate captures.
It returns the raw object flags/type word, state pending fields and
16 matrix words. It neither infers visibility from flags nor calculates
screen coordinates. The 9..4096 count range is a defensive guard, not
a claimed retail count. No memory allocation, native calls, render hooks
or writes; output is unchanged on failure. This is for diagnostic
sampling, not an always-on per-frame path.

## Verification

    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror neo_display_objects_rev0.c test_neo_display_objects_rev0.c -o test_objects
    ./test_objects

Observed PASS on local copies with matching dependency declarations and
mocked drained-root capture: 130 individual failed reads, pointer
mismatches, incorrect layout/count/capacity, overflow, wrong parent,
changed cursor and changed matrix; unchanged output on failure.
Freestanding i386 -Os object: 1720 bytes text/rodata, 0 data/BSS, sole
external reference ce_rev0_display_root_sample. No measured Xbox RAM/FPS.
All new region CRCs and relative calls were checked against the original
repository XBE; the Python full-file wrapper has not been run on a
locally mounted full retail XBE.

Next: resolve the actual shape/brush bounds and visibility for these two
objects, validate transformed safe row geometry and owner-scoped native
highlight suppression. Then bind the entry to the actual render/input
boundaries. Do not use this diagnostic as a focus token. Real font/HUD
backend and transactional persistence remain required. No retail XBE,
assets, saves, INI or EEPROM changed.
