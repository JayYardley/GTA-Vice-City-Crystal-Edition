"""Read-only Rev0 Neo camera and font ABI qualification."""
import argparse
import struct
import zlib
from pathlib import Path

REGIONS = (
    (0x8DD60, 0x100, 0x1F3B7F55),
    (0x182762, 0x32, 0xA4876CD7),
    (0x182CE0, 0x90, 0x1181059F),
    (0x183317, 0xD4, 0xA273F72E),
    (0x1A5300, 0xA0, 0x00FB82FC),
    (0x102F50, 0x31, 0xCBAC3C56),
    (0x1CE470, 0x20, 0x7D2CCDB4),
    (0x113107, 0x70, 0x50BE50EC),
    (0x113350, 0x85, 0x78926E80),
    (0x18014B, 0x8F, 0xE12D2235),
    (0x180320, 0x41, 0x2C112CFB),
    (0x1A7370, 0x29, 0xE69FBB9E),
    (0x1A75A0, 0x25, 0x9389B072),
    (0x1A76A0, 0x40, 0x946BE04B),
    (0x1A8A80, 0x80, 0xF259D6DA),
    (0x182F40, 0x16, 0xFC1909E0),
    (0x1CE490, 0x50, 0xE38E4914),
    (0x1CE4E0, 0x50, 0xE6DFB361),
)
CALLS = (
    (0x182768, 0x1A5DE0), (0x183324, 0x1A5300),
    (0x182D2D, 0x183317), (0x102F50, 0x1CE470),
    (0x102F5B, 0x1CE480), (0x11312D, 0x18014B),
    (0x113147, 0x18014B), (0x1133AD, 0x180320),
    (0x1133EA, 0x180320), (0x180182, 0x1A75D0),
    (0x1801AB, 0x1A8A80), (0x1802B8, 0x1A75A0),
    (0x182F43, 0x1AF920), (0x182F4A, 0x19A0D8),
)
FONTS = (
    (0x2C7A4C, 0x2B23D8, b"RWFont\0"),
    (0x2C7A50, 0x2B23C4, b"RWSFArborcrestHeavy\0"),
    (0x2C7A54, 0x2B23A8, b"d:\\neo\\userinterface\\fonts\\\0"),
)


def audit(data):
    if (len(data) != 3067904 or data[:4] != b"XBEH" or
            zlib.crc32(data) != 0x83A9CDC8):
        raise ValueError("Expected exact clean Rev0 34903733.xbe")

    def u(off):
        return struct.unpack_from("<I", data, off)[0]

    base, count, table = u(0x104), u(0x11C), u(0x120)
    sections = []
    for i in range(count):
        p = table - base + 56*i
        sections.append((u(p+4), u(p+12), u(p+16)))

    def read(va, size):
        for start, raw, length in sections:
            if start <= va and va + size <= start + length:
                off = raw + va - start
                if 0 <= off and off + size <= len(data):
                    return data[off:off+size]
        raise ValueError("Unmapped VA %08X" % va)

    for va, size, expected in REGIONS:
        if zlib.crc32(read(va, size)) != expected:
            raise ValueError("Region mismatch at %08X" % va)
    for va, target in CALLS:
        op = read(va, 5)
        if op[0] != 0xE8 or va + 5 + struct.unpack_from("<i", op, 1)[0] != target:
            raise ValueError("Call mismatch at %08X" % va)
    for slot, va, name in FONTS:
        if read(slot, 4) != struct.pack("<I", va) or read(va, len(name)) != name:
            raise ValueError("Font pointer/name mismatch at %08X" % slot)
    return len(REGIONS), len(CALLS), len(FONTS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xbe", type=Path)
    args = parser.parse_args()
    print("PASS: %d regions, %d calls, %d font pointer/name pairs; no writes." %
          audit(args.xbe.read_bytes()))


if __name__ == "__main__":
    main()
