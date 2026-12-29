"""Read-only Rev0 Neo held-state evidence audit; no patch installation."""
import argparse
import struct
import zlib
from pathlib import Path
from audit_neo_input import audit as audit_input

# VA, complete function or explicit byte range length, CRC32.
REGIONS = (
    (0x1830D0, 0x1E3, 0xE494B170),
    (0x187114, 0xFD, 0x62E2DAB2),
    (0x187211, 0x69, 0xF81F3098),
    (0x18727A, 0x96, 0x8E808AB3),
    (0x94B33, 0x45, 0xE512B34F),
    (0x2C7C8C, 4, 0x6D510020),
)

def audit(data):
    audit_input(data)
    def u(off):
        return struct.unpack_from("<I", data, off)[0]
    base, count, table = u(0x104), u(0x11C), u(0x120)
    sections = []
    for i in range(count):
        p = table - base + 56*i
        sections.append((u(p+4), u(p+12), u(p+16)))
    for va, size, expected in REGIONS:
        for start, raw, length in sections:
            if start <= va and va + size <= start + length:
                off = raw + va - start
                if off+size <= len(data) and zlib.crc32(data[off:off+size]) == expected:
                    break
                raise ValueError("Held-state region mismatch at %08X" % va)
        else:
            raise ValueError("No raw mapping for %08X" % va)
        yield va, size, expected

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("xbe", type=Path)
    args = ap.parse_args()
    for va, size, crc in audit(args.xbe.read_bytes()):
        print("%08X +%X CRC32 %08X" % (va, size, crc))
    print("PASS: Rev0 held-state evidence; no writes.")

if __name__ == "__main__":
    main()
