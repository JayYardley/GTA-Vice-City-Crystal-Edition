#!/usr/bin/env python3
"""Derive P02 from the exact hardware-failed P01, without reading clean Rev0."""
import argparse
import hashlib
import struct
import zlib
from pathlib import Path

STUB_VA = 0x5D8AA0
STUB = bytes.fromhex(
    "31ff893d14405d00893da4415d00c705a0415d0010000000e9e7cdff"
    "ffff05a4415d00833da4415d0008730b8b158c7c2c00e9d8ceffff"
    "c705a0415d0005000000e9b9ceffffc705a0415d0004000000e9aaceffff"
    "c705a0415d0001000000c9e939cbffffc705a0415d0002000000c9e929cbffff"
    "c705a0415d0003000000c9e919cbffffc70508405d0001000000"
    "c705a4415d0000000000c705a0415d0011000000e9d7d1ffff")
PATCHES = (
    (0x5D589C, "31ff893d14405d00", 0x5D8AA0),
    (0x5D59A9, "8b158c7c2c00", 0x5D8ABD),
    (0x5D59C6, "0f873d010000", 0x5D8AE6),
    (0x5D59DB, "0f8428010000", 0x5D8AE6),
    (0x5D59ED, "0f8716010000", 0x5D8AE6),
    (0x5D59F4, "0f850f010000", 0x5D8AE6),
    (0x5D5C35, "0f84e4000000", 0x5D8AF5),
    (0x5D5C92, "0f8487000000", 0x5D8B05),
    (0x5D5CF9, "83ec0c68a0405d00", 0x5D8B15),
    (0x5D5D15, "c70508405d0001000000", 0x5D8B25),
)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def build(original):
    need(len(original) == 3088384 and zlib.crc32(original) == 0x5714A7B6,
         "not exact Calibration-P01")
    out = bytearray(original)
    u = lambda p: struct.unpack_from("<I", out, p)[0]
    need(out[:4] == b"XBEH" and tuple(u(p) for p in
         (0x104, 0x11C, 0x120, 0x18C)) ==
         (0x10000, 33, 0x10F00, 0x5454000F), "header identity")
    sections = [(p, *struct.unpack_from("<5I", out, p))
                for p in range(0xF00, 0xF00 + 33*56, 56)]

    def digest(s):
        p, flags, va, virtual_size, raw, size = s
        need(raw + size <= len(out), "section bounds")
        return hashlib.sha1(struct.pack("<I", size) + out[raw:raw+size]).digest()

    def check():
        for s in sections:
            need(digest(s) == out[s[0]+36:s[0]+56], "section digest")

    check()
    data, code = sections[-2:]
    need(data[1:] == (3, 0x5D4000, 4096, 3067904, 4096) and
         code[1:] == (6, 0x5D5000, 16384, 3072000, 16384), "banks")
    off = lambda va: code[4] + va - code[2]
    need(out[data[4]+0x1A0:data[4]+0x1A8] == bytes(8), "RW reserve")
    spans = []

    def patch(p, old, new):
        need(len(old) == len(new) and out[p:p+len(old)] == old,
             f"unexpected bytes at file offset {p:#x}")
        end = p + len(old)
        need(all(end <= start or p >= stop for start, stop in spans), "overlap")
        out[p:end] = new
        spans.append((p, end))

    for va, oldhex, target in PATCHES:
        old = bytes.fromhex(oldhex)
        if old[0] == 0x0F:
            new = old[:2] + struct.pack("<i", target-va-6)
        else:
            new = b"\xe9" + struct.pack("<i", target-va-5)
            new += b"\x90" * (len(old)-len(new))
        patch(off(va), old, new)
    need(len(STUB) == 168, "stub size")
    patch(off(STUB_VA), bytes(len(STUB)), STUB)
    p = code[0]+36
    patch(p, bytes(out[p:p+20]), digest(code))
    check()
    cursor = 0
    for start, end in sorted(spans):
        need(out[cursor:start] == original[cursor:start], "unexpected change")
        cursor = end
    need(out[cursor:] == original[cursor:], "unexpected tail change")
    need(zlib.crc32(out) == 0x2F8BAD5D, "unexpected P02 output")
    return bytes(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("p01", type=Path)
    parser.add_argument("output", type=Path)
    a = parser.parse_args()
    result = build(a.p01.read_bytes())
    with a.output.open("xb") as f:
        f.write(result)
    print("Calibration-P02: CRC32 2F8BAD5D; 33 section digests verified")


if __name__ == "__main__":
    main()
