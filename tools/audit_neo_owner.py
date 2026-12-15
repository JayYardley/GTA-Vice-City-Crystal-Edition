"""Read-only qualification of the Rev0 main Neo object and renderer."""
import argparse
import struct
import zlib
from pathlib import Path
from audit_neo_source import audit as audit_source

REGIONS = (
    (0x183702, 0x2D, 0xB814FCCA),
    (0x183AE9, 0x20, 0xC581DFCB),
    (0x2B2690, 0x28, 0x859BD315),
    (0x186F0B, 0x7B, 0xF1B2B302),
    (0x184ED7, 0x11D, 0xAE029E81),
    (0x94B53, 0x80, 0x52588D88),
    (0x182E79, 0x1A, 0x80EF7C9C),
    (0x187712, 0x1C, 0xE6B23039),
    (0x182F64, 0x4C, 0x3D22E6EF),
    (0x182E93, 0xD1, 0xB1BC3496),
    (0x185117, 0x104, 0xAC10F85D),
)
CALLS = (
    (0x183718, 0x183AE9),
    (0x186F12, 0x183702),
    (0x186F18, 0x182817),
    (0x8E5B8, 0x183702),
    (0x184EF2, 0x94B53),
    (0x184F01, 0x182E79),
    (0x184FD1, 0x182DA5),
    (0x182E52, 0x187712),
    (0x182E62, 0x1830D0),
    (0x182F1F, 0x1A5AE0),
    (0x182F24, 0x1A5560),
    (0x182F29, 0x1A51F0),
    (0x182F2F, 0x12F419),
    (0x182F3B, 0x19A0D8),
    (0x182F43, 0x1AF920),
    (0x182F4A, 0x19A0D8),
    (0x182F51, 0x12F419),
)
VTABLE = (0x183C7F, 0x184ED7, 0x182E93, 0x1853B5, 0x1844AB,
          0x18457A, 0x184466, 0x1845EB, 0x184EC7, 0x184FF4)

def audit(data):
    audit_source(data)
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
            raise ValueError("Owner region mismatch at %08X" % va)
    for va, target in CALLS:
        op = read(va, 5)
        if op[0] != 0xE8 or va + 5 + struct.unpack_from("<i", op, 1)[0] != target:
            raise ValueError("Direct call mismatch at %08X" % va)
    if struct.unpack("<10I", read(0x2B2690, 40)) != VTABLE:
        raise ValueError("Main Neo vtable mismatch")
    op = read(0x182F5C, 5)
    if op[0] != 0xE9 or 0x182F61 + struct.unpack_from("<i", op, 1)[0] != 0x1A56C0:
        raise ValueError("Render tail mismatch")
    # Original CALL setup and TEST AL / JZ are part of the guard ABI.
    if read(0x184EE8, 10) != bytes.fromhex("6a0ebe58104400588bce"):
        raise ValueError("Menu toggle input setup mismatch")
    if read(0x184EF7, 2) != bytes.fromhex("84c0"):
        raise ValueError("Menu toggle return contract mismatch")
    return len(REGIONS), len(CALLS)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xbe", type=Path)
    args = parser.parse_args()
    regions, calls = audit(args.xbe.read_bytes())
    print("PASS: %d owner regions, %d direct calls, vtable and guard ABI; no writes." % (regions, calls))

if __name__ == "__main__":
    main()
