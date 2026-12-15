"""Read-only Rev0 Display settings page identity audit."""
import argparse
import struct
import zlib
from pathlib import Path
from audit_neo_source import audit as audit_source

REGIONS = (
    (0x184C25, 0x62, 0x6158EBC1),
    (0x18450D, 0x73, 0x1105773A),
    (0x18534A, 0x6B, 0x944D6CC3),
    (0x18538E, 0x27, 0xECD54981),
    (0x1843AB, 0x8B, 0x0B506668),
    (0x18500E, 0x50, 0xDB9BF0C1),
    (0x183C35, 0x49, 0xC26FAA62),
)
CALLS = (
    (0x184C38, 0x183702), (0x184C3D, 0x185349),
    (0x184C4F, 0x183702), (0x184C54, 0x185367),
    (0x184C66, 0x183702), (0x184C6B, 0x18538E),
    (0x1853A5, 0x1843AB), (0x184573, 0x1832E8),
)
def audit(data):
    audit_source(data)
    def u(off):
        return struct.unpack_from("<I", data, off)[0]
    base, count, table = u(0x104), u(0x11C), u(0x120)
    sections = []
    for i in range(count):
        p = table - base + 56*i
        sections.append((u(p+4),u(p+12),u(p+16)))
    def read(va,size):
        for start,raw,length in sections:
            if start <= va and va+size <= start+length:
                off = raw+va-start
                if 0 <= off and off+size <= len(data):
                    return data[off:off+size]
        raise ValueError("Unmapped VA %08X" % va)
    for va,size,crc in REGIONS:
        if zlib.crc32(read(va,size)) != crc:
            raise ValueError("Settings region mismatch at %08X" % va)
    for va,target in CALLS:
        op = read(va,5)
        if op[0] != 0xe8 or va+5+struct.unpack_from("<i",op,1)[0] != target:
            raise ValueError("Settings call mismatch at %08X" % va)
    if read(0x185391,20) != bytes.fromhex("8d87b00600008b08898fb4060000c70006000000"):
        raise ValueError("Display page identity mismatch")
    return len(REGIONS),len(CALLS)
if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("xbe",type=Path)
    a = p.parse_args()
    regions,calls = audit(a.xbe.read_bytes())
    print("PASS: %d settings regions, %d calls; no writes." % (regions,calls))
