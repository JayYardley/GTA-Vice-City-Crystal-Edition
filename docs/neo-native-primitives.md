# Rev0 native Neo text and immediate-mode primitives

Source-only; not hooked into the game. Independently decoded the entire clean
source/Rev0/34903733.xbe (3067904 bytes, CRC32 83A9CDC8), then disassembled
selected mapped VA ranges. No game asset, XBE or save modifications.

## Native calls and ABI evidence

- 0x1CE490: render state setter, cdecl (state, 32-bit payload).
  Wrapper dispatches [0x5AC2E0] when the engine context exists, otherwise
  returns zero. 0x1CE4E0 tail-dispatches [0x5AC2E4], used with state and
  pointer to a four-byte result at 0x180252 and 0x18025D.
  Verify live engine and return semantics before binding.
- 0x1CE470: native screen-depth value returned in ST0, called four times
  in the rectangle helper at 0xF8908. Do not hardcode depth or reciprocal W.
- 0x1CE4F0: immediate line dispatch [0x5AC2E8]. Retail call 0xF6F40
  pushes 1, 0, 2, vertex pointer. 0x1CE500: immediate primitive dispatch
  [0x5AC2F0]. Retail call 0xF8A0E pushes 4, vertex pointer, 4.
  The retail 0xF8908 vertex buffer is four 28-byte records, fields
  x/y/z/rhw/packed color/u/v at offsets 0/4/8/12/16/20/24.
  The ordering is top-left, bottom-left, top-right, bottom-right.
  Reciprocal W in that path is derived from the live camera+0x80.
  That helper's camera argument is not a qualified Neo camera binding.
- 0x18020D native text helper called at 0x18035A. Uses ESI structure
  with brush at +0, font at +4 and scale at +8. Calls 0x1A5560,
  0x1A51F0, sets up screen dimensions at 0x180247 (0x1A5AE0).
  Saves/restores states 6 and 8, disables both for text. Calls
  0x1A7370 (font metric, ST0), 0x1A75A0 (font draw virtual dispatch).
  The latter reads font+0x12C and conditionally changes state 9.
  0x18014B is the associated allocation/setup path; 0x1801DA supplies
  RGBA bytes to brush routine 0x1A84E0. Do not assume a particular
  global font object or directly invoke these helpers until resource
  lifetime, text encoding, anchor/scale semantics, and state changes
  are established. No new font allocation in the frame loop.
- Native shared draw at 0x182E93 draws resource at 0x182F43; next
  native cleanup CALL is 0x182F4A, then 0x182F51 and finally transform
  stack pop at 0x182F5C. The interval before 0x182F4A is a candidate,
  not an installed hook. Must qualify main-object ownership, device
  context and graphics state at that exact point. Never globally
  replace common draw/primitive or font calls.

## Primitive scope

The new independent C module constructs the observed vertex layout and
prepares a narrowly scoped untextured alpha-blended drawing pass:
state 1 texture null; 6 and 8 depth off; 10/11 src alpha/inverse src alpha;
12 vertex alpha on; 20 no cull. The blend/alpha/cull values also occur
in the Neo setup at 0x182EAF..0x182EED. The proposed mix and callbacks
need on-device qualification; do not equate state IDs with actual GPU
output. It snapshots all seven before changing anything, restores in
reverse, attempts rollback even if a failed setter changed a state,
blocks nested passes and retains dirty bits after failed restore.
Caller must stop drawing on failure, not discard unresolved dirty state
or retry using stale camera/device context. Finite, in-raster vertices
only; guides should already be clipped by their producer. Rectangle
and line buffers are stack-only (112 and 56 bytes respectively).

Close this primitive scope before interleaving a native text call,
then reacquire verified state for subsequent primitives. A future
CE_UI binding must propagate primitive failure (current callbacks
return void) and bracket all text-touched states too. Consider grouping
draw commands in small batches once actual menu overlap and text ordering
are established. No second render target, texture, heap or per-frame
font creation. No direct hard-coded native pointer calls installed yet.

## Byte-region guards for future integration

VA / length (hex) / CRC32, independently read from original XBE:

| VA | Length | CRC32 |
|---|---:|---|
| 0xF88C0 | 180 | 8C46D616 |
| 0xF9320 | 150 | E0547C00 |
| 0xF6EA0 | C0 | D90BD638 |
| 0x18014B | 8F | E12D2235 |
| 0x18020D | D0 | FD9CF7BA |
| 0x180320 | 41 | 2C112CFB |
| 0x1A7370 | 29 | E69FBB9E |
| 0x1A75A0 | 25 | 9389B072 |
| 0x1CE490 | 50 | E38E4914 |
| 0x1CE4E0 | 50 | E6DFB361 |
| 0x1CE4F0 | 20 | CF7297DB |
| 0x182F40 | 16 | FC1909E0 |

## Verification

Host build of local copies of C source, header and test:
    cc -std=c99 -O2 -Wall -Wextra -Werror neo_primitive_rev0.c test_neo_primitive_rev0.c -o test
    ./test
Observed PASS: primitive layout, blend/state scope, capture failure,
partial setter rollback, dirty retry, bounds and nesting.
Freestanding i386 -Os compile passed (1229 bytes text/rodata, 0 data,
0 BSS, no undefined symbols; not runtime RAM or FPS measurement).

Still missing: proven Neo live camera and near-depth source, font
resource selection/ownership, full text state guard, menu entry and
runtime owner/INI integration. No hardware test requested yet.
