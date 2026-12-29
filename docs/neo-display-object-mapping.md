# Rev0 Display scene-object mapping

> **Updated integration target (2026-12-16):** [Display slot reuse and HUD/radar policy](neo-display-slot-reuse.md) removes the requirement to prove a sixth empty rectangle. Retain these diagnostics for validating the two existing slot presentations and their highlight; do not continue extra-row-specific investigation unless separately needed.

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

## Follow-up: early retail draw gates and parent transform

Re-read the complete original XBE (3067904 bytes, CRC32 83A9CDC8).
The draw dispatcher at 0x1A97A0 uses the exact DWORD object type and
dispatches types 1, 2, 3 and 4 respectively to 0x1A9EE0, 0x1AD930,
0x1AD170 and 0x1A8CE0. The parent scene at 0x1A9EE0 skips its draw
traversal when object+8 bit 2 (mask 4) is clear; it dispatches children
at 0x1AA057. The type-2 shape and type-3 branches also test mask 4.
Type 4 requires (flags & 0x01000004) == 4. The setter at 0x1A9820
sets mask 4 only when its second argument equals 1; otherwise clears
it. The getter at 0x1A9840 masks the same bit. Animation publication
calls the setter at 0x1B347F. This establishes an early draw gate,
not a complete pixel-visibility predicate. Mask 2 instead concerns
matrix invalidation. Unknown object types remain unknown.

The existing resolver now requires root type 1, captures the root
flags and all 16 local matrix words, checks their stability alongside
the pair, and reports per-object UNKNOWN, BLOCKED or OPEN gate
eligibility. OPEN means only that these specific early gates pass;
it does not prove settled focus, nonzero alpha, geometry submission,
clipping, screen coordinates, or visibility through an outer scene.
The diagnostic stays read-only and is not wired into input or rendering.

The type-2 draw path also distinguishes a non-null shape+0xB8 cached
render object. At 0x1ADD41/0x1ADD49 it applies the local matrix
(shape+0x10) and retrieves a composed matrix, copying 16 words to
shape+0x50 before clearing mask 2. The alternate path at 0x1ADD69
uses that cached matrix. At 0x1ADD83 it passes the cached object's
+4 member and a transform-related value to 0x1CB7B0, followed by
the indirect call through cached object+0x48 at 0x1ADD8F. Do not
invoke that unqualified indirect call. The no-cache path iterates
shape records and is distinct; cached and uncached paths both need
bounds qualification. Next: trace that submission and brush/vertex
geometry, confirm the actual candidate types live, and establish
projected bounds using the active Neo camera before accepting a row.

Host fixture PASS: 164 individually failed reads; hidden parent,
hidden child, all four early gates, type-4 extra flag, unknown type,
wrong root type, and changed parent matrix/flags and child flags,
plus existing identity and stale cursor tests. Local C source/header
and fixture byte-for-byte CRC checked against the committed content.
Freestanding i386 -Os object: 2236 bytes text/rodata, no data/BSS;
only external reference ce_rev0_display_root_sample. Dependency
declarations matched the repository, but root sampling was mocked.
New region CRCs taken from the complete original XBE; no full local
Python audit run, emulator or Xbox test. No binary or asset changes.

## Follow-up: cached and record shape paths

Original XBE read in full again: 3,067,904 bytes, CRC32 83A9CDC8.
For type 2 only, shape+0xB8 selects the cached submission branch.
The uncached path at 0x1ADA67 loads shape+0xB0, then the DWORD at
that address, and calls 0x1DC8C0 and 0x1DC920 for the list base and
count. The former returns null for an empty list; the latter reads
list+4. At 0x1ADA8A and 0x1ADBE0, the renderer walks 12-byte records.
Record+8 is the object whose four 16-byte fields at +0, +0x18,
+0x30 and +0x48 are preserved/restored around the draw. 0x1A81D0
combines and clamps colour terms; it does not project geometry.
At 0x1ADB53, record bit 0 chooses 0x1AEB00 or 0x1ACA90 (a tail jump
to 0x1AC520), passing record+4 and record+8. Do not treat these
records or the four colour fields as vertex arrays.

0x1AC520 calls 0x1A57B0, uses the first argument's +0xC to select
existing versus generated geometry, and obtains a point storage
pointer and count through the selected object's +0/+4. The sentinel
count -1 selects the list helpers. The loop references adjacent
point data at 0x1AC651..0x1AC684; its width/offset arithmetic and
batch submission at 0x1AC6BB show that raw point extents alone are
not final pixel bounds. The second path at 0x1AEB00 has separate
conditional rendering calls. Neither path's generated geometry,
texture/alpha, clipping or full projection has yet been qualified.

For cached shapes, 0x1ADD73 calls 0x1A57B0, which reads the active
camera pointer at 0x5AACD4, camera fields and the transform-stack
entry; it computes/caches matrix data at 0x5AABE0/0x5AAC60.
0x1ADD83 calls 0x1CB7B0 with the cached object's +4 member and
the returned matrix. The latter writes/composes via 0x1CD0C0 and
calls 0x1CB620. The indirect draw at 0x1ADD8F is still unqualified.
The raw shape+0x50 matrix is a composed-cache sample, not that
camera-adjusted matrix, and can be stale (mask 2). Do not call these
native helpers or indirect callbacks from diagnostics.

Added ce_rev0_shape_backing, an optional bounded probe of a previously
qualified OPEN type-2 candidate, with duplicate reads of identity,
local/composed matrices and selected backing record or cached
frame/callback. It accepts only a valid record index, or index zero
for a cached shape. Count cap 4096, alignment and stride checks are
defensive, not claims of authored sizes. Captured pointers are not
dereferenced by the probe except for known header fields. Caller
must own the live resource, requalify root/pair around the probe on
the frontend thread and provide a safe reader. Not hooked, not an
always-on frame cost, not a focus token or a screen-space bounds proof.

Host fixture (local copies with matching repository reader/object
declarations): PASS, 162 individually failed reads, both backing
paths, selected record index, changed snapshots and malformed
headers; unchanged output on failure. Freestanding i386 -Os object:
1500 bytes text/rodata, zero data/BSS, no undefined symbols.
The audit region CRCs and call targets were read from the retail
binary; full Python wrapper not run on a mounted retail copy.
Next: capture real pair types/backing, qualify emitted geometry
and camera-adjusted projection, then owner-scoped highlight and
input integration. No XBE, saves, assets, INI or EEPROM changed.

## Follow-up: bounded raw strip submission extent

Original Rev0 XBE read in full, length 3,067,904 and CRC32 83A9CDC8.
In the uncached type-2 path with record bit 0 clear, the call to
0x1ACA90 tail-jumps to 0x1AC520. The builder writes pairs of 36-byte
vertices, first three DWORDs XYZ, packed colour at +0x18 and optional
UV at +0x1C/+0x20. The loop starts the batch count at zero, increments
by two, checks against 0xFE at the top and flushes before continuing.
At 0x1AC6BB (full batch) and 0x1ACA46 (final batch), it passes the
scratch pointer from [0x5AAA44], count and additional arguments to
0x1D4270. On success, the caller invokes 0x1D4340 with primitive
argument 4, 0x5AA540 and count, then calls 0x1D4310. Do not treat
0x5AA540 itself as the 36-byte vertex buffer. 0x1D4270 stores stride
0x24 in the backend context and invokes further processing; hence raw
XYZ at entry is NOT necessarily projected screen-space geometry.
The cached path and record-bit-0-set path remain distinct/unqualified.

Added tools/native/neo_strip_bounds_rev0.h, an optional synchronous
raw extent reader with no allocation, float arithmetic, native calls
or writes. Only the two exact call sites and bit-0-clear uncached
record are accepted, with 2..254 even vertices and exactly 254 at the
full-batch site. It checks the global scratch pointer before/after,
arithmetic range and finite XYZ. Negative zero is normalized. The
reader is only valid before scratch reuse on the owning frontend
thread; a stable pointer alone does not prove stable contents.
Caller must establish current object/record ownership and keep
the packet stable during capture. The result cannot authorize
highlight suppression, input takeover, or final row placement.

Host fixture PASS on local copies with matching mocked dependency
declarations:
    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror test_neo_strip_bounds_rev0.c -o test_strip
    ./test_strip
764 individual failed reads at maximum batch, nonfinite values,
negative coordinates, signed zero, malformed count/site/path,
address overflow and scratch pointer relocation; unchanged output
on failure. Freestanding i386 -Os wrapper object: 570 bytes text
(including object metadata counted by size), zero data/BSS and no
undefined symbols; not a measured runtime footprint. The audit
region CRCs and relative calls were checked against the repository
XBE. Full Python audit not run on a locally mounted retail copy.
No XBE, asset, EEPROM, save or INI changes. No emulator/hardware test.

Next practical milestone: trace the backend's actual projected
output, then capture the native candidate pair under the live
resource-owned draw boundary. Keep the diagnostic off by default;
do not sample a full batch every frame. No additional raw shape
probes are needed unless live evidence identifies an alternate
backing path. Complete owner-scoped highlight and native menu
input integration only after screen-space row geometry is verified.

Correction after 4e36fd6: both MOV ECX,[absolute] instructions at
0x1AC6B4 and 0x1ACA3F encode 8B 0D 44 AA 5A 00, so the scratch pointer
is 0x5AAA44, NOT 0x5AA544. The earlier source and synthetic fixtures
shared the transcription error. The index-array immediate 0x5AA540
is distinct. The native audit now checks both operands explicitly.
