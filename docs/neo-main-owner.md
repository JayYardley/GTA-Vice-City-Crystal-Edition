# Rev0 main Neo object, menu-toggle bypass and render boundary

Source-only. Original repository XBE 34903733.xbe, 3,067,904 bytes,
CRC32 83A9CDC8. No XBE or asset modification. Addresses are VAs.

## Main object identity

The lazy getter at 0x183702 returns 0x5A4B68, initializing it through
0x183AE9. Constructor stores vtable 0x2B2690 at object+0. The loader
calls the getter at 0x186F12 for R3_Menu.anm and passes the returned
object to 0x182817. The menu-opening path calls the getter at 0x8E5B8
then 0x185117. This establishes the static main-object identity, not
a unique lifetime or proof that every screen is the Settings page.

Vtable +4 = 0x184ED7 (main update), +8 = 0x182E93 (shared Neo draw),
+0xC = 0x1853B5 (separate virtual callback). Do not globally replace
the common draw/update routines. At 0x182E52 the update calls the
native top-object lookup with ECX=0x52A938, compares [EAX] with ESI,
checks object+0x60 and dispatches 0x1830D0 at 0x182E62. Existing
resource and active checks are object+4 and +0x4C. The stack helper
0x182E79 also compares the top pointer against its argument; use
the already-qualified native result, not an unsynchronized stack read.
The activation/deactivation path 0x182F64 modifies active state,
including object+0x4C and +0x4D. It is a lifecycle lead, not an
approved detour. Clear ownership on loss of top identity, deactivation,
mode transition or resource invalidation. Never write retail flags to
manufacture ownership.

## Input bypass found and source correction

Main update 0x184ED7 calls 0x94B53 at 0x184EF2 with EDI=main object,
EAX=14 and ECX=0x441058. Its nonzero-edge path checks top identity at
0x184F01, object+0x94 and another native state before setting selector
suppression and invoking vtable+0xC. This occurs BEFORE the base
update call at 0x184FD1. Native 0x94B53 checks current pad slot against
previous slot. Slot 14 is the native menu toggle used by menu opening
at 0x8E587 as well. The fourteen previously identified physical
Neo calls cannot intercept this separate branch.

New ce_rev0_neo_menu_toggle_gate is scoped to the one CALL at
0x184EF2. When the existing owner word matches main EDI and the
verified EAX/ECX arguments, it returns zero (caller tests AL), otherwise
tail-jumps to 0x94B53 unchanged. Preserves flags and other registers.
No pad writes, no global native edge hook. Do NOT install until full
owner lifetime and remaining bypasses are qualified. In particular
0x185117 performs separate work after its late poll; no claim that
this one guard isolates every native input path.

The held decoder now includes slot 14 as bit 9 (0x200), release-only.
The router preserves ten held bits while the captured Neo mask stays
nine bits. Invalid held/sample evidence now blocks active actions too.
Start is consumed while owned, not translated to a calibration action;
this provisional choice leaves Back as the cancellation route.

## Render boundary

Shared native draw 0x182E93 tests resource+active fields, sets several
render states and configures a rectangle from the two live integer
dimensions 0x2C0908/0x2C090C. It calls 0x1A5AE0, 0x1A5560, 0x1A51F0,
then 0x12F419, 0x19A0D8 and the resource draw at 0x1AF920.
It repeats 0x19A0D8, restores a state through 0x12F419 and tail-jumps
to 0x1A56C0 at 0x182F5C. This establishes a real native renderer path
and a candidate interval to investigate; it does NOT establish that
the camera/device is live after the tail or the text/line function ABI.
The common draw appears in eleven vtable slots. Restrict any future
overlay to the main object and proven owner, not all Neo screens.
Qualify text/primitive drawing and graphics-state restoration before
installing an overlay or registering a selectable row.

## Verification

Retail bytes independently decoded, length and CRC verified; the new
region CRCs, direct destinations, vtable and guard operands derived from
the original. Run tools/audit_neo_owner.py on the exact clean Rev0 XBE
to reproduce (the Python wrapper has not been executed against a local
full XBE). Host test of local copies of changed router/held implementations
with matching header declarations: PASS for all mapped inputs, slot 14,
neutral entry/exit barriers and invalid action rejection. Existing test
sources updated for the additional held bit and stale actions. The exact
updated repository test executables have not yet been run in this turn.
Freestanding i386 -Os no unwind tables: held 307 bytes, router 303 bytes,
guard 40 bytes text; no data/BSS. Assembled guard disassembly checked,
not executed or linked into a retail XBE. No measured Xbox RAM/FPS.
