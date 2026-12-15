#!/usr/bin/env python3
"""Read-only Rev0 Display root entry groups and native command-drain audit."""
import argparse
from pathlib import Path
import struct
import zipfile

from audit_neo_display_navigation import (
    ENTRY, EXPECTED, native_navigation, region, require, root_frames,
    tables, transitions,
)

REGIONS = (
    (0x182DA5, 0xCE, 0xEA15334D),
    (0x1B0DC0, 0x80, 0xA08AA440),
    (0x1B0EE0, 0xF0, 0x25179AF1),
)
# The full original type-5/type-1/type-7 sequences, not an assumption
# that every navigation stops the root playback flag.
NAV = {
    52: [(5,-1,44,4),(7,-1,6,4)],
    55: [(5,-1,41,4),(1,-1,41,4),(7,-1,0,4)],
    45: [(5,-1,40,32),(1,-1,40,32),(7,-1,0,32)],
    48: [(5,-1,42,4),(1,-1,42,4),(7,-1,0,4)],
    40: [(5,-1,41,16),(1,-1,41,16),(7,-1,0,16)],
    43: [(5,-1,43,4),(1,-1,43,4),(7,-1,6,4)],
    35: [(5,-1,42,16),(1,-1,42,16),(7,-1,0,16)],
    38: [(5,-1,44,128),(7,-1,6,128)],
    30: [(5,-1,43,32),(1,-1,43,32),(7,-1,0,32)],
    33: [(5,-1,40,16),(1,-1,40,16),(7,-1,0,16)],
}
END = (0,-1,-1,-1)


def authored(data):
    buttons, groups = tables(data)
    frames = root_frames(data)
    transitions(buttons, groups, frames)
    require(set(NAV) == {row[3] for row in EXPECTED}, "Navigation group coverage")
    for i, commands in NAV.items():
        require(groups[i] == commands+[END], f"Navigation group {i}")
    for frame in range(40,45):
        g = frames[frame][2]
        require(g == 387+frame-40, f"Root entry group {frame}")
        expected = [(2,-1,frame-1,536870912 if frame==43 else 0),
                    (12,0,-1,70),(3,-1,-1,70),(12,-1,0,0),END]
        require(groups[g] == expected, f"Root entry commands {frame}")


def native(data):
    native_navigation(data)
    def u(p):
        return struct.unpack_from("<I",data,p)[0]
    base, count, table = u(0x104),u(0x11C),u(0x120)
    sections = [(u(p+4),u(p+12),u(p+16))
                for p in range(table-base,table-base+56*count,56)]
    for va,length,crc in REGIONS:
        for start,raw,size in sections:
            if start<=va and va+length<=start+size:
                off=raw+va-start
                region(data,off,off+length,crc)
                break
        else:
            raise ValueError(f"Unmapped native region {va:#x}")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("xbe",type=Path)
    args=parser.parse_args()
    with zipfile.ZipFile(args.archive) as archive:
        authored(archive.read(ENTRY))
    native(args.xbe.read_bytes())
    print("PASS: root entry groups, complete navigation commands, native drain regions.")
    print("No installed hook or visible focus proof.")
