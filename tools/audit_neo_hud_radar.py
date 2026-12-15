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
    # Preferences.cfg path, default/apply, record I/O, radar gates.
    (0x2B2F30, 19, 0x9DA6BC69),
    (0x2C7BF0, 4, 0x940EDB09),
    (0x183796, 83, 0xE6357C93),
    (0x1837E9, 92, 0xE9BDC0C3),
    (0x183851, 168, 0x0FB1C431),
    (0x1838F9, 276, 0xD15F561D),
    (0x183A0D, 223, 0xBDF12FAA),
    (0x29ADD8, 4, 0xAB21A845),
    (0x2ABC60, 4, 0x9CFF5877),
    (0x02E5AC, 48, 0x059D3854),
    (0x11B23B, 13, 0x143C152B),
    (0x11B27B, 13, 0xBC8177F7),
    (0x11B526, 32, 0xBA2B825B),
    (0x09ED74, 40, 0x22E06DD0),
)
CALLS = (
    (0x184AA5, 0x183702), (0x184AAC, 0x18557D),
    (0x184ABE, 0x183702), (0x184AC5, 0x1855A1),
    (0x185583, 0x1B04C0),
    (0x18559B, 0x2E5AC), (0x1855D1, 0x2E5AC),
    # Preference-file callers and record I/O.
    (0x18369A, 0x1838F9),
    (0x1836DF, 0x183851),
    (0x1837E2, 0x1837E9),
    (0x1839FB, 0x1837E9),
    (0x1853E7, 0x183851),
    (0x185B73, 0x183851),
    (0x1838C2, 0x17D108),
    (0x1838D8, 0x17D544),
    (0x1838E5, 0x17D544),
    (0x183937, 0x17D108),
    (0x183972, 0x17D321),
    (0x18398F, 0x17D321),
)
JE_TARGETS = (
    (0x11B242, 0x11B52B),
    (0x11B282, 0x11B526),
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
    # Both replaced CALLs share the dispatcher return path. That path
    # overwrites EAX with EBX and restores the saved EDI/ESI/EBX.
    # Keep the original register setup and branch destinations intact.
    if read(0x184A9D, 50) != bytes.fromhex(
        "3b05bc003d007511e858ecffff8bf0e8cc0a0000e9fd030000"
        "3b05c0003d007511e83fecffff8bd0e8d70a0000e9e4030000"
    ):
        raise ValueError("Display event dispatch ABI mismatch")
    if read(0x184EB3, 4) != bytes.fromhex("8bc3eb0c") or read(0x184EC3, 4) != bytes.fromhex("5f5e5bc3"):
        raise ValueError("Display event return ABI mismatch")
    for va, target in JE_TARGETS:
        op = read(va, 6)
        if op[:2] != b"\x0f\x84" or va+6+struct.unpack_from("<i", op, 2)[0] != target:
            raise ValueError(f"HUD/radar branch mismatch at {va:08X}")
    if read(0x9ED94, 2) != b"\x74\x05" or read(0x9ED96, 1) != b"\xe9" or read(0x9ED9B, 1) != b"\xc3":
        raise ValueError("Radar-related coordinate-update tail mismatch")
    return len(REGIONS), len(CALLS)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xbe", type=Path)
    args = parser.parse_args()
    regions, calls = audit(args.xbe.read_bytes())
    print(f"PASS: {regions} HUD/radar regions, {calls} calls, {len(JE_TARGETS)} draw branches; no writes.")
    print("No persistence, live focus, or gameplay-hook qualification is implied.")
