#!/usr/bin/env python3
"""Build an isolated one-shot Rev1 UDATA mount/unmount diagnostic for Rev0.

Requires GNU i386 binutils (as, ld, nm, objcopy; Linux/WSL). The diagnostic
does not load or modify save contents. The optional --scan mode uses the
native save search APIs read-only to count foreign entries. Neither mode
changes native game slots. The --read-probe mode additionally reads a
bounded prefix of up to eight foreign Data.b files. This is NOT the
dual-save runtime patch.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

from patch_alt_title import ROOT, build as certificate_build

BASE = 0x10000
OLD_TABLE = 0x370
NEW_TABLE = 0xF00
OLD_COUNT = 31
ENTRY_SIZE = 56
NEW_NAME = 0x1600
NEW_REF = 0x1608
RAW = 0x2ED000
VA = 0x5D4000
PAGE = 0x1000
HOOK = 0x131345
PROLOGUE = bytes.fromhex("558bec81ec40070000")
MAGIC = 0x31544D43
SHIM = Path(__file__).resolve().parent / "native" / "alt_mount_rev0.S"

WRAPPER = r"""
.intel_syntax noprefix
.code32
.text
.global crystal_probe_hook
.global crystal_probe_state
crystal_probe_hook:
    pushfd
    pushad
    xor eax, eax
    mov edx, 1
    lock cmpxchg dword ptr [crystal_probe_state+4], edx
    jne .Lprobe_done
    push offset crystal_probe_state+20
    push offset crystal_probe_state+16
    call crystal_mount_rev1
    mov dword ptr [crystal_probe_state+8], eax
    test eax, eax
    jne .Lprobe_complete
    push offset crystal_probe_state+16
    call crystal_unmount_rev1
    mov dword ptr [crystal_probe_state+12], eax
.Lprobe_complete:
    mov dword ptr [crystal_probe_state+4], 2
.Lprobe_done:
    popad
    popfd
    /* Replay the displaced Rev0 prologue (equivalent MOV encoding). */
    push ebp
    mov ebp, esp
    sub esp, 0x740
    jmp 0x13134e
.balign 4
crystal_probe_state:
    .long 0x31544d43, 0, 0xffffffff, 0xffffffff, 0, 0
"""

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def u32(data, off):
    return struct.unpack_from("<I", data, off)[0]

def put32(data, off, value):
    struct.pack_into("<I", data, off, value)

def digest(data):
    return hashlib.sha1(struct.pack("<I", len(data)) + data).digest()

SCAN = SHIM.with_name("scan_probe_rev0.S")
READ = SHIM.with_name("read_probe_rev0.S")
READ_STATE = struct.pack("<2I", 0x31304452, 8) + bytes(8 * 52)
MOUNT_STATE = struct.pack("<6I", MAGIC, 0, 0xffffffff, 0xffffffff, 0, 0)
SCAN_STATE = MOUNT_STATE + struct.pack("<6I", 0, 0, 0xffffffff,
                                       0xffffffff, 0xffffffff, 0x314e4353)

def verify_scan_dependencies(data):
    # Match the exact Rev0 native enumeration call sites and TLS helpers.
    for site, target in ((0x131391, 0x1935fe), (0x131599, 0x193708),
                         (0x1315a5, 0x19374f), (0x1315c4, 0x19374f)):
        off = site - BASE
        require(data[off:off+1] == b"\xe8" and
                site+5+struct.unpack_from("<i", data, off+1)[0] == target,
                f"unexpected native search call at {site:08X}")
    for va, sig in ((0x1935fe, "558bec81ec04010000"),
                    (0x193708, "568b74240857ff742410ff7604"),
                    (0x19374f, "8b4c24048b1133c081fa"),
                    (0x192102, "640fb605240000003c027306"),
                    (0x19212a, "640fb605240000003c027306")):
        expected = bytes.fromhex(sig)
        require(data[va-BASE:va-BASE+len(expected)] == expected,
                f"unexpected native helper at {va:08X}")

def verify_read_dependencies(data):
    # XGAME_FIND_DATA path construction, trailing slash and termination;
    # SDK CreateFileA / ReadFile / CloseHandle, proven native call sites.
    for va, sig in (
        (0x19311f, "8d96400100002bd18a19881c0a4184db75f6"),
        (0x193157, "c681400100005c889941010000"),
        (0x1931de, "c68341010000008b45fc5f5b5ec9c2"),
        (0x1911f8, "558bec83ec208b45184853568b750c"),
        (0x191665, "558bec83ec105356578b7d1433db"),
        (0x1921d4, "ff742404ff156cdf280085c07c05"),
        (0x1931a2, "e851e0ffff"),
        (0x192f48, "e818e7ffff"),
        (0x1931d9, "e8f6efffff"),
    ):
        expected = bytes.fromhex(sig)
        require(data[va-BASE:va-BASE+len(expected)] == expected,
                f"unexpected read-probe dependency at {va:08X}")

def make_payload(scan=False, read_probe=False):
    require(not read_probe or scan, "read probe requires scan")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        src, obj, elf, raw = (tmp / name for name in
                               ("probe.S", "probe.o", "probe.elf", "probe.bin"))
        wrapper = SCAN.read_text(encoding="utf-8") if scan else WRAPPER
        if read_probe:
            wrapper += "\n" + READ.read_text(encoding="utf-8")
        expected_state = SCAN_STATE if scan else MOUNT_STATE
        src.write_text(SHIM.read_text(encoding="utf-8") + "\n" + wrapper,
                       encoding="utf-8")
        as_flags = ["--defsym", "CRYSTAL_READ_PROBE=1"] if read_probe else []
        subprocess.run(["as", "--32", *as_flags, "-o", str(obj), str(src)], check=True)
        subprocess.run(["ld", "-m", "elf_i386", "-Ttext", hex(VA),
                        "-e", "crystal_probe_hook", "-o", str(elf), str(obj)], check=True)
        subprocess.run(["objcopy", "-O", "binary", "-j", ".text", str(elf), str(raw)],
                       check=True)
        symbols = {}
        for line in subprocess.check_output(["nm", "-n", str(elf)], text=True).splitlines():
            fields = line.split()
            if len(fields) == 3:
                symbols[fields[2]] = int(fields[0], 16)
        payload = raw.read_bytes()
        hook, state = (symbols[name] for name in
                       ("crystal_probe_hook", "crystal_probe_state"))
        require(symbols["crystal_mount_rev1"] == VA, "unexpected mount placement")
        require(VA <= hook < state < VA + len(payload) <= VA + PAGE, "bad payload bounds")
        require(payload[state-VA:state-VA+len(expected_state)] == expected_state,
                "incorrect diagnostic state")
        require(payload[hook-VA:hook-VA+2] == b"\x9c\x60", "hook preservation mismatch")
        if read_probe:
            read_state = symbols["crystal_read_state"]
            read_entry = symbols["crystal_read_entry"]
            require(state+len(SCAN_STATE) <= read_entry < read_state,
                    "unexpected read probe placement")
            require(read_state-VA+len(READ_STATE) == len(payload) and
                    payload[read_state-VA:] == READ_STATE, "read state mismatch")
        return payload, hook, state

def install(cert_patched, payload, hook, state, scan=False, read_probe=False):
    require(not read_probe or scan, "read probe requires scan")
    b = bytearray(cert_patched)
    require(len(b) == RAW and b[:4] == b"XBEH", "unexpected base file")
    require((u32(b, 0x104), u32(b, 0x108), u32(b, 0x10C),
             u32(b, 0x11C), u32(b, 0x120)) ==
            (BASE, 0x2000, 0x5C3460, OLD_COUNT, BASE+OLD_TABLE),
            "unexpected original XBE layout")
    require(u32(b, 0x18C) == 0x5454000F and u32(b, 0x1E0) == 0x54540073,
            "expected certificate-patched Rev0")
    require(not any(b[NEW_TABLE:NEW_REF+4]), "new header region is not empty")
    require(NEW_TABLE+(OLD_COUNT+1)*ENTRY_SIZE == NEW_NAME,
            "section table layout mismatch")
    require(NEW_REF+4 <= u32(b, 0x13C)-BASE, "header PE overlap")
    require(VA % PAGE == 0 and RAW % PAGE == 0 and 0 < len(payload) <= PAGE,
            "new section alignment/size mismatch")
    state_size = len(SCAN_STATE if scan else MOUNT_STATE)
    require(VA <= hook < state < VA+len(payload) and
            state+state_size <= VA+len(payload), "invalid payload symbols")
    if scan:
        verify_scan_dependencies(b)
    if read_probe:
        verify_read_dependencies(b)
        require(payload.endswith(READ_STATE), "read state tail mismatch")
    ranges = []
    for i in range(OLD_COUNT):
        off = OLD_TABLE+i*ENTRY_SIZE
        flags, va, vs, raw, rs = struct.unpack_from("<5I", b, off)
        require(va >= BASE+0x2000 and va+vs <= VA, "virtual section overlap")
        require(raw >= 0x2000 and raw+rs <= RAW, "raw section overlap")
        require(digest(b[raw:raw+rs]) == b[off+36:off+56],
                f"original section {i} digest mismatch")
        ranges.append((va, va+vs))
    require(max(end for _, end in ranges) == BASE+0x5C3460,
            "original image end mismatch")
    require(tuple(struct.unpack_from("<5I", b, OLD_TABLE)) ==
            (0x16, 0x12000, 0x1EDBC0, 0x2000, 0x1EDBC0), "unexpected .text layout")
    text_raw, text_size = u32(b, OLD_TABLE+12), u32(b, OLD_TABLE+16)
    require(digest(b[text_raw:text_raw+text_size]) == b[OLD_TABLE+36:OLD_TABLE+56],
            "original .text digest mismatch")
    hook_off = HOOK-BASE
    require(b[hook_off:hook_off+len(PROLOGUE)] == PROLOGUE, "hook bytes mismatch")
    b[hook_off:hook_off+len(PROLOGUE)] = (
        b"\xe9" + struct.pack("<i", hook-HOOK-5) + b"\x90"*4)
    b[NEW_TABLE:NEW_NAME-ENTRY_SIZE] = b[OLD_TABLE:OLD_TABLE+OLD_COUNT*ENTRY_SIZE]
    b[NEW_TABLE+36:NEW_TABLE+56] = digest(b[text_raw:text_raw+text_size])
    new_header = NEW_NAME-ENTRY_SIZE
    # One private, preloaded, writable/executable page; no shared boundaries.
    struct.pack_into("<9I", b, new_header, 7, VA, PAGE, RAW, len(payload),
                     BASE+NEW_NAME, 0, BASE+NEW_REF, BASE+NEW_REF)
    b[new_header+36:new_header+56] = digest(payload)
    b[NEW_NAME:NEW_NAME+8] = b".crdiag\0"
    put32(b, 0x10C, VA+PAGE-BASE)
    put32(b, 0x11C, OLD_COUNT+1)
    put32(b, 0x120, BASE+NEW_TABLE)
    b.extend(payload)
    b.extend(bytes(PAGE-len(payload)))
    # Verify all original file bytes except three header fields, the new
    # table/name, and the explicit 9-byte hook. Original table is preserved.
    allowed = ((0x10C, 0x110), (0x11C, 0x124),
               (NEW_TABLE, NEW_REF+4), (hook_off, hook_off+len(PROLOGUE)))
    cursor = 0
    for start, end in allowed:
        require(b[cursor:start] == cert_patched[cursor:start],
                "unintended modification outside whitelist")
        cursor = end
    require(b[cursor:RAW] == cert_patched[cursor:], "unintended source modification")
    require(b[NEW_TABLE+ENTRY_SIZE:new_header] ==
            cert_patched[OLD_TABLE+ENTRY_SIZE:OLD_TABLE+OLD_COUNT*ENTRY_SIZE],
            "original section metadata changed")
    require(b[RAW:RAW+len(payload)] == payload and not any(b[RAW+len(payload):]),
            "unexpected appended bytes")
    for i in range(OLD_COUNT+1):
        off = NEW_TABLE+i*ENTRY_SIZE
        raw, rs = struct.unpack_from("<2I", b, off+12)
        require(digest(b[raw:raw+rs]) == b[off+36:off+56],
                f"output section {i} digest mismatch")
    return bytes(b)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--output", type=Path, help="new diagnostic XBE; never overwrites")
    p.add_argument("--link-test", action="store_true", help="assemble only; no source XBEs needed")
    p.add_argument("--scan", action="store_true",
                   help="mount and count foreign saves read-only before unmount")
    p.add_argument("--read-probe", action="store_true",
                   help="scan and read only the first 523 bytes of up to eight foreign Data.b files")
    args = p.parse_args()
    if args.read_probe:
        args.scan = True
    payload, hook, state = make_payload(args.scan, args.read_probe)
    report = {"diagnostic_only": True, "section_va": hex(VA), "payload_bytes": len(payload),
              "hook_va": hex(hook), "state_va": hex(state),
              "state_fields": ["magic_CMT1", "phase", "mount_error", "unmount_error",
                               "owned", "drive_ascii"],
              "not_attempted": "FFFFFFFF", "complete_phase": 2}
    report["foreign_scan"] = args.scan
    if args.scan:
        report["state_fields"] += ["foreign_count", "scan_status",
                                   "search_last_error", "close_result",
                                   "close_last_error", "magic_SCN1"]
        report["scan_status_values"] = {"0": "not_attempted", "2": "exhausted",
                                        "3": "limit_reached", "4": "search_error"}
        report["count_cap"] = 256
        report["close_failure_policy"] = "retain mount; reboot before further tests"
    if args.read_probe:
        report["scan_status_values"]["5"] = "data_handle_close_failed"
        report["read_probe"] = {
            "state_va": hex(VA+len(payload)-len(READ_STATE)),
            "magic": "RD01", "record_count": 8, "record_stride": 52,
            "first_record_offset": 8, "prefix_bytes": 0x20b,
            "record_fields": ["directory_ascii_16", "status", "io_last_error",
                              "bytes_read", "first_block_size", "scr_tag",
                              "global_size", "embedded_jump", "close_result", "close_last_error"],
            "status_values": {"0": "not_attempted", "1": "rejected_path",
                              "2": "open_failed", "3": "read_failed",
                              "4": "short_read", "5": "prefix_read"},
            "warning": "prefix only; no signature, checksum, or gameplay validation",
        }
    if not args.link_test:
        original, _ = certificate_build(args.root)
        patched = install(original, payload, hook, state, scan=args.scan,
                          read_probe=args.read_probe)
        report.update(crc32=f"{zlib.crc32(patched):08X}", bytes=len(patched),
                      native_save_paths_unchanged=True, verified_section_digests=32)
        if args.output:
            with args.output.open("xb") as f:
                f.write(patched)
            report["output"] = str(args.output)
    elif args.output:
        p.error("--link-test cannot write an XBE")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
