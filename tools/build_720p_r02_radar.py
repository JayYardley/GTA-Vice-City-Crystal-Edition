#!/usr/bin/env python3
"""Experimental R02 radar geometry candidate, clean retail Rev0 input only."""
import argparse
import struct
import zlib
from pathlib import Path
from build_720p_r01 import build as build_r01, verify_sections, digest, need, u32

BASE, TABLE, N = 0x10000, 0xF00, 32
RAW, VA, ENTRY = 0x2ED000, 0x5D4000, 0xF0
SITES = (0xA0C00, 0x11B341, 0x11B496, 0x11E8E0)
EXPECTED = bytes.fromhex("f30f59057c3d2b00")
HELPER = bytes.fromhex(
    "9c813d0c092c00000500007516813d08092c00d0020000750a"
    "f30f5905783a2b009dc3f30f59057c3d2b009dc3"
)

def build(original):
    r01 = build_r01(original)
    need(len(r01) == 3072000 and zlib.crc32(r01) == 0xEFEAA4EF, "R01 identity")
    b = bytearray(r01)
    need(u32(b, 0x11C) == N and u32(b, 0x120) == BASE+TABLE, "section table")
    verify_sections(b, TABLE, N)
    p = TABLE+(N-1)*56
    need(tuple(u32(b, p+x) for x in (4,8,12,16)) == (VA,0x1000,RAW,227),
         "R01 payload layout")
    need(len(HELPER) == 45 and ENTRY >= 227 and ENTRY+len(HELPER) <= 0x1000,
         "helper bounds")
    need(not any(b[RAW+227:]), "R01 payload padding not empty")
    for a,v in ((0x2B3D7C,0x42BC0000),(0x2B3A78,0x42AA0000)):
        need(u32(b, a-0x28DF00+0x28A000) == v, "radar constant mismatch")
    allowed = [(TABLE+36,TABLE+56),(p+16,p+20),(p+36,p+56),
               (RAW+ENTRY,RAW+ENTRY+len(HELPER))]
    for site in SITES:
        o = site-BASE
        need(b[o:o+8] == EXPECTED, f"radar hook mismatch {site:08X}")
        b[o:o+8] = b"\xE8"+struct.pack("<i",VA+ENTRY-site-5)+b"\x90"*3
        need(site+5+struct.unpack_from("<i",b,o+1)[0] == VA+ENTRY, "call target")
        allowed.append((o,o+8))
    b[RAW+ENTRY:RAW+ENTRY+len(HELPER)] = HELPER
    struct.pack_into("<I",b,p+16,ENTRY+len(HELPER))
    raw,size = struct.unpack_from("<2I",b,TABLE+12)
    b[TABLE+36:TABLE+56] = digest(b[raw:raw+size])
    b[p+36:p+56] = digest(b[RAW:RAW+ENTRY+len(HELPER)])
    cursor = 0
    for start,end in sorted(allowed):
        need(cursor <= start and b[cursor:start] == r01[cursor:start],
             "unexpected changed bytes")
        cursor = end
    need(b[cursor:] == r01[cursor:], "unexpected tail change")
    verify_sections(b,TABLE,N)
    need(zlib.crc32(b) == 0x3F4D9A07, "R02 output checksum")
    return bytes(b)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("output",type=Path)
    a = p.parse_args()
    b = build(a.source.read_bytes())
    with a.output.open("xb") as f:
        f.write(b)
    print(f"R02: {len(b)} bytes, CRC32 {zlib.crc32(b):08X}; 32 section digests verified")

if __name__ == "__main__":
    main()
