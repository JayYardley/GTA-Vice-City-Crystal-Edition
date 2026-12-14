#!/usr/bin/env python3
"""Generate a certificate-only Rev0/Rev1 alternate-title experiment.

This does not implement mounting, save enumeration, or script conversion.
The original XBE header signature is invalidated; use a modded Xbox/BIOS.
No keys are printed or embedded: read the user's clean Rev1 XBE at build time.
"""
import argparse
import json
import struct
from pathlib import Path
import zlib

ROOT = Path(__file__).resolve().parents[1]
ORIGINALS = (("Rev0", "34903733.xbe", 0x83A9CDC8, 0x5454000F, 2),
             ("Rev1", "47A47B2B.xbe", 0x72FFA66D, 0x54540073, 4))
EXPECTED = {False: 0x1090F458, True: 0x82CF4D3F}


def u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def certificate(data, title, version):
    if len(data) < 0x178 or data[:4] != b"XBEH":
        raise ValueError("invalid XBE header")
    cert = u32(data, 0x118) - u32(data, 0x104)
    headers = u32(data, 0x108)
    if cert != 0x184 or cert + 0x1EC > min(headers, len(data)):
        raise ValueError("unexpected certificate location/bounds")
    if (u32(data, cert), u32(data, cert+8), u32(data, cert+0xAC)) != (0x1EC, title, version):
        raise ValueError("unexpected certificate size/title/version")
    if any(data[cert+0x5C:cert+0x9C]):
        raise ValueError("expected sixteen unused alternate title IDs")
    if not any(data[cert+0xC0:cert+0xD0]):
        raise ValueError("empty primary signature key")
    return cert


def patch_certificate(native, foreign, id_only=False):
    c = certificate(native, ORIGINALS[0][3], ORIGINALS[0][4])
    f = certificate(foreign, ORIGINALS[1][3], ORIGINALS[1][4])
    key = foreign[f+0xC0:f+0xD0]
    if key == native[c+0xC0:c+0xD0]:
        raise ValueError("expected distinct primary signature keys")
    patched = bytearray(native)
    struct.pack_into("<I", patched, c+0x5C, ORIGINALS[1][3])
    allowed = set(range(c+0x5C, c+0x60))
    if not id_only:
        patched[c+0xD0:c+0xE0] = key
        allowed.update(range(c+0xD0, c+0xE0))
    changed = {i for i in allowed if patched[i] != native[i]}
    for start, end in ((0, c+0x5C), (c+0x60, c+0xD0), (c+0xE0, len(native))):
        if patched[start:end] != native[start:end]:
            raise ValueError("unexpected modification outside alternate entry")
    if id_only and patched[c+0xD0:c+0xE0] != native[c+0xD0:c+0xE0]:
        raise ValueError("ID-only patch changed alternate key")
    if len(patched) != len(native):
        raise ValueError("unexpected file size change")
    return bytes(patched), len(changed)


def build(root, id_only=False):
    originals = []
    for rev, name, crc, title, version in ORIGINALS:
        data = (root / "source" / rev / name).read_bytes()
        if zlib.crc32(data) != crc:
            raise ValueError(f"{rev}: original CRC32 mismatch")
        originals.append(data)
    patched, changed = patch_certificate(*originals, id_only=id_only)
    crc = zlib.crc32(patched)
    if crc != EXPECTED[id_only] or changed != (3 if id_only else 19):
        raise ValueError("patched XBE fingerprint mismatch")
    return patched, {"primary_title_id": "5454000F", "alternate_title_id": "54540073",
                     "alternate_key_copied": not id_only, "bytes_changed": changed,
                     "crc32": f"{crc:08X}", "runtime_mount_implemented": False}


def self_test():
    def fixture(title, version, key):
        data = bytearray(0x1000)
        data[:4] = b"XBEH"
        for off, val in ((0x104, 0x10000), (0x108, 0x1000), (0x118, 0x10184),
                         (0x184, 0x1EC), (0x18C, title), (0x230, version)):
            struct.pack_into("<I", data, off, val)
        data[0x244:0x254] = key
        data[0x254:0x354] = b"C"*256
        return bytes(data)
    native = fixture(0x5454000F, 2, b"A"*16)
    foreign = fixture(0x54540073, 4, b"B"*16)
    patched, changed = patch_certificate(native, foreign)
    assert changed == 19 and u32(patched, 0x1E0) == 0x54540073
    assert patched[0x244:0x254] == b"A"*16 and patched[0x254:0x264] == b"B"*16
    assert patched[0x264:] == native[0x264:]
    patched_id, changed = patch_certificate(native, foreign, True)
    assert changed == 3 and patched_id[0x254:] == native[0x254:]
    for bad in (native[:0x100], foreign, patched, native[:0x184]+bytes(4)+native[0x188:]):
        try:
            patch_certificate(bad, foreign)
        except ValueError:
            continue
        raise AssertionError("invalid source accepted")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--output", type=Path, help="new output XBE path; never overwrites")
    p.add_argument("--id-only", action="store_true", help="diagnostic: do not copy Rev1 key")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    self_test()
    if args.self_test:
        print("Certificate patch synthetic tests passed.")
        return
    patched, report = build(args.root, args.id_only)
    if args.output:
        with args.output.open("xb") as f:
            f.write(patched)
        report["output"] = str(args.output)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
