# Native Display text substitution (Rev0)

Implemented, host-tested, assembled; NOT linked into an XBE or console-tested.
P01/P02 remain failed and must not be handed out again. The cause of their
invisible panel has not been established by a runtime trace.

## Actual retail data

The original R3_Menu.anm (DD278B55, 579160 bytes, from neo.zip) contains two
five-label runs: BFED_BRI, BFED_TRA, BFED_SUB, BFED_RDR, BFED_HUD. The radar/HUD
key offsets are 44820/4492F and 458F7/45A06. A four-child HUD group starts at
449C3 and a six-child Radar group at 44E79. These contain paired On/Off and
Map & Blips/Blips Only/Off authored text objects. The original American GXT
(C8FA126B, 423150 bytes) contains the matching FED_RDR, FED_HUD, FED_RDM and
FED_RDB strings. Root count 344 and the earlier authored animation's paired
300..304, 307..311 indices support candidate direct label indices 303, 304,
310, 311 and group indices 305, 306. The indices are NOT a verified live
object map; the implementation requires all 14 objects to match the exact
expected original strings, types, child count and layout before enabling
substitution. Non-English text fails closed.

## Implementation

The targeted P02 inherited stock region at 1A8E4B contains a CALL to 1A75A0,
with EBX as the text object and five cdecl arguments (font, UTF-16 string,
scale, position, brush). The new 32-bit wrapper preserves registers, flags,
and all arguments except the temporary string pointer. The retail font
renderer retains its existing transforms, colors, brush, and glyph path.
The native scene call at 182F43 (1AF920) is a prospective scope boundary;
do not install the font-call wrapper in isolation.

The C component maps the paired radar labels to HUD MODE, the HUD labels
to CRYSTAL CONFIG, draws the actual native HUD flag as the radar-slot
value, and supplies an empty string for the former HUD value. No asset
writes, heap allocations, extra framebuffer, native string buffer edits,
settings mutations, or save/INI writes. The scope is generation checked,
revalidates the complete binding, refuses nesting and clears at end.
It reports which original roles actually reached the native font call;
this is not a visible-pixel or native-focus proof.

The action binding and scope boundary must be linked atomically with the
existing five-slot route. No input takeover is authorized by this component
or by the result mask. Live slot identities, native text fit/position,
highlight alignment, focus and submenu presentation remain unverified.
No new test XBE until the complete route is implemented.

## Verification

Local GCC C99 fixture passed on mocked retail memory (both HUD values,
all 14 string replacements, out-of-scope pass-through, nested scope
rejection, generation/resource mismatch, mismatched original string,
14 missing-pointer failures, invalid HUD byte). Built 32-bit freestanding
C object and assembled wrapper: 2317 + 27 text bytes, 216 BSS bytes,
before linking/section alignment. The fixture used the matching
CE_NeoRead32 typedef; no retail runtime execution.

    cc -std=c99 -Wall -Wextra -Werror -O2 tools/native/neo_display_text_rev0.c tools/native/test_neo_display_text_rev0.c -o /tmp/ce-text-test
    /tmp/ce-text-test
    cc -m32 -std=c99 -ffreestanding -fno-pic -fno-stack-protector -Wall -Wextra -Werror -Os -c tools/native/neo_display_text_rev0.c -o /tmp/ce-text.o
    as --32 tools/native/neo_display_text_call_rev0.S -o /tmp/ce-text-call.o

The immutable Rev0 executable was not re-audited.
