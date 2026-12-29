"""Read-only Rev0 controller lifecycle evidence audit; no XBE writes."""
import argparse
import struct
import zlib
from pathlib import Path
from audit_neo_held import audit as audit_held

# Exact byte ranges from original 34903733.xbe, CRC32 83A9CDC8.
REGIONS = (
    (0x935C2, 0x22, 0x5ADFAE88),
    (0x9379A, 0x425, 0x53ACF82C),
    (0x189B3D, 0xE9, 0xC0D35DFD),
    (0x189C44, 0x5C, 0x026D173C),
    (0x189CA0, 0x8F, 0xCA877CFC),
    (0x189D2F, 0x1C0, 0x6E31BC18),
    (0x1892D4, 0x1C0, 0x65503987),
    (0x288D7C, 0x90, 0x4A0A4814),
    (0x288CAD, 0x6D, 0xDF08D2D8),
    (0x182DC6, 0xB3, 0x62DEACD9),
    (0x185159, 0x51, 0xE986DD9C),
    (0x8E550, 0x120, 0x96DCEE9C),
)

def audit(data):
    # Held audit is a generator: force it to run before proceeding.
    tuple(audit_held(data))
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
                if off + size <= len(data) and zlib.crc32(data[off:off+size]) == expected:
                    break
                raise ValueError("Poll region mismatch at %08X" % va)
        else:
            raise ValueError("No raw mapping for %08X" % va)
        yield va, size, expected

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("xbe", type=Path)
    args = ap.parse_args()
    for va, size, crc in audit(args.xbe.read_bytes()):
        print("%08X +%X CRC32 %08X" % (va, size, crc))
    print("PASS: Rev0 poll lifecycle evidence; no writes.")

if __name__ == "__main__":
    main()
