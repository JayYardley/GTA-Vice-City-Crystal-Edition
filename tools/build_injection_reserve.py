#!/usr/bin/env python3
"""Grow the terminal Rev0 Crystal injection section without relocating code.
Input: qualified R02 candidate or an already expanded derivative. Never overwrites.
"""
import argparse
import hashlib
import struct
import zlib
from pathlib import Path

BASE, TABLE, COUNT, ENTRY = 0x10000, 0xF00, 32, 56
RAW, VA, PAGE, USED = 0x2ED000, 0x5D4000, 0x1000, 285
SECTION = TABLE + (COUNT - 1) * ENTRY
MIN_EXTRA = 512 * 1024
MAX_END = 0x4000000  # conservative image-address ceiling, not a RAM guarantee


def need(ok, message):
    if not ok:
        raise ValueError(message)


def u32(b, off):
    return struct.unpack_from('<I', b, off)[0]


def digest(data):
    return hashlib.sha1(struct.pack('<I', len(data)) + data).digest()


def inspect(b):
    need(len(b) >= RAW + PAGE and b[:4] == b'XBEH', 'not a supported XBE')
    need(tuple(u32(b, x) for x in (0x104, 0x108, 0x11C, 0x120)) ==
         (BASE, 0x2000, COUNT, BASE + TABLE), 'unexpected header/table')
    need(u32(b, 0x18C) == 0x5454000F, 'not primary Rev0 title ID')
    flags, va, cap, raw, stored, name, refs, head, tail = struct.unpack_from(
        '<9I', b, SECTION)
    need((flags, va, raw, name, refs, head, tail) ==
         (6, VA, RAW, BASE + 0x1600, 0, BASE + 0x1608, BASE + 0x1608),
         'unexpected terminal section metadata')
    need(b[0x1600:0x1608] == b'.cr720\0\0', 'unexpected section name')
    need(cap >= PAGE and cap % PAGE == 0 and USED <= stored <= cap and
         VA + cap <= MAX_END and len(b) == RAW + cap and
         u32(b, 0x10C) == VA + cap - BASE, 'bad terminal size or non-terminal data')
    need(not any(b[RAW + stored:]), 'undeclared nonzero tail data')
    for i in range(COUNT):
        p = TABLE + i * ENTRY
        _, a, v, r, s = struct.unpack_from('<5I', b, p)
        if i != COUNT - 1:
            need(a >= BASE + 0x2000 and a + v <= VA and
                 r >= 0x2000 and r + s <= RAW, 'original section bounds')
        need(digest(b[r:r+s]) == b[p+36:p+56], f'section {i} digest mismatch')
    if cap == PAGE:
        need(zlib.crc32(b) == 0x3F4D9A07, 'input is not exact R02')
    else:
        need(cap >= PAGE + MIN_EXTRA and stored == cap, 'unknown reserve layout')
    return cap


def grow(b, extra=MIN_EXTRA):
    old = inspect(b)
    cap = PAGE + extra
    need(extra >= MIN_EXTRA and extra % PAGE == 0 and cap >= old and
         VA + cap <= MAX_END, 'capacity must be page-aligned, non-shrinking, within limit')
    out = bytearray(b)
    out.extend(bytes(cap - old))
    # Fully back the reserve on disk. Digest covers all declared raw bytes.
    for off, val in ((0x10C, VA + cap - BASE), (SECTION + 8, cap),
                     (SECTION + 16, cap)):
        struct.pack_into('<I', out, off, val)
    out[SECTION+36:SECTION+56] = digest(out[RAW:])
    # No original code, hooks, certificate, offsets, flags or existing payload move.
    cursor = 0
    for start, end in ((0x10C, 0x110), (SECTION+8, SECTION+12),
                       (SECTION+16, SECTION+20), (SECTION+36, SECTION+56)):
        need(out[cursor:start] == b[cursor:start], 'unexpected prefix mutation')
        cursor = end
    need(out[cursor:len(b)] == b[cursor:] and not any(out[len(b):]),
         'existing payload changed or nonzero extension')
    need(inspect(out) == cap, 'output verification failed')
    return bytes(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--reserve-kib', type=int, default=512,
                        help='total extra capacity beyond original 4 KiB page; multiple of 4')
    args = parser.parse_args()
    out = grow(args.source.read_bytes(), args.reserve_kib * 1024)
    with args.output.open('xb') as f:
        f.write(out)
    print(f'Crystal reserve: {len(out)} bytes, CRC32 {zlib.crc32(out):08X}; '
          f'section VA {VA:08X}, file {RAW:08X}, capacity {inspect(out):#x}; '
          '32 section digests verified')


if __name__ == '__main__':
    main()
