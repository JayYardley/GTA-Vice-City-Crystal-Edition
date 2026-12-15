"""Read-only guard for the Rev0 native Neo atlas font and workspace ABI."""
import argparse
import struct
import zlib
from pathlib import Path

REGIONS = (
    (0x1A75A0, 0x25, 0x9389B072),
    (0x1A5E10, 0x141, 0xCA60F2FA),
    (0x1A76F0, 0x700, 0x2EDBC933),
    (0x1A8CDC, 0x1F4, 0x11B35781),
    (0x1A733A, 0xA, 0xDB93EAFD),
    (0x1A7E4E, 0xA, 0x023F8058),
    (0x1A5560, 0x60, 0x46DF3D3C),
    (0x1A56C0, 0x30, 0x96207E70),
    (0x1D4270, 0xD0, 0x81DAC076),
    (0x1D4310, 0x30, 0xF3014BBB),
    (0x1D4340, 0xE0, 0xE6B7405D),
)
CALLS = (
    (0x1A8E4B, 0x1A75A0), (0x1A75AD, 0x1CE490),
    (0x1A775E, 0x1A5560), (0x1A78B5, 0x1CE490),
    (0x1A7884, 0x1D4270), (0x1A789C, 0x1D4340),
    (0x1A78A4, 0x1D4310), (0x1A7D77, 0x1D4270),
    (0x1A7D8F, 0x1D4340), (0x1A7D97, 0x1D4310),
    (0x1A7DB8, 0x1A56C0),
)


def audit(data):
    if len(data) != 3067904 or data[:4] != b"XBEH" or zlib.crc32(data) != 0x83A9CDC8:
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
            if start <= va and va+size <= start+length:
                off = raw + va-start
                if 0 <= off and off+size <= len(data):
                    return data[off:off+size]
        raise ValueError("Unmapped VA %08X" % va)
    for va, size, expected in REGIONS:
        if zlib.crc32(read(va, size)) != expected:
            raise ValueError("Region mismatch at %08X" % va)
    for va, target in CALLS:
        op = read(va, 5)
        if op[0] != 0xE8 or va+5+struct.unpack_from("<i", op, 1)[0] != target:
            raise ValueError("Call mismatch at %08X" % va)
    return len(REGIONS), len(CALLS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xbe", type=Path)
    args = parser.parse_args()
    print("PASS: %d regions, %d calls; no writes." % audit(args.xbe.read_bytes()))


if __name__ == "__main__":
    main()
