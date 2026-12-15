#!/usr/bin/env python3
"""Read-only Rev0 Display moving-object evidence; not a live visibility proof."""
import argparse
import struct
import zipfile
import zlib
from pathlib import Path

ENTRY = 'neo/UserInterface/models/R3_Menu.anm'
VERSION = 0x1003FFFF
# start/end include the leading time word, not just the nominal RW chunk.
# frame, start, end, CRC, nominal size, count, object 7/8 offsets,
# flags, raw X/Y scale and X/Y translation words.
FRAMES = (
    (39, 0x69574, 0x6A6B0, 0x40CC91BE, 4024, 58, 0x69790, 0x6980C, 15, 0x3F400000, 0x3FC00080, 0x44042667, 0xC3C66000),
    (40, 0x6A6B0, 0x6AF14, 0x0CC77602, 1952, 28, 0x6A70C, 0x6A760, 1, 0x3F7FFF00, 0x3F800000, 0x4344999A, 0xC31F3333),
    (41, 0x6AF14, 0x6B2BC, 0x6192FA93, 848, 13, 0x6AF30, 0x6AF84, 1, 0x403FFF40, 0x3F800000, 0x439F399A, 0xC34D4000),
    (42, 0x6B2BC, 0x6B63C, 0xAD4A5648, 808, 12, 0x6B2D8, 0x6B32C, 1, 0x403FFF40, 0x3F800000, 0x439F3333, 0xC37CB333),
    (43, 0x6B63C, 0x6B9BC, 0x682DA725, 808, 12, 0x6B658, 0x6B6AC, 1, 0x404CCD80, 0x3F800000, 0x43A56000, 0xC394ACCD),
    (44, 0x6B9BC, 0x6BD94, 0x0C7B1E9B, 808, 12, 0x6B9D8, 0x6BA2C, 1, 0x404CCD80, 0x3F800000, 0x43A4E000, 0xC3A9199A),
)
ROWS = ('DisplayStart', 'Brightness', 'Trails', 'Subtitles', 'Radar', 'HUD')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def matrix(data, pos, end, obj, flags):
    require(0 <= pos <= end - 84 and end <= len(data), 'Truncated matrix record')
    words = struct.unpack_from('<21I', data, pos)
    require(words[:8] == (flags, obj, 0xD, 0x40, VERSION, 1, 0x34, VERSION),
            'Unexpected matrix record header')
    require(words[20] == 0, 'Unexpected trailing matrix word')
    return words[8:20]


def expected_matrix(sx, sy, x, y):
    return (sx, 0, 0, 0, sy, 0, 0, 0, 0x3F800000, x, y, 0)


def pair(data, start, end, a, b, flags, expected):
    require(start <= a < b and a + 84 <= b, 'Overlapping or out-of-frame pair')
    require(matrix(data, a, end, 7, flags) == expected, 'Object 7 transform mismatch')
    require(matrix(data, b, end, 8, flags) == expected, 'Object 8 transform mismatch')
    return struct.unpack('<12f', struct.pack('<12I', *expected))


def audit(data):
    require(len(data) == 579160 and zlib.crc32(data) == 0xDD278B55,
            'Expected exact Rev0 menu animation')
    require(struct.unpack_from('<4I', data, 0x57198) == (0x1A9, 0x12FE4, VERSION, 45),
            'Unexpected root animation header')
    require(zlib.crc32(data[0x69574:0x6BD94]) == 0xA993A289, 'Display region mismatch')
    require(struct.unpack_from('<I', data, 0x6BD98)[0] == 0x1A9, 'Next animation boundary mismatch')
    for frame, start, end, crc, size, count, a, b, flags, sx, sy, x, y in FRAMES:
        require(zlib.crc32(data[start:end]) == crc, f'Frame {frame} CRC mismatch')
        time, kind, length, version, stream, ignored, entries = struct.unpack_from('<f6I', data, start)
        require(abs(time - frame * 0.2) < 0.00001, f'Frame {frame} time mismatch')
        require((kind, length, version, stream, entries) == (0x1B0, size, VERSION, 1, count),
                f'Frame {frame} header mismatch')
        yield frame, pair(data, start, end, a, b, flags, expected_matrix(sx, sy, x, y))


def self_test():
    # Synthetic bounded fixture; not a substitute for running the retail audit.
    for row in FRAMES:
        flags, sx, sy, x, y = row[-5:]
        expected = expected_matrix(sx, sy, x, y)
        data = b''.join(struct.pack('<21I', flags, obj, 0xD, 0x40, VERSION, 1,
                                     0x34, VERSION, *expected, 0) for obj in (7, 8))
        assert len(pair(data, 0, len(data), 0, 84, flags, expected)) == 12
        for off in range(len(data)):
            broken = bytearray(data)
            broken[off] ^= 1
            try:
                pair(broken, 0, len(broken), 0, 84, flags, expected)
            except ValueError:
                pass
            else:
                raise AssertionError(f'Accepted corrupted pair byte {off}')
        try:
            pair(data, 0, len(data)-1, 0, 84, flags, expected)
        except ValueError:
            pass
        else:
            raise AssertionError('Accepted truncated pair')
    print('PASS: six synthetic pairs, 1008 corruptions, six truncations.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, nargs='?')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    if args.archive:
        with zipfile.ZipFile(args.archive) as archive:
            for frame, m in audit(archive.read(ENTRY)):
                print(f'{frame:2} {ROWS[frame-39]:12} x={m[9]:.5f} y={m[10]:.5f} sx={m[0]:.5f} sy={m[4]:.5f}')
        print('PASS: original authored matrix pair; no live visibility or screen geometry proof.')
    elif not args.self_test:
        parser.error('provide the retail neo.zip or --self-test')
