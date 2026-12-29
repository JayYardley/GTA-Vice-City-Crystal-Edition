#!/usr/bin/env python3
"""Build Crystal Edition R01: experimental native 720p, retail Rev0 only.
No dependencies beyond Python 3. Does not overwrite original or output.
"""
import argparse
import hashlib
import struct
import zlib
from pathlib import Path

BASE, RAW, VA, PAGE = 0x10000, 0x2ED000, 0x5D4000, 0x1000
OLD, TABLE, NAME, REF = 0x370, 0xF00, 0x1600, 0x1608
N, ENTRY = 31, 56
PAYLOAD = bytes.fromhex(
    "e8f8f7bbffa8020f848311baff834dd450bed0020000c7050c092c0000050000893508092c00"
    "c60550003d0000b004e8bac9baffc705eca852000000803fe98911baff2e8db426000000002e"
    "8d7426005959813d0c092c0000050000751f817de4000500000f857c10baff817de8d0020000"
    "0f856f10baffe95e10baff817de4800200000f855d10baff817de8e00100000f855010baffe9"
    "3f10baff8d7426008b45e4a3f4703c008b45e8a3f8703c00e95910baff2e8db42600000000"
    "8d7600c745c821100000813d0c092c00000500000f853111baffc745c811000000e92511baff"
)
HOOKS = (
    (0x17518B, VA, "e86de60100"),
    (0x1750C7, VA+0x50, "817de48002000059597515817de8e0010000750c"),
    (0x175114, VA+0xA0, "c705f4703c0080020000c705f8703c00e0010000"),
    (0x175201, VA+0xC0, "c745c821100000"),
)

def need(ok, message):
    if not ok:
        raise ValueError(message)

def u32(data, pos):
    return struct.unpack_from("<I", data, pos)[0]

def digest(data):
    return hashlib.sha1(struct.pack("<I", len(data)) + data).digest()

def verify_sections(data, table, count):
    for i in range(count):
        p = table + i*ENTRY
        flags, va, vs, raw, size = struct.unpack_from("<5I", data, p)
        need(raw >= 0x2000 and raw+size <= len(data), f"raw bounds: {i}")
        need(va >= BASE+0x2000 and va+vs <= BASE+u32(data, 0x10C),
             f"virtual bounds: {i}")
        need(digest(data[raw:raw+size]) == data[p+36:p+56],
             f"section digest mismatch: {i}")

def build(original):
    need(len(original) == RAW and original[:4] == b"XBEH"
         and zlib.crc32(original) == 0x83A9CDC8, "not clean Rev0")
    need(tuple(u32(original, x) for x in (0x104,0x108,0x10C,0x11C,0x120)) ==
         (BASE, 0x2000, 0x5C3460, N, BASE+OLD), "layout mismatch")
    need(not any(original[TABLE:REF+4]) and REF+4 <= u32(original, 0x13C)-BASE,
         "header space unavailable")
    need(len(PAYLOAD) == 227, "payload mismatch")
    verify_sections(original, OLD, N)
    b = bytearray(original)
    allowed = [(0x10C,0x110),(0x11C,0x124),(TABLE,REF+4)]
    for site, target, sig in HOOKS:
        off, expected = site-BASE, bytes.fromhex(sig)
        need(b[off:off+len(expected)] == expected, f"hook mismatch {site:08X}")
        b[off:off+len(expected)] = (
            b"\xE9" + struct.pack("<i",target-site-5) + b"\x90"*(len(expected)-5))
        need(site+5+struct.unpack_from("<i",b,off+1)[0] == target, "jump mismatch")
        allowed.append((off,off+len(expected)))
    b[TABLE:TABLE+N*ENTRY] = original[OLD:OLD+N*ENTRY]
    raw, size = struct.unpack_from("<2I",b,OLD+12)
    b[TABLE+36:TABLE+56] = digest(b[raw:raw+size])
    p = TABLE+N*ENTRY
    struct.pack_into("<9I",b,p,6,VA,PAGE,RAW,len(PAYLOAD),
                     BASE+NAME,0,BASE+REF,BASE+REF)
    b[p+36:p+56] = digest(PAYLOAD)
    b[NAME:NAME+8] = b".cr720\0\0"
    for offset,value in ((0x10C,VA+PAGE-BASE),(0x11C,N+1),(0x120,BASE+TABLE)):
        struct.pack_into("<I",b,offset,value)
    b.extend(PAYLOAD)
    b.extend(bytes(PAGE-len(PAYLOAD)))
    for start,end in zip([0]+[e for s,e in sorted(allowed)],
                         [s for s,e in sorted(allowed)]+[RAW]):
        need(b[start:end] == original[start:end], "unexpected original-byte change")
    verify_sections(b,TABLE,N+1)
    need(zlib.crc32(b)==0xEFEAA4EF, "R01 output checksum mismatch")
    return bytes(b)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    b=build(a.source.read_bytes())
    with a.output.open("xb") as f:
        f.write(b)
    print(f"R01: {len(b)} bytes, CRC32 {zlib.crc32(b):08X}; 32 section digests verified")

if __name__=="__main__":
    main()
