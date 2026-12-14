#!/usr/bin/env python3
"""Read-only dual-bank save discovery model and XBE hook audit.

This is a host-side specification/test harness, NOT a runtime patch.
Run from repo root: python tools/dual_save_discovery.py
Or run synthetic policy tests: python tools/dual_save_discovery.py --self-test
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import zipfile
import zlib

from audit_save_compat import ROOT, REVISIONS, BODY, SIZE, derive_keys, inspect_save

CAPACITY = 8
LAYOUTS = {"Rev0": (0x8620, 0x31F34, 0x7E98),
           "Rev1": (0x8628, 0x31F3C, 0x7E98)}
ENUM_CALLERS = {"Rev0": (0x185BD4, 0x185C37, 0x185DCE, 0x18603B, 0x186C4A),
                "Rev1": (0x18673D, 0x1867A0, 0x186937, 0x186BA4, 0x18780D)}
ENUM = {"Rev0": 0x131345, "Rev1": 0x131936}


def u32(buf, off):
    return struct.unpack_from("<I", buf, off)[0]


def layout(data, lengths):
    # The offsets after the global region move by the allocation delta.
    if data[0x1F8:0x1FC] != b"SCR\0":
        return None
    size = u32(data, 0x200)
    if u32(data, 0x207) != size:
        return None
    for rev, (globals_size, main_size, largest) in LAYOUTS.items():
        if size != globals_size:
            continue
        delta = size - LAYOUTS["Rev0"][0]
        off = 0x8A64 + delta
        if off + 8 > 4 + lengths[0]:
            return None
        if (u32(data, off), u32(data, off + 4)) == (main_size, largest):
            # Rev1 offsets are a candidate prediction, not a retail fixture proof.
            return rev
    return None


def classify(data, keys):
    row = {"sha256": hashlib.sha256(data).hexdigest()}
    try:
        info = inspect_save(data, keys)
    except (ValueError, struct.error) as exc:
        return dict(row, status="invalid_container", reason=str(exc))
    signers = info["authenticated_as"]
    scm = layout(data, info["block_lengths"])
    row.update(authenticated_as=signers, scm_candidate=scm)
    if not signers:
        status = "invalid_signature"
    elif scm == "Rev0" and "Rev0" in signers:
        status = "rev0_load_candidate"
    elif scm == "Rev0":
        status = "requires_verified_signature_routing"
    elif scm == "Rev1":
        status = "requires_scm_migration"
    else:
        status = "unknown_script_layout"
    return dict(row, status=status)


def make_banks(entries, keys):
    """Never collapse cross-title slot IDs. Paginate without mutating data.

    entries: iterable of (directory revision, physical slot, Data.b bytes).
    A bank/page is a view only: it never authorizes writes to the foreign root.
    """
    banks = {rev: [] for rev in REVISIONS}
    seen = set()
    for rev, slot, data in entries:
        if rev not in banks or len(slot) != 12 or any(c not in "0123456789abcdefABCDEF" for c in slot):
            raise ValueError("invalid save identity")
        slot = slot.upper()
        identity = (rev, slot)
        if identity in seen:
            raise ValueError("ambiguous duplicate physical slot in one root")
        seen.add(identity)
        banks[rev].append(dict(directory_revision=rev, slot=slot, **classify(data, keys)))
    result = {}
    for rev, rows in banks.items():
        rows.sort(key=lambda row: row["slot"])
        result[rev] = {"title_id": f"{REVISIONS[rev][2]:08X}",
                       "foreign_read_only": rev != "Rev0", "total": len(rows),
                       "pages": [rows[i:i+CAPACITY] for i in range(0, len(rows), CAPACITY)] or [[]]}
    return result


def archive_entries(root):
    for rev, (_, _, title, _, archive) in REVISIONS.items():
        path = root / "source" / rev / "UDATA" / archive
        with zipfile.ZipFile(path) as z:
            for entry in z.infolist():
                parts = entry.filename.replace("\\", "/").split("/")
                if parts[-1].casefold() != "data.b":
                    continue
                if len(parts) != 3 or parts[0].casefold() != f"{title:08x}" or entry.file_size != SIZE:
                    raise ValueError(f"invalid fixture path/size: {entry.filename}")
                yield rev, parts[1], z.read(entry)


def hook_audit(root):
    """Check known call sites in clean XBEs; do not write/patch an executable."""
    result = {}
    for rev, (filename, expected_crc, title, _, _) in REVISIONS.items():
        b = (root / "source" / rev / filename).read_bytes()
        if b[:4] != b"XBEH" or zlib.crc32(b) != expected_crc:
            raise ValueError(f"{rev}: wrong source binary")
        base = u32(b, 0x104)
        cert = u32(b, 0x118) - base
        if u32(b, cert+8) != title or u32(b, cert) < 0x1D0:
            raise ValueError(f"{rev}: unexpected certificate")
        # The audited call sites lie in .text, whose VA/file delta is base.
        table = u32(b, 0x120) - base
        va, _, raw, raw_size = struct.unpack_from("<IIII", b, table+4)
        if va-raw != base:
            raise ValueError("unexpected .text VA mapping")
        def direct_call(site):
            off = site-base
            if not raw <= off <= raw+raw_size-5 or b[off] != 0xE8:
                raise ValueError(f"{rev}: unexpected call at {site:08X}")
            return (site+5+struct.unpack_from("<i", b, off+1)[0]) & 0xFFFFFFFF
        for caller in ENUM_CALLERS[rev]:
            if direct_call(caller) != ENUM[rev]:
                raise ValueError(f"{rev}: enumeration caller mismatch")
        row = {"enum_va": f"{ENUM[rev]:08X}", "enum_callers": [f"{x:08X}" for x in ENUM_CALLERS[rev]],
               "alt_title_ids": [f"{u32(b, cert+0x5C+4*i):08X}" for i in range(16) if u32(b, cert+0x5C+4*i)],
               "alt_title_id_slot_file_offset": f"{cert+0x5C:08X}",
               "alt_key_slot_file_offset": f"{cert+0xD0:08X}"}
        if rev == "Rev1":
            expected = {0x131998:0x19455F, 0x1319B5:0x193F74,
                        0x1319C9:0x19407E, 0x1319D3:0x1940C5,
                        0x1319E7:0x194722}
            if b[0x13198E-base:0x131993-base] != b"\x68\x0f\x00\x54\x54":
                raise ValueError("alternate title argument mismatch")
            for caller, callee in expected.items():
                if direct_call(caller) != callee:
                    raise ValueError("alternate mount path mismatch")
            row["alternate_scan_calls"] = {f"{k:08X}":f"{v:08X}" for k,v in expected.items()}
        result[rev] = row
    return result


def self_test():
    import hmac
    lengths = [43872,1800,7880,264,16,20160,2416,1004,17560,2612,296,3612,
               35812,228,8172,8588,16,160,372,600,5384,304,748,39852]
    keys = {"Rev0": b"A"*16, "Rev1": b"B"*16}
    def fixture(rev, signer, marker=0):
        body = bytearray(b"".join(struct.pack("<I", n)+bytes(n) for n in lengths))
        assert len(body) == BODY
        gs, main, largest = LAYOUTS[rev]
        body[0x1F8:0x1FC] = b"SCR\0"
        struct.pack_into("<I", body, 0x200, gs)
        struct.pack_into("<I", body, 0x207, gs)
        struct.pack_into("<II", body, 0x8A64+gs-0x8620, main, largest)
        body[0x100] = marker
        return bytes(body)+struct.pack("<I", sum(body)&0xFFFFFFFF)+hmac.digest(keys[signer], body, "sha1")
    native = fixture("Rev0", "Rev0")
    foreign = fixture("Rev0", "Rev0", 1)
    rev1 = fixture("Rev1", "Rev1")
    assert classify(native, keys)["status"] == "rev0_load_candidate"
    assert classify(fixture("Rev0", "Rev1"), keys)["status"] == "requires_verified_signature_routing"
    assert classify(rev1, keys)["status"] == "requires_scm_migration"
    assert classify(native[:-1]+bytes([native[-1]^1]), keys)["status"] == "invalid_signature"
    assert classify(native[:-1], keys)["status"] == "invalid_container"
    rows = [(rev, f"{i:012X}", native if rev=="Rev0" else foreign) for rev in REVISIONS for i in range(9)]
    banks = make_banks(rows, keys)
    assert [len(p) for p in banks["Rev0"]["pages"]] == [8,1]
    assert [len(p) for p in banks["Rev1"]["pages"]] == [8,1]
    assert banks["Rev0"]["pages"][0][0]["slot"] == banks["Rev1"]["pages"][0][0]["slot"]
    assert banks["Rev0"]["pages"][0][0]["sha256"] != banks["Rev1"]["pages"][0][0]["sha256"]
    assert banks["Rev1"]["foreign_read_only"] and not banks["Rev0"]["foreign_read_only"]
    assert make_banks([], keys)["Rev1"]["pages"] == [[]]
    try:
        make_banks(rows+[rows[0]], keys)
    except ValueError:
        pass
    else:
        raise AssertionError("same-root duplicate not rejected")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    self_test()
    if args.self_test:
        print("Dual-bank policy tests passed (synthetic, not runtime).")
        return
    print(json.dumps({"hooks": hook_audit(args.root), "banks": make_banks(archive_entries(args.root), derive_keys(args.root))}, indent=2))


if __name__ == "__main__":
    main()
