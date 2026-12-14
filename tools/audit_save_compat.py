#!/usr/bin/env python3
"""Read-only development audit of GTA Vice City Xbox Rev0/Rev1 saves.

Run from any directory: python tools/audit_save_compat.py
No save files, XBEs or archives are modified. This is not the in-game importer.
The three supplied saves are hacked fixtures, not proof of native Rev1 loading.

Binary findings (VA in the original .text, file offset = VA - 0x10000):
                             Rev0        Rev1
XCalculateSignatureBegin     001927B0    0019374C
XCalculateSignatureUpdate    001927C4    00193760
XCalculateSignatureEnd       00192812    001937AE
Checksum CMP                 001310A6    00131693
20-byte signature REPE CMPSD 001310B5    001316A2
Save block writer update     001312A5    00131896
Payload writer update        001312BB    001318AC
Load block header update     00130FCC    001315B9
Load payload update          00130FE4    001315D1
Data.b pointer               002C58F4    002C5EB4
U:\\ pointer                  002C58F8    002C5EB8

The clean XBEs import kernel ordinal 325 (XboxSignatureKey), with thunk
addresses 0028E074 and 0028E51C respectively. Neither certificate lists
alternate title IDs. Rev1 has a fourth argument at the save-validation
wrapper, passed into a changed file-open helper; its meaning needs tracing.
Do not assume that this is an alternate-title import API.

Importer acceptance gates:
- Preserve Rev0 title identity and normal save writer/checks.
- Never overwrite an occupied slot or copy the Rev1 title directory wholesale.
  A06B59BD8914 collides in the supplied archives; use a validated free slot
  created by the game's own save API, not an invented hash folder.
- Authenticate using the appropriate title-derived key, including genuine
  Rev1 fixtures once available; do not silently accept invalid signatures.
- Check script/gameplay semantic compatibility independently of the container:
  the revised main.scm is different. Do not assume same block lengths mean
  that mission state, script instruction pointers or globals are compatible.
- Verify source remains unchanged, Rev0 load -> save -> reload, slot capacity,
  malformed input, collisions and interrupted writes in runtime tests.
- Keep this development-only audit outside source/ so it can survive removal
  of private disc extracts without embedding their bytes.
"""
import argparse
import hashlib
import hmac
import json
import struct
from pathlib import Path, PurePosixPath
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
BODY = 0x31460
SIZE = 0x31478
BLOCKS = 24
MAX_BLOCK = 0xD6D8
# Publicly documented original Xbox save-signature derivation constant:
# https://www.gothi.co.uk/2010/06/xbox-save-resigning-a-technical-overview/
MASTER = bytes.fromhex("5C0733AE0401F7E8BA7993FDCD2F1FE0")
REVISIONS = {
    "Rev0": ("34903733.xbe", 0x83A9CDC8, 0x5454000F, 2, "5454000f.zip"),
    "Rev1": ("47A47B2B.xbe", 0x72FFA66D, 0x54540073, 4, "54540073.zip"),
}

def u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]

def digest(key, body):
    return hmac.digest(key, body, "sha1")

def derive_keys(root):
    keys = {}
    for rev, (name, expected_crc, title_id, version, _) in REVISIONS.items():
        data = (root / "source" / rev / name).read_bytes()
        if len(data) < 0x178 or data[:4] != b"XBEH":
            raise ValueError(f"{rev}: invalid XBE header")
        if zlib.crc32(data) != expected_crc:
            raise ValueError(f"{rev}: unexpected original XBE CRC32")
        cert = u32(data, 0x118) - u32(data, 0x104)
        if cert < 0 or cert + 0xD0 > len(data):
            raise ValueError(f"{rev}: certificate out of bounds")
        if u32(data, cert + 8) != title_id or u32(data, cert + 0xAC) != version:
            raise ValueError(f"{rev}: unexpected title ID or version")
        if any(data[cert + 0x5C:cert + 0x9C]):
            raise ValueError(f"{rev}: unexpected alternate title IDs")
        keys[rev] = digest(MASTER, data[cert + 0xC0:cert + 0xD0])[:16]
    if hmac.compare_digest(keys["Rev0"], keys["Rev1"]):
        raise ValueError("expected different revision signing keys")
    return keys

def inspect_save(data, keys):
    if len(data) != SIZE:
        raise ValueError(f"unexpected Data.b size {len(data)}")
    pos = 0
    lengths = []
    while pos < BODY:
        if BODY - pos < 4 or len(lengths) >= BLOCKS:
            raise ValueError("invalid block header or count")
        n = u32(data, pos)
        padded = (n + 3) & ~3
        if not 0 < n <= MAX_BLOCK or pos + 4 + padded > BODY:
            raise ValueError(f"invalid block at offset {pos:#x}")
        lengths.append(n)
        pos += 4 + padded
    if pos != BODY or len(lengths) != BLOCKS:
        raise ValueError("unexpected block layout")
    stored = u32(data, BODY)
    computed = sum(data[:BODY]) & 0xFFFFFFFF
    if stored != computed:
        raise ValueError("gameplay checksum mismatch")
    signature = data[BODY + 4:]
    matches = [
        rev for rev, key in keys.items()
        if hmac.compare_digest(digest(key, data[:BODY]), signature)
    ]
    return {
        "size": len(data),
        "crc32": f"{zlib.crc32(data):08X}",
        "checksum": f"{stored:08X}",
        "block_lengths": lengths,
        "authenticated_as": matches,
    }

def audit(root):
    keys = derive_keys(root)
    results = []
    for rev, (_, _, title_id, _, archive) in REVISIONS.items():
        with zipfile.ZipFile(root / "source" / rev / "UDATA" / archive) as z:
            for entry in z.infolist():
                path = PurePosixPath(entry.filename)
                if path.name.casefold() != "data.b":
                    continue
                if len(path.parts) != 3 or path.parts[0].casefold() != f"{title_id:08x}":
                    raise ValueError(f"unexpected save path: {entry.filename}")
                if len(path.parts[1]) != 12 or any(c not in "0123456789abcdefABCDEF" for c in path.parts[1]):
                    raise ValueError(f"unexpected save directory: {entry.filename}")
                if entry.file_size != SIZE:
                    raise ValueError(f"unexpected ZIP member size: {entry.filename}")
                result = inspect_save(z.read(entry), keys)
                results.append({"archive_revision": rev, "slot_directory": path.parts[1].upper(), **result})
    rev0_slots = {r["slot_directory"] for r in results if r["archive_revision"] == "Rev0"}
    rev1_slots = {r["slot_directory"] for r in results if r["archive_revision"] == "Rev1"}
    return {
        "saves": results,
        "slot_directory_collisions": sorted(rev0_slots & rev1_slots),
        "native_rev1_fixture_present": any(
            r["archive_revision"] == "Rev1" and "Rev1" in r["authenticated_as"]
            for r in results
        ),
    }

def self_test():
    keys = {"Rev0": b"A" * 16, "Rev1": b"B" * 16}
    lengths = [43872, 1800, 7880, 264, 16, 20160, 2416, 1004, 17560, 2612, 296, 3612,
               35812, 228, 8172, 8588, 16, 160, 372, 600, 5384, 304, 748, 39852]
    body = b"".join(struct.pack("<I", n) + bytes([i + 1]) * n for i, n in enumerate(lengths))
    assert len(body) == BODY
    tail = struct.pack("<I", sum(body) & 0xFFFFFFFF)
    valid = body + tail + digest(keys["Rev1"], body)
    assert inspect_save(valid, keys)["authenticated_as"] == ["Rev1"]
    assert inspect_save(valid[:-1] + bytes([valid[-1] ^ 1]), keys)["authenticated_as"] == []
    for bad in (valid[:-1], b"\0" * 4 + valid[4:], valid[:BODY] + b"\0" * 4 + valid[BODY+4:]):
        try:
            inspect_save(bad, keys)
        except ValueError:
            continue
        raise AssertionError("malformed save was accepted")

def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    self_test()
    if args.self_test:
        print("Synthetic save audit tests passed.")
        return
    report = audit(args.root)
    print(json.dumps(report, indent=2))
    if not report["saves"] or any(not r["authenticated_as"] for r in report["saves"]):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
