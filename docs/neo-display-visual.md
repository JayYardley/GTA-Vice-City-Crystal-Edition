# Rev0 Display authored moving-object pair

Continuation of 8eecb9d8. Read-only asset evidence and audit, NOT a
live highlight proof, new menu row, installed hook or playable build.

## Original resource

Decoded the actual repository neo.zip (blob
8977e265d6b2eecfbd2f260454ab58802c59272a) and inflated
neo/UserInterface/models/R3_Menu.anm (579160 bytes, CRC32 DD278B55).
Re-read 34903733.xbe (3067904 bytes, CRC32 83A9CDC8).

The root animation has 45 authored frames. Scanning the aligned stream
for 0x1B0/version 0x1003FFFF and following the time sequence from 0 to
8.799996376 found the six Display frames at the following offsets.
The nominal chunk size is NOT the full serialized span: for instance,
frame 40's 1952-byte declared size is smaller than its 2148-byte
time-inclusive span. Do not advance by a generic chunk-size formula.
The subsequent animation header is at 0x6BD98. The qualified Display
region, 0x69574..0x6BD94 exclusive, CRC32 A993A289.

| Frame | State | 0x1B0 header | Object 7 record | Object 8 record | X | Y | X scale |
|---:|---|---:|---:|---:|---:|---:|---:|
| 39 | DisplayStart | 0x69578 | 0x69790 | 0x6980C | 528.60 | -396.75 | 0.75 |
| 40 | Brightness | 0x6A6B4 | 0x6A70C | 0x6A760 | 196.60 | -159.20 | 0.99998 |
| 41 | Trails | 0x6AF18 | 0x6AF30 | 0x6AF84 | 318.45 | -205.25 | 2.99995 |
| 42 | Subtitles | 0x6B2C0 | 0x6B2D8 | 0x6B32C | 318.40 | -252.70 | 2.99995 |
| 43 | Radar | 0x6B640 | 0x6B658 | 0x6B6AC | 330.75 | -297.35 | 3.20004 |
| 44 | HUD | 0x6B9C0 | 0x6B9D8 | 0x6BA2C | 329.75 | -338.20 | 3.20004 |

The two records have identical twelve matrix float words in every
frame; all five selection frames use record flag 1, DisplayStart
uses flag 15 and Y scale 1.500015 rather than 1. The matrix-bearing
prefix is 84 bytes: flag, object index, nested 0xD/0x40/version and
1/0x34/version headers, twelve floats, trailing word zero.
The additional fields of the flag-15 records are NOT decoded here.

The synchronized moving transforms and varying width are strong
candidate highlight evidence, not proof of the rendered shapes.
The numbers are authored transforms, not pixel coordinates, actual
shape bounds, pointers or global object identifiers. No color, alpha,
draw order or visibility semantics are inferred from this matrix alone.

The DisplayStart frame also contains object indices 300..304 and
307..311 at paired X anchors around 139..141, with Y anchors near
-178/-180, -222.65/-224.65, -267.25/-269.25, -311.25/-313.25 and
-355.25/-357.25. Other paired transforms (0/1 and 4/5) occur around
Y -441/-442. This gives a candidate design-space interval to
investigate for the extra row, not a certified empty rectangle.
Do not hardcode a sixth row or map negative Y directly to the raster.

## Native boundary and next step

Clean executable regions re-read: 0x182E93+0xD0 CRC32 B8B7C2DE
(shared draw); 0x1AF330+0x1C0 CRC32 7C7CBCB5 (animation traversal);
0x1A9840+0x70 CRC32 1613198F (visibility-bit helper); 0x1AFB40+0x150
CRC32 19767298 (animation loader). As in earlier audits,
resource+0x44 is traversal context and not a persistent focus token.
The native scene-object resolution from serialized indices 7/8,
their actual geometry and render visibility still need qualification.

Next: trace the native keyframe-application and scene lookup paths;
prove live object identities, shape bounds and visibility, then compare
root-cursor samples before physical dispatch and native draw. Qualify
a free rectangle with the actual transformed native content, and only
then implement owner-scoped suppression/restoration of the original
highlight while Crystal owns focus. Keep stock menu and asset writes
disabled meanwhile.

## Reproduction and validation

    python tools/audit_neo_display_visual.py --self-test
    python tools/audit_neo_display_visual.py source/Rev0/neo.zip

Observed local PASS for six synthetic paired matrix records, 1008
individual one-bit byte mutations and six truncations. The original
archive was independently decoded and its complete CRC, six frame
CRC values, paired transforms and stream offsets read directly via
the repository connection. The Python wrapper has not been run on
a local complete retail archive. No runtime RAM/FPS measurement,
emulator or hardware test. No XBE, INI, saves, EEPROM or game assets
modified. Genuine HUD assets (issue #1) remain outstanding.
