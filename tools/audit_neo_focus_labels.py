#!/usr/bin/env python3
"""Read-only typed label and native lookup audit of the original Rev0 files."""
import argparse
from collections import Counter
from pathlib import Path
import struct
import zipfile
import zlib

ENTRY = "neo/UserInterface/models/R3_Menu.anm"
# (ordinal, type, signed payload) -- ordinals and payloads are distinct.
EXPECTED = {
    "btUp": (77, 3, 190), "btDown": (74, 3, 187),
    "btSelect": (72, 3, 186), "btCancel": (73, 3, 164),
    "btVirtualDisplay": (82, 3, 10),
    "DisplayStart": (129, 2, 39), "BrightnessSelected": (130, 2, 40),
    "TrailsSelected": (131, 2, 41), "SubtitlesSelected": (132, 2, 42),
    "RadarSelected": (133, 2, 43), "HudSelected": (134, 2, 44),
}
REGIONS = (
    (0x1B13D0, 213, 0x03B1E39D),
    (0x1DC8C0, 160, 0x77E89DB2),
    (0x1DC980, 48, 0xDCE6B2F8),
    (0x1B28D0, 64, 0xBB946EDC),
    (0x1B0BA0, 960, 0xA054D6CE),
    (0x1AF330, 165, 0x333A7A5C),
    (0x1A9840, 48, 0x6C20612B),
    (0x1B1510, 112, 0xB311DF93),
    (0x1AF320, 0xC0, 0xFF27D671),
    (0x1B01C0, 0x200, 0x88623D2D),
    (0x1B03C0, 0x200, 0xCB8423F5),
    (0x1B04C0, 0x60, 0x1ABED6B3),
    (0x1B1540, 0x36, 0xE99B69EB),
    (0x1DC8C0, 0x100, 0xEB6516BD),
)

def labels(data):
    if len(data) != 579160 or zlib.crc32(data) != 0xDD278B55:
        raise ValueError("Not original Rev0 R3_Menu.anm")
    if struct.unpack_from("<III", data) != (0x1B1, 0x7AEB0, 0x1003FFFF):
        raise ValueError("Unexpected Maestro header")
    count, = struct.unpack_from("<I", data, 0x20)
    if count != 151:
        raise ValueError("Unexpected label count")
    pos, result = 0x24, {}
    types = Counter()
    for ordinal in range(count):
        length, = struct.unpack_from("<I", data, pos)
        if not 1 <= length <= 256 or pos + 12 + length > len(data):
            raise ValueError("Invalid label length")
        name = data[pos+4:pos+4+length]
        if name[-1:] != b"\0" or b"\0" in name[:-1]:
            raise ValueError("Invalid label terminator")
        name = name[:-1].decode("ascii")
        kind, payload = struct.unpack_from("<Ii", data, pos+4+length)
        types[kind] += 1
        if name in EXPECTED:
            if name in result:
                raise ValueError("Duplicate expected label")
            result[name] = (ordinal, kind, payload)
        pos += 12 + length
    if pos != 0x11C8 or types != {1: 38, 2: 45, 3: 15, 6: 53} or result != EXPECTED:
        raise ValueError("Authored label table mismatch")
    return result

def native(data):
    if len(data) != 3067904 or data[:4] != b"XBEH" or zlib.crc32(data) != 0x83A9CDC8:
        raise ValueError("Not original Rev0 XBE")
    def u(off):
        return struct.unpack_from("<I", data, off)[0]
    base, count, table = u(0x104), u(0x11C), u(0x120)
    sections = [(u(p+4), u(p+12), u(p+16))
                for p in range(table-base, table-base+56*count, 56)]
    for va, length, crc in REGIONS:
        for start, raw, size in sections:
            if start <= va and va+length <= start+size:
                off = raw+va-start
                if zlib.crc32(data[off:off+length]) != crc:
                    raise ValueError(f"Native region mismatch at {va:#x}")
                break
        else:
            raise ValueError(f"Unmapped region {va:#x}")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("xbe", type=Path)
    a = p.parse_args()
    with zipfile.ZipFile(a.archive) as archive:
        result = labels(archive.read(ENTRY))
    native(a.xbe.read_bytes())
    for name, (ordinal, kind, payload) in result.items():
        print(f"{name:24} ordinal={ordinal:3} type={kind} payload={payload:3}")
    print("PASS: typed authored labels and native lookup regions; no writes.")
    print("Neither ordinal nor payload alone establishes the active focus or terminal row.")
