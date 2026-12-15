#!/usr/bin/env python3
"""Read-only candidate qualification; not an importer or runtime loader."""
import argparse
import json
import re
import struct
from pathlib import Path
import zipfile

from audit_save_compat import ROOT, BODY, SIZE, REVISIONS, derive_keys, digest, inspect_save, u32

SLOT = re.compile(r"[0-9a-fA-F]{12}\Z")
FIXED_BLOCKS = {2: 1800, 3: 7880, 4: 264, 5: 16, 7: 2416, 8: 1004,
                9: 17560, 10: 2612, 11: 296, 12: 3612, 13: 35812,
                14: 228, 15: 8172, 16: 8588, 18: 160, 19: 372,
                20: 600, 21: 5384, 22: 304, 23: 748}


def classify(data, keys):
    """Authenticate first; independently classify observed SCM header evidence."""
    report = {"load_allowed": False, "write_allowed": False}
    try:
        details = inspect_save(data, keys)
    except (ValueError, struct.error) as exc:
        return {**report, "decision": "reject_container", "reason": str(exc)}
    report.update(details)
    auth = details["authenticated_as"]
    if len(auth) != 1:
        return {**report, "decision": "reject_authentication"}
    first = details["block_lengths"][0]
    if first + 4 < 0x20b:
        return {**report, "decision": "reject_script_header_bounds"}
    tag = data[0x1f8:0x1fc]
    global_size, jump = u32(data, 0x200), u32(data, 0x207)
    report.update(scm_tag_hex=tag.hex(), global_size=global_size, embedded_jump=jump)
    if tag != b"SCR\0" or global_size != jump:
        return {**report, "decision": "reject_script_header"}
    if global_size == 0x8620:
        layout, main_offset, main_size = "Rev0", 0x8a64, 0x31f34
    elif global_size == 0x8628:
        layout, main_offset, main_size = "Rev1_prefix", 0x8a6c, 0x31f3c
    else:
        return {**report, "decision": "reject_unknown_script_layout"}
    report["scm_layout"] = layout
    if main_offset + 8 > first + 4:
        return {**report, "decision": "reject_script_header_bounds"}
    report.update(main_size=u32(data, main_offset), largest_mission=u32(data, main_offset + 4))
    if layout == "Rev1_prefix":
        # The +8 location is a hypothesis, not a proven Rev1 save ABI.
        report["rev1_header_hypothesis_matches"] = (report["main_size"] == main_size and
                                                    report["largest_mission"] == 0x7e98)
        return {**report, "decision": "hold_unqualified_rev1_layout"}
    if first != 0xab60 or report["main_size"] != main_size or report["largest_mission"] != 0x7e98:
        return {**report, "decision": "reject_rev0_script_header"}
    lengths = details["block_lengths"]
    if any(lengths[i-1] != n for i, n in FIXED_BLOCKS.items()):
        return {**report, "decision": "hold_unqualified_rev0_block_layout"}
    if lengths[16] < 16 or (lengths[16] - 16) % 24:
        return {**report, "decision": "reject_audio_block_shape"}
    if auth != ["Rev0"]:
        return {**report, "decision": "hold_cross_revision_authentication"}
    return {**report, "decision": "rev0_native_validation_candidate"}


def bounded_read(path):
    with path.open("rb") as stream:
        return stream.read(SIZE + 1)


def archive_candidates(root, keys):
    results = []
    rev = "Rev1"
    _, _, title, _, name = REVISIONS[rev]
    with zipfile.ZipFile(root / "source" / rev / "UDATA" / name) as archive:
        seen = set()
        for entry in archive.infolist():
            parts = entry.filename.split("/")
            if not parts or parts[-1].casefold() != "data.b":
                continue
            if len(parts) != 3 or parts[0].casefold() != f"{title:08x}" or not SLOT.fullmatch(parts[1]):
                raise ValueError(f"unexpected save path: {entry.filename}")
            slot = parts[1].upper()
            if slot in seen:
                raise ValueError(f"duplicate physical save directory: {slot}")
            seen.add(slot)
            if entry.file_size != SIZE:
                result = {"load_allowed": False, "write_allowed": False, "decision": "reject_container"}
            else:
                with archive.open(entry) as stream:
                    result = classify(stream.read(SIZE + 1), keys)
            results.append({"source_title_id": f"{title:08X}", "slot_directory": slot, **result})
    return results


def self_test():
    keys = {"Rev0": b"A" * 16, "Rev1": b"B" * 16}
    lengths = [43872, 1800, 7880, 264, 16, 20160, 2416, 1004, 17560, 2612, 296, 3612,
               35812, 228, 8172, 8588, 16, 160, 372, 600, 5384, 304, 748, 39852]
    body = bytearray(b"".join(struct.pack("<I", n) + bytes(n) for n in lengths))
    assert len(body) == BODY
    body[0x1f8:0x1fc] = b"SCR\0"
    for pos, value in ((0x200, 0x8620), (0x207, 0x8620), (0x8a64, 0x31f34), (0x8a68, 0x7e98)):
        struct.pack_into("<I", body, pos, value)

    def sign(data, rev="Rev0"):
        return bytes(data) + struct.pack("<I", sum(data) & 0xffffffff) + digest(keys[rev], data)

    def check(data, decision):
        result = classify(data, keys)
        assert result["decision"] == decision, result
        assert result["load_allowed"] is False and result["write_allowed"] is False

    good = sign(body)
    check(good, "rev0_native_validation_candidate")
    check(good[:-1], "reject_container")
    check(good + b"\0", "reject_container")
    check(good[:BODY] + bytes(4) + good[BODY+4:], "reject_container")
    check(good[:-1] + bytes([good[-1] ^ 1]), "reject_authentication")
    check(sign(body, "Rev1"), "hold_cross_revision_authentication")
    damaged = bytearray(body)
    damaged[0x207] ^= 1
    check(sign(damaged), "reject_script_header")
    damaged = bytearray(body)
    damaged[0x8a64] ^= 1
    check(sign(damaged), "reject_rev0_script_header")
    rev1 = bytearray(body)
    for pos, value in ((0x200, 0x8628), (0x207, 0x8628), (0x8a6c, 0x31f3c), (0x8a70, 0x7e98)):
        struct.pack_into("<I", rev1, pos, value)
    check(sign(rev1, "Rev1"), "hold_unqualified_rev1_layout")
    check(sign(rev1), "hold_unqualified_rev1_layout")
    print("10 synthetic candidate checks passed; no load/write authorization.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--file", type=Path, help="qualify one Data.b without modifying it")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        self_test()
        return
    keys = derive_keys(args.root)
    result = ([classify(bounded_read(args.file), keys)] if args.file else archive_candidates(args.root, keys))
    print(json.dumps({"candidates": result, "runtime_qualified": False}, indent=2))
    if not result or any(r["decision"] != "rev0_native_validation_candidate" for r in result):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
