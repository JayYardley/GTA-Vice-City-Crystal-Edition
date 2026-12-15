# Rev0 native Display event remap
Source integration, not an installed XBE patch.

The full retail Rev0 XBE was independently decoded again (3,067,904 bytes,
CRC32 83A9CDC8). At 0x184AA5 the dispatcher retrieves the main object,
moves EAX to ESI at 0x184AAA, then CALLs 0x18557D at 0x184AAC
(the three-state radar handler). At 0x184ABE it retrieves the main
object, moves EAX to EDX at 0x184AC3, and CALLs 0x1855A1 at 0x184AC5
(the two-state HUD handler). Both jump to 0x184EB3, which copies EBX
to EAX and jumps to the epilogue at 0x184EC3 (POP EDI, ESI, EBX, RET).
The original dispatcher return does not use the handler's return EAX.
A raw executable-section E8 displacement scan found exactly one direct
candidate call to each handler, at the two verified sites. This is not
a complete decoded indirect call graph.

The native selection refresh in 0x1855A1 uses main+0x110; the radar
handler reads main+0x108. Do not replace the two-state HUD value with a
three-state radar object or swap global object pointers. The new
assembly targets preserve stock behaviour in policy 0, adapt ESI to
EDX and tail-jump to the original HUD handler only in policy 1 on the
main Display page, and consume both legacy actions when the binding
is uncertain or when the Crystal Config command owns the row. Other
objects retain native behaviour. The gates preserve EFLAGS up to the
original handler entry; the two handlers retain their native effects.
The blocked path changes no registers or game data. The wrapper adds
76 bytes of i386 text and one 4-byte writable policy word, excluding
alignment, call-site changes and future integration.

The word is deliberately independent from the Crystal session owner.
Before beginning a remap, publish blocked policy 2. Only a same-thread
qualified native binding may publish policy 1 when the actual settled
frame 43, visual label, relocated native HUD selection object and action
scope all agree. Frame 44 and uncertain focus remain blocked. Clear the
policy to zero only after the stock presentation and dispatch have been
restored together. In particular a missing CE_NeoDisplayRouteProof
alone does not establish that the stock visuals have been restored.
Never set policy 1 from an authored frame or screenshot alone.
No new hooks are installed by this commit; the existing route still
needs the live visual binding and the same-thread policy publisher.
The Select handoff and release barriers remain in the five-slot route.

## Reproduce

    python tools/audit_neo_hud_radar.py source/Rev0/34903733.xbe

The new exact dispatcher bytes and common return bytes were read from
the original XBE, including the two native call targets. The Python
audit wrapper has not been executed locally against a full retail XBE.

    cd tools/native
    as --32 neo_display_event_rev0.S -o gate.o
    as --32 test_neo_display_event_rev0.S -o test.o
    ld -m elf_i386 --section-start=.stub_radar=0x18557d --section-start=.stub_hud=0x1855a1 --section-start=.main_object=0x5a4b68 -o test_event gate.o test.o
    ./test_event

Assembly and linking passed locally; object disassembly checked.
Execution returned Exec format error in the current container, so the
14-case synthetic fixture has NOT passed runtime qualification. Run on
a Linux host supporting i386 ELF execution or an appropriate emulator.
No retail emulation, hardware test or measured performance is claimed.

Next: qualify the label/value-object binding and visibility restoration
for the two existing positions, connect the policy publisher and route,
then establish a safe Radar Mode persistence backend. Retain the
right-aligned radar value and all future root categories. Do not invent
INI keys before the user supplies the template. No original game files,
saves, EEPROM or title preferences were changed.

## Connected route policy lifecycle

The five-slot route now owns publication of the independent assembly
policy word. Bind the actual three gate words (physical owner/actions and
native Display event policy) once. The native visual adapter must call
prepare before mutation, commit only after the complete live remap is
proved, restore_begin before undoing any binding, and restore_finish only
after all original labels, value objects and dispatch are restored.
No frontend callback may be pumped during either transaction.

The route retains the committed remap lifetime, resource, generation,
layout and output identity. A mismatched or absent proof blocks the
legacy handlers; only the same qualified live frame 43 can authorize
policy 1. Frame 44, transitions, Crystal ownership and incomplete
restoration use policy 2. Stock events are enabled only by explicit
restoration completion. Proof loss at the beginning of a physical poll
now suppresses the remaining main-object events in that poll too.
No new XBE addresses, full retail re-audit, heap allocation or framebuffer
are needed. Keep the clean Rev0 reference immutable; reuse recorded
verification and retain expected-byte/identity guards when building.

The extended host fixture exercises the actual route with synthetic
session and gate words. It is not evidence that the native label/value
adapter exists or that the patched XBE runs. Native visual binding,
hook installation, radar persistence and hardware qualification remain
outstanding. This change has not modified the retail XBE or saves.

Host qualification: PASS with `cc -std=c99 -O2 -Wall -Wextra -Werror`
on byte-identical local copies of the committed route C/header and test
fixture, with a minimal host-only session declaration shim. All fixture
assertions passed. This was not a full build against retail headers or
native hardware. The three source blob IDs were matched to the tested
local copies; the original XBE was not fetched or re-audited.
