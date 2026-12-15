#!/usr/bin/env python3
"""Read-only Rev0 Neo keyframe/scene lookup qualification (continuation of ded9f2f).

Observed against 34903733.xbe, 3067904 bytes, CRC32 83A9CDC8.
Addresses are virtual. Names below describe observed operations, not
official symbols. This is not a live highlight proof or an installed hook.

1. 1AFB1B and 1AFB24 initialize/step a keyframe cursor through 1B01D0
   and 1B0240. The latter walks 8-byte time/payload records and calls
   1B30E0 for forward and backward processing. Do not interpret the
   cursor flags or a single animation state as render visibility.
2. 1B30E0 reads a decoded record stream via argument 1 + 8. At 1B3104
   it loads the record index at +4 and looks up an entry using the array
   at argument 2 + 0xC. 1DC980 performs base + index * stride (stride
   at array+0xC); it does not bounds-check. Bit 0 of the stream flags
   causes a 64-byte copy to the selected entry+0x10, then writes 1 to
   entry+8 and entry+0. This is an intermediate animation-state entry,
   not evidence of a live scene object's visibility. Other flags consume
   further fields; bit 5 terminates the loop. The serialized 84-byte
   record from the ANM audit is NOT this decoded in-memory layout.
3. A separate descriptor lookup 1B2570 takes resource+0x10 and uses the
   same array helper. At 1B161A, the traversal passes an index from a
   4-byte list to that lookup. It tests descriptor+8 bit 0 and passes
   descriptor+4 to 1A9EB0 with a scene context. The latter resolves an
   indexed child through object+0xB0 and distinguishes storage by bit 0
   of object+8. The setup path at 1AFAE8 similarly gets a descriptor,
   then calls 1B26D0, which conditionally resolves further children.
   These are separate lookup domains; never conflate the ANM indices,
   intermediate animation entries, descriptor indices and child indices.
4. Next: qualify the decoder's index mapping and the allocation/stride
   for both tables, establish live resource-owned identities for authored
   indices 7 and 8, and qualify transformed shape bounds and visibility.
   Do not call unchecked native helpers on untrusted indices. Preserve
   retail focus until live pre-dispatch and pre-draw samples agree.

Follow-up: the scene pointer list and animation-state mapping,
button-descriptor distinction and matrix publication are traced in
docs/neo-display-object-mapping.md. Region and call guards for those
paths are included below.

No changes to XBE, assets, INI, EEPROM or saves; no runtime sampling,
hardware/emulator test or RAM/FPS measurement. Genuine HUD assets
(issue #1) and safe sixth-row placement remain outstanding.

Usage: python tools/audit_neo_keyframe_lookup.py source/Rev0/34903733.xbe
All region CRCs, relative calls and instruction signatures below were
checked directly against the complete repository XBE in this turn.
Python wrapper is not claimed to have run on a local retail copy.
"""
import argparse
import struct
import zlib
from pathlib import Path

REGIONS = (
    (0x1DC3C0, 0x90, 0x16853A17),
    (0x1E07D0, 0x90, 0x29527BDC),
    (0x1E08D0, 0xA0, 0x9BF04A43),
    (0x1E4DE0, 0x470, 0x135845A3),
    (0x1E5250, 0x40, 0x97367C92),
    (0x1DA270, 0x1C0, 0xED42FA5A),
    (0x1D7D60, 0x20, 0xA4D574AA),
    (0x275840, 0x120, 0x9CFCE465),
    (0x275AE0, 0x90, 0x1F47DF70),
    (0x280240, 0x150, 0xB408AEAB),
    (0x1DC8C0, 0x10, 0x27160CF9),
    (0x1DC920, 0x10, 0xCC1F1770),
    (0x1A81D0, 0x330, 0xE404A3ED),
    (0x1AEB00, 0x30, 0xE828580E),
    (0x1ACA90, 0x10, 0xDED8FC57),
    (0x1AC520, 0x580, 0x68B9A5AF),
    (0x1D4270, 0xA0, 0x42AFE13F),
    (0x1D4310, 0x30, 0xF3014BBB),
    (0x1D4340, 0x110, 0x7FB97694),
    (0x1A57B0, 0x1B0, 0x8DEB9BC5),
    (0x1CB7B0, 0x30, 0x73F45288),
    (0x1CD0C0, 0xC0, 0x9E049A67),
    (0x1A97A0, 0xB0, 0xA6040055),
    (0x1A9EE0, 0x180, 0xB453E276),
    (0x1AD930, 0x470, 0xF1CCD274),
    (0x1AD170, 0x90, 0x1BA31CD4),
    (0x1A8CE0, 0x90, 0xD2C0B2B2),
    (0x1B2130, 0xA0, 0x16CAC694),
    (0x1B28E0, 0xB0, 0x682F3380),
    (0x1AA080, 0x50, 0x54A24679),
    (0x1AFC20, 0xA0, 0xFFAAF446),
    (0x1AFA20, 0x110, 0xBEFEEFD7),
    (0x1B2D60, 0x360, 0x777AF21A),
    (0x1B33E0, 0x120, 0x745E5C27),
    (0x1A9850, 0x20, 0x9F548B4A),
    (0x1B2200, 0x330, 0x2C785AE8),
    (0x1B2530, 0x1A, 0x7F2C8073),
    (0x1B2760, 0xED, 0x6BDDBA2F),
    (0x1DC810, 0xB0, 0xD4CF00D5),
    (0x1B01C0, 0x120, 0x9ABA6EB9),
    (0x1AFA90, 0xC0, 0x52045444),
    (0x1B30E0, 0x160, 0x53004DFF),
    (0x1B2570, 0x10, 0x8C53AC13),
    (0x1DC980, 0x10, 0xBCE2872A),
    (0x1B1580, 0x140, 0x56E379C5),
    (0x1B1840, 0xE0, 0x9070C8FE),
    (0x1A9EB0, 0x40, 0x43A99689),
    (0x1B26C0, 0xA0, 0x2B6E6F50),
)
CALLS = (
    (0x1D42EE, 0x1DC3C0),
    (0x1D440A, 0x1DC3C0),
    (0x1E07F5, 0x1E5270),
    (0x1E0819, 0x1D4530),
    (0x1E08F9, 0x1E5280),
    (0x1E092B, 0x1D4570),
    (0x1E4F24, 0x275840),
    (0x1E504D, 0x1D7D60),
    (0x1E520A, 0x1D41F0),
    (0x1E5235, 0x1D4210),
    (0x1DA30D, 0x275840),
    (0x1DA417, 0x275840),
    (0x1AC6BB, 0x1D4270),
    (0x1AC6D3, 0x1D4340),
    (0x1AC6DB, 0x1D4310),
    (0x1ACA46, 0x1D4270),
    (0x1ACA5E, 0x1D4340),
    (0x1ACA66, 0x1D4310),
    (0x1ADA70, 0x1DC8C0),
    (0x1ADA84, 0x1DC920),
    (0x1ADB43, 0x1A81D0),
    (0x1ADB5B, 0x1AEB00),
    (0x1ADB66, 0x1ACA90),
    (0x1ADD73, 0x1A57B0),
    (0x1ADD95, 0x1A56C0),
    (0x1CB7C3, 0x1CD0C0),
    (0x1CB7C9, 0x1CB620),
    (0x1AC533, 0x1A57B0),
    (0x1AC587, 0x1DC8C0),
    (0x1AC5A0, 0x1DC920),
    (0x1A97BE, 0x1A9EE0),
    (0x1A97D5, 0x1AD930),
    (0x1A97E2, 0x1AD170),
    (0x1A97EF, 0x1A8CE0),
    (0x1AA057, 0x1A97A0),
    (0x1B347F, 0x1A9820),
    (0x1ADD41, 0x1A55C0),
    (0x1ADD49, 0x1A5950),
    (0x1ADD69, 0x1A5650),
    (0x1ADD83, 0x1CB7B0),
    (0x1AFC49, 0x1B2150),
    (0x1B215D, 0x1DC6B0),
    (0x1B2177, 0x1AA080),
    (0x1B2184, 0x1B28E0),
    (0x1B28E7, 0x1DC6B0),
    (0x1B30D2, 0x1B2D60),
    (0x1B3416, 0x1A9850),
    (0x1B27D7, 0x1B2530),
    (0x1B27EC, 0x1DC810),
    (0x1B2823, 0x1B2290),
    (0x1AFB1B, 0x1B01D0),
    (0x1AFB24, 0x1B0240),
    (0x1B021A, 0x1B30E0),
    (0x1B0272, 0x1B30E0),
    (0x1B02B1, 0x1B30E0),
    (0x1B3110, 0x1DC980),
    (0x1AFAE8, 0x1B2570),
    (0x1AFAEF, 0x1B26D0),
    (0x1B161A, 0x1B2570),
    (0x1B1638, 0x1A9EB0),
    (0x1B1884, 0x1B2570),
    (0x1B26E6, 0x1A9EB0),
)
SIGNATURES = (
    # Scratch vertex-pointer load, distinct from the index-array immediate.
    (0x1AC6B4, bytes.fromhex('8b0d44aa5a0051')),
    (0x1ACA3F, bytes.fromhex('8b0d44aa5a0051')),
    (0x1AC6CC, bytes.fromhex('6840a55a00')),
    (0x1ACA57, bytes.fromhex('6840a55a00')),
    (0x1ACA90, bytes.fromhex('e98bfaffff')),
    (0x1ADD8F, bytes.fromhex('ff5048')),
    (0x1B2570, bytes.fromhex('8b4c24048b511089542404e900a40200')),
    (0x1DC980, bytes.fromhex('8b4c24048b410c0faf4424080301c3')),
    (0x1B3104, bytes.fromhex('8b4304508b4424208b480c51')),
    (0x1B3128, bytes.fromhex('8bf38d7d10b910000000f3a5')),
    (0x1B3138, bytes.fromhex('89450889450083c340')),
    (0x1B1621, bytes.fromhex('8a450883c408a801')),
    (0x1B162F, bytes.fromhex('8b4d048b5424285152')),
    (0x1B26D5, bytes.fromhex('f647080174778b4704')),
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def audit(data):
    require(len(data) == 3067904 and zlib.crc32(data) == 0x83A9CDC8,
            'Expected exact unmodified Rev0 XBE')
    require(data[:4] == b'XBEH', 'XBE magic mismatch')
    def u(p):
        return struct.unpack_from('<I', data, p)[0]
    base, count, table = u(0x104), u(0x11C), u(0x120)
    start = table - base
    require(0 < count <= 256 and 0 <= start <= len(data) - count * 56,
            'Invalid section table')
    sections = []
    for p in range(start, start + count * 56, 56):
        flags, va, virtual_size, raw, raw_size = struct.unpack_from('<5I', data, p)
        if flags & 4:
            require(raw <= len(data) and raw_size <= len(data) - raw,
                    'Invalid executable section range')
            sections.append((va, raw, min(virtual_size, raw_size)))

    def read(va, length):
        matches = [(raw + va - v) for v, raw, size in sections
                   if v <= va and va + length <= v + size]
        require(len(matches) == 1, f'Unmapped or ambiguous VA {va:#x}')
        p = matches[0]
        return data[p:p + length]

    for va, size, crc in REGIONS:
        require(zlib.crc32(read(va, size)) == crc, f'Region {va:#x} mismatch')
    for va, target in CALLS:
        op, delta = struct.unpack('<Bi', read(va, 5))
        require(op == 0xE8 and va + 5 + delta == target,
                f'Call {va:#x} mismatch')
    for va, expected in SIGNATURES:
        require(read(va, len(expected)) == expected, f'Instruction {va:#x} mismatch')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('xbe', type=Path)
    args = parser.parse_args()
    audit(args.xbe.read_bytes())
    print('PASS: Rev0 keyframe processing and separate scene lookup evidence.')
    print('No live object identity, bounds or visibility proof; no hook installed.')
