#!/usr/bin/env python3
"""Read-only audit of the actual Rev0 authored Neo menu. No asset export."""
import argparse
import struct
import zipfile
import zlib
from pathlib import Path

ENTRY = "neo/UserInterface/models/R3_Menu.anm"
EXPECTED = {
    0x28: "EVENT_PlayItemMove",
    0x62: "EVENT_PlayItemSelect",
    0x83: "EVENT_DoChangeHud",
    0xBE: "EVENT_DoChangeRadar",
    0x11D: "EVENT_DoChangeSubtitles",
    0x15F: "EVENT_DoChangeTrails",
    0x1EE: "EVENT_DoChangeBrightness",
    0x213: "EVENT_PlayItemBack",
    0x295: "EVENT_StartDisplay",
    0x938: "btSelect",
    0x94D: "btCancel",
    0x962: "btDown",
    0x99C: "btUp",
    0xA1B: "btVirtualDisplay",
    0xF02: "DisplayStart",
    0xF1B: "BrightnessSelected",
    0xF3A: "TrailsSelected",
    0xF55: "SubtitlesSelected",
    0xF73: "RadarSelected",
    0xF8D: "HudSelected",
}


def audit(path):
    with zipfile.ZipFile(path) as archive:
        data = archive.read(ENTRY)
    if len(data) != 579160 or zlib.crc32(data) != 0xDD278B55:
        raise ValueError("not the qualified Rev0 R3_Menu.anm")
    if struct.unpack_from("<III", data) != (0x1B1, 0x7AEB0, 0x1003FFFF):
        raise ValueError("unexpected initial RW chunk")
    for offset, label in EXPECTED.items():
        raw = label.encode("ascii")
        if data[offset:offset + len(raw)] != raw:
            raise ValueError(f"authored string mismatch at {offset:#x}")
        print(f"{offset:#06x}  {label}")
    print("PASS: Rev0 menu archive identity and authored strings")
    print("String locations are not live selection IDs, row order or row coordinates.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, nargs="?",
                        default=Path(__file__).resolve().parents[1] / "source/Rev0/neo.zip")
    args = parser.parse_args()
    audit(args.archive)
