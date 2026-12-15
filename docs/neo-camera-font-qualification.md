# Rev0 Neo camera capture and native font qualification

Source-only, following 61ad481. Independently decoded the clean 3,067,904-byte
Rev0 34903733.xbe, verified CRC32 83A9CDC8, mapped the sections, and inspected
retail instructions. No new XBE, game assets, save or EEPROM writes.

## Camera evidence

- The game camera is stored at 0x3C70E8 during creation (0x8DD60 region).
  The call at 0x8DD8E leads to 0x182762, which passes that camera into
  0x1A5DE0 at 0x182768, in the 2D subsystem initialization.
- Neo resource preparation calls 0x183317 at 0x182D2D. At 0x18331E it
  pushes [0x3C70E8] and calls 0x1A5300 at 0x183324, then sets the
  full output rectangle from 0x2C0908/0x2C090C.
- 0x1A5300 reads camera+0x60 (raster), then raster+0x0C/+0x10
  (width/height), storing float dimensions at 0x5AABCC/0x5AABD0.
  It stores the accepted camera at 0x5AACD4 and clears that word on
  its failure path. It also changes camera callback/2D state; do not
  call it per Crystal frame or replace its camera.
- Existing retail cache function at 0x102F50 calls the screen depth
  getter 0x1CE470, stores the result at 0x38A584, calls 0x1CE480 for a
  second depth at 0x38A580, and computes 1.0f / camera+0x80 from
  [0x3C70E8], storing it at 0x38A57C. 0x1CE470 loads the float at
  0x5AC2D8 and 0x1CE480 loads 0x5AC2DC. This and the previously
  verified vertex helper support fresh near-depth and reciprocal-W
  capture, not fixed values or reliance on cached values.

The new neo_camera_rev0 module captures raster/depth/rhw for the existing
neo_ui_rev0 bridge. The proof must come from a qualified live main-object
draw and the native top lookup on the same render thread. It checks main
object, vtable, resource, active byte, engine/dispatch presence, equality
of game and 2D cameras, raster/active-output agreement and finite depth/rhw.
Camera and resource identities are rechecked before returning. Failed
capture leaves output unchanged. No camera writes, allocation, extra
framebuffer, or state change; invoke only during an owned overlay draw.

The native i386 memory reader does NOT make arbitrary pointers safe:
nonzero/aligned pointers and equality alone cannot establish lifetime or
memory accessibility. The native owner, current RenderWare update context,
and hook interval must be qualified before invoking the native reader.
A failed or mismatched capture should skip Crystal drawing/input safely.
The shared render candidate before cleanup at 0x182F4A remains uninstalled.

## Native font evidence and remaining text blocker

The earlier text helper is not a generic Neo string-draw function:
0x180320 receives a single 16-bit glyph in AX and an object in ECX, plus
two stack floats. It creates a terminated 16-bit glyph buffer and calls
0x18020D at 0x18035A. The latter uses the font metric and object scale,
including a width-minus-margin calculation. Do not feed a C string into
0x180320, assume left alignment or borrow its object as a generic font.

Retail callers at 0x11312D/0x113147 initialize objects at 0x2CA388 and
0x2CA394 using 0x18014B. Names come from:
- [0x2C7A4C] -> 0x2B23D8, RWFont
- [0x2C7A50] -> 0x2B23C4, RWSFArborcrestHeavy
- [0x2C7A54] -> 0x2B23A8, d:\neo\userinterface\fonts\

The original asset names match the verified Neo font atlas/met files.
However these objects belong to a different retail text call chain;
their availability in the main menu is not proved. 0x1133AD/0x1133EA
use 0x180320 after changing object brush color. The native initializer
0x18014B first cleans the object (0x18011B), performs named lookup,
calls 0x1A75D0 to mutate the selected font's scale, and allocates a
brush at 0x1A8A80. Do not run it on the game's globals or recreate a
brush every frame. 0x1A76A0 walks a resource list at 0x5AAAD0 and
returns a named object, but is not proof of a stable owned reference.
0x1A75A0 dispatches through font+0x12C and can change state 9.
Qualify the actual Neo resource/brush lifetime, text encoding, metrics,
coordinate order, scale/color ownership, and every touched render state
before enabling a real CE_NeoBackend.text callback. Genuine original font
assets are available; the native binding is not implemented yet.

## Reproduction and tests

    python tools/audit_neo_camera.py source/Rev0/34903733.xbe

All listed 18 guard CRCs, 14 direct calls and 3 pointer/name pairs were
derived/checked independently from the actual binary via repository reads.
The Python audit syntax and nonmatching-XBE rejection were tested locally;
the Python full-XBE invocation was not executed in the container.

    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror neo_camera_rev0.c test_neo_camera_rev0.c -o test_camera
    ./test_camera

Observed PASS: camera identity, owner/resource, raster and depth, failed
reads, stale context, unchanged output, SD/HD. Actual local compilation
and execution of the committed source contents; mock memory only, not
retail memory execution. Freestanding i386 -Os (no PIC, stack protector
or unwind tables) compiled: 942 bytes text/rodata, zero data/BSS, no
undefined symbols. Sample structure 16 bytes; not a persistent RAM
allocation or measured Xbox FPS. The native raw pointer reader itself
has not run on hardware. R01/R02 and original saves/assets unchanged.
