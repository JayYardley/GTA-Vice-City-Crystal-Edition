# Rev0 calibration renderer bridge

Source-only continuation of the native primitive qualification (50725a1).
ce_neo_ui_draw now connects the existing CE_UI command interface to the
scoped immediate-mode primitive module. The real retail font, HUD and
camera bindings are still absent. No binary changes or hook installation.

- Uses the confirmed output raster and live depth/rhw supplied by the owner;
  rejects a stale/mismatched calibration profile before touching native state.
- Batches adjacent line/fill commands, restoring the seven saved states before
  any text/HUD callback and on every exit, including early producer failure.
- Latches failures despite the original CE_UI void draw callbacks, preventing
  subsequent native work in that draw. Dirty/unknown restoration blocks
  subsequent draws. No automatic stale-context restoration or reset.
- Missing authentic HUD artwork is distinct from a failed or dirty backend.
  Missing art may display guides and the existing missing-art status; a
  failed callback is not silently treated as an absent texture.
- Rejects reentrancy. The persistent CE_NeoUI is caller-owned, 60 bytes on
  i386; temporary command and vertex structures are stack-only. No heap,
  second framebuffer, texture load or work while the UI is closed.
- Guide colors are provisional opaque/translucent ARGB values, not artwork.
  The font/HUD callbacks must synchronously restore every native state they
  touch. The backend ops must outlive unresolved dirty state. The eventual
  owner must stop consuming input on rendering failure and have a verified
  recovery path; this module does not establish that lifecycle.

## Verification
Local copies with matching type declarations, the existing primitive
implementation and a mock CE_UI command producer:
    cc -std=c99 -O2 -Wall -Wextra -Werror neo_primitive_rev0.c neo_ui_rev0.c test_neo_ui_rev0.c -o test
    ./test
PASS: batched primitives, restored text/HUD boundary, early exit, fault
propagation, reentry, dirty quarantine. Freestanding i386 -Os without
unwind tables: 1053 bytes text/rodata, zero data/BSS. Not final payload size,
Xbox memory measurement or actual GPU execution. The full repository
integration, real native state return semantics, font and camera lifetime,
Settings row registration, INI parsing/writeback and console tests remain
outstanding. R01/R02 and original save/assets untouched.
