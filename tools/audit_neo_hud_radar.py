#!/usr/bin/env python3
"""Read-only audit of the Rev0 HUD/radar event handlers and draw gates."""
import argparse
from pathlib import Path
import struct
import zlib
from audit_neo_settings import audit as settings_audit

# Original XBE CRC32 83A9CDC8; all addresses are VAs.
REGIONS = (
    (0x184A9D, 50, 0x0C86A079),
    (0x18557D, 36, 0x984EF098),
    (0x1855A1, 54, 0xB31D824E),
    (0x1843AB, 109, 0x1E7157FF),
    (0x184263, 80, 0x55A8EB29),
    (0x2B2DD8, 48, 0xD6CFE041),
    (0x09ED50, 112, 0x90933EE9),
    (0x11B210, 144, 0xD15CEB96),
    (0x118BA2, 48, 0x9BC95E1F),
    (0x118D51, 48, 0xD4A2EA3B),
    (0x118EAD, 48, 0x63B6A396),
    (0x1190EB, 48, 0xEAE37AB1),
    (0x119328, 48, 0xA58000EB),
    (0x11959F, 48, 0xE2D182AA),
    (0x119A5E, 48, 0x84A471D1),
    (0x11A803, 48, 0xE54216CA),
)
CALLS = (
    (0x184AA5, 0x183702), (0x184AAC, 0x18557D),
    (0x184ABE, 0x183702), (0x184AC5, 0x1855A1),
    (0x185583, 0x1B04C0),
    (0x18559B, 0x2E5AC), (0x1855D1, 0x2E5AC),
)

def audit(data):
    settings_audit(data)
    def u(off):
        return struct.unpack_from("<I", data, off)[0]
    base, count, table = u(0x104), u(0x11C), u(0x120)
    sections = [(u(p+4), u(p+12), u(p+16))
                for p in range(table-base, table-base+56*count, 56)]
    def read(va, size):
        for start, raw, length in sections:
            if start <= va and va+size <= start+length:
                pos = raw+va-start
                if 0 <= pos and pos+size <= len(data):
                    return data[pos:pos+size]
        raise ValueError(f"Unmapped VA {va:08X}")
    for va, length, crc in REGIONS:
        if zlib.crc32(read(va, length)) != crc:
            raise ValueError(f"HUD/radar region mismatch at {va:08X}")
    for va, target in CALLS:
        op = read(va, 5)
        if op[0] != 0xE8 or va+5+struct.unpack_from("<i", op, 1)[0] != target:
            raise ValueError(f"HUD/radar call mismatch at {va:08X}")
    return len(REGIONS), len(CALLS)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xbe", type=Path)
    args = parser.parse_args()
    regions, calls = audit(args.xbe.read_bytes())
    print(f"PASS: {regions} HUD/radar regions, {calls} calls; no writes.")
    print("No persistence, live focus, or gameplay-hook qualification is implied.")
