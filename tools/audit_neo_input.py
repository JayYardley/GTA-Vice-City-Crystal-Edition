"""Read-only Rev0 Neo physical-input callsite audit; no XBE output."""
import argparse
import struct
import zlib
from pathlib import Path

CRC = 0x83A9CDC8
DISPATCH = 0x1832E8
SITES = (
    (0x1830FE, 4), (0x18311D, 1), (0x183131, 5),
    (0x183145, 2), (0x183159, 3), (0x1831F1, 0),
    (0x18320B, 1), (0x18321F, 2), (0x183233, 3),
    (0x183247, 4), (0x18325B, 5), (0x183279, 6),
    (0x183292, 7), (0x1832AB, 8),
)
BUTTONS = (
    (0x2B3008, "btUp"), (0x2B3000, "btDown"),
    (0x2B2FF8, "btLeft"), (0x2B2FF0, "btRight"),
    (0x2B2FE4, "btSelect"), (0x2B2FD8, "btCancel"),
    (0x2B2FD4, "btX"), (0x2B2FC8, "btLTrigger"),
    (0x2B2FBC, "btRTrigger"), (0x2B2FAC, "btVirtualMap"),
    (0x2B2F9C, "btVirtualBriefs"), (0x2B2F8C, "btVirtualStats"),
    (0x2B2F78, "btVirtualControls"), (0x2B2F68, "btVirtualAudio"),
    (0x2B2F54, "btVirtualDisplay"),
)
UNTOUCHED = (0x184573, 0x184FB9, 0x18507F)

def call(site, dest):
    return b"\xe8" + struct.pack("<i", dest - site - 5)

def audit(data):
    if len(data) != 3067904 or zlib.crc32(data) != CRC or data[:4] != b"XBEH":
        raise ValueError("Expected clean 34903733.xbe / CRC32 83A9CDC8")
    def u(off):
        return struct.unpack_from("<I", data, off)[0]
    base, count, table = u(0x104), u(0x11C), u(0x120)
    sections = []
    for i in range(count):
        p = table - base + 56*i
        sections.append((u(p+4), u(p+12), u(p+16)))
    def offset(va, n):
        for start, raw, size in sections:
            if start <= va and va + n <= start + size:
                off = raw + va - start
                if off + n <= len(data):
                    return off
        raise ValueError("No raw mapping for VA %08X" % va)
    def check(va, expected):
        off = offset(va, len(expected))
        if data[off:off+len(expected)] != expected:
            raise ValueError("Signature mismatch at VA %08X" % va)
        return off
    check(0x182E62, call(0x182E62, 0x1830D0))
    check(0x1830D0, bytes.fromhex("5657e894b5ffff803800"))
    check(DISPATCH, bytes.fromhex("558bec51518b480485c9741f8b449010"))
    check(0x183313, bytes.fromhex("c9c20400"))
    check(0x184EC7, bytes.fromhex("680e4a1800"))
    for va, name in BUTTONS:
        check(va, name.encode("ascii") + b"\x00")
    for va in UNTOUCHED:
        check(va, call(va, DISPATCH))
    return [(va, check(va, call(va, DISPATCH)), button) for va, button in SITES]

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("xbe", type=Path)
    args = ap.parse_args()
    for va, off, button in audit(args.xbe.read_bytes()):
        print("%08X file=%08X %s %s" %
              (va, off, call(va, DISPATCH).hex(), BUTTONS[button][1]))
    print("PASS: 14 physical calls; 3 other calls verified and excluded. No writes.")

if __name__ == "__main__":
    main()
