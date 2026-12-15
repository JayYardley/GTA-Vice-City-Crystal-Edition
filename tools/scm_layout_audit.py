#!/usr/bin/env python3
"""Read-only SCM comparison and saved-thread inventory for Xbox Vice City.

Default: compare source/Rev0/data.zip and source/Rev1/data.zip.
Use --source/--target for extracted main.scm or data archives. --root also
reads authenticated repository fixtures unless --no-saves is given.
No conversion, save authorization, or modification of game data.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 8 * 1024 * 1024  # analysis resource limit, not an Xbox VM limit
STRIDE = 0x88
KNOWN = {0x5c4f80b2: (1269133, 0x8620, 0x994c, 0x9ae4, 0x31f34),
         0x1901e255: (1270045, 0x8628, 0x9954, 0x9aec, 0x31f3c)}


def u32(b, p):
    return struct.unpack_from('<I', b, p)[0]


def u16(b, p):
    return struct.unpack_from('<H', b, p)[0]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def need(condition, message):
    if not condition:
        raise ValueError(message)


def read_scm(path):
    if path.suffix.lower() == '.zip':
        with zipfile.ZipFile(path) as z:
            members = [i for i in z.infolist() if not i.is_dir() and
                       i.filename.replace('\\', '/').split('/')[-1].lower() == 'main.scm']
            need(len(members) == 1, 'expected exactly one main.scm')
            need(0 < members[0].file_size <= LIMIT, 'SCM size exceeds audit limit')
            with z.open(members[0]) as f:
                data = f.read(LIMIT + 1)
            need(len(data) == members[0].file_size, 'SCM member size mismatch')
            return data
    with path.open('rb') as f:
        data = f.read(LIMIT + 1)
    need(0 < len(data) <= LIMIT, 'SCM size exceeds audit limit')
    return data


def inspect_scm(b):
    def jump(p):
        need(0 <= p <= len(b) - 8 and b[p:p+3] == bytes((2, 0, 1)),
             'unrecognized SCM segment header')
        target = u32(b, p+3)
        need(p+8 <= target < len(b), 'SCM segment jump out of bounds')
        return target
    need(8 <= len(b) <= LIMIT and b[7] == 0x6d, 'not supported VC SCM header')
    glob = jump(0)
    obj_end = jump(glob)
    code = jump(obj_end)
    need(obj_end - glob >= 12 and code - obj_end >= 20, 'truncated SCM tables')
    objects = u32(b, glob+8)
    need(glob+12+24*objects == obj_end, 'unqualified object table layout')
    main, largest = u32(b, obj_end+8), u32(b, obj_end+12)
    count, exclusive = u16(b, obj_end+16), u16(b, obj_end+18)
    need(0 < count and exclusive <= count and obj_end+20+4*count == code,
         'unqualified mission table layout')
    starts = [u32(b, obj_end+20+4*i) for i in range(count)]
    need(code < main == starts[0] and starts[-1] < len(b) and
         all(a < c for a, c in zip(starts, starts[1:])), 'unqualified mission offsets')
    lengths = [end-start for start, end in zip(starts, starts[1:]+[len(b)])]
    need(largest >= max(lengths), 'mission exceeds declared largest size')
    crc = zlib.crc32(b)
    if crc in KNOWN:
        need((len(b), glob, obj_end, code, main) == KNOWN[crc] and
             objects == 204 and count == 97 and largest == 0x7e98,
             'retail SCM audit invariants disagree')
    return dict(sha256=sha(b), crc32=f'{crc:08X}', size=len(b), global_end=glob,
                object_end=obj_end, code_start=code, main_end=main, largest=largest,
                object_count=objects, mission_count=count, exclusive_count=exclusive,
                global_sha256=sha(b[8:glob]), objects_sha256=sha(b[glob+12:obj_end]),
                main_sha256=sha(b[code:main]), missions=[
                    dict(index=i, offset=s, size=n, sha256=sha(b[s:s+n]))
                    for i, (s, n) in enumerate(zip(starts, lengths))])


def compare(a, b):
    fields = ('global_end', 'global_sha256', 'object_count', 'objects_sha256',
              'code_start', 'main_end', 'main_sha256', 'mission_count', 'exclusive_count', 'largest')
    changes = [k for k in fields if a[k] != b[k]]
    missions = [dict(index=x['index'], old_offset=x['offset'], new_offset=y['offset'],
                     old_size=x['size'], new_size=y['size'], identical=x['sha256'] == y['sha256'])
                for x, y in zip(a['missions'], b['missions'])]
    return dict(scm_identity_equal=a['sha256'] == b['sha256'], changed_fields=changes,
                mission_ordinal_comparison=missions,
                unmatched_source_missions=max(0, a['mission_count']-b['mission_count']),
                unmatched_target_missions=max(0, b['mission_count']-a['mission_count']),
                status='same_scm_bytes' if a['sha256'] == b['sha256'] else 'requires_semantic_review',
                load_authorized=False, migration_authorized=False)


def inventory_rev0(data, first_length):
    """Candidate record ABI from existing audit and PC format reference.
    All IP values remain raw; no address interpretation or rewrite is authorized.
    Caller must authenticate container separately before invoking this function.
    """
    first_end = 4 + first_length
    need(0x8a74 <= first_end <= len(data) and data[0x1f8:0x1fc] == b'SCR\0',
         'unqualified script block')
    need((u32(data, 0x200), u32(data, 0x207), u32(data, 0x8a64), u32(data, 0x8a68)) ==
         (0x8620, 0x8620, 0x31f34, 0x7e98), 'not observed Rev0 metadata')
    count = u32(data, 0x8a70)
    need(count <= 128 and 0x8a74 + STRIDE*count == first_end,
         'candidate thread count does not match first block')
    rows = []
    for i in range(count):
        p = 0x8a74 + STRIDE*i
        depth = u16(data, p+0x2c)
        need(depth <= 6, 'candidate return stack depth exceeds six')
        rows.append(dict(index=i, record_offset=p,
                         name=data[p+8:p+16].split(b'\0', 1)[0].decode('ascii', 'backslashreplace'),
                         raw_ip=u32(data, p+0x10), stack_depth=depth,
                         raw_live_returns=[u32(data, p+0x14+4*j) for j in range(depth)]))
    return dict(candidate_abi_only=True, count=count, threads=rows)


def fixtures(root):
    from audit_save_compat import derive_keys, inspect_save
    from dual_save_discovery import archive_entries
    keys = derive_keys(root)
    result = []
    for revision, slot, data in archive_entries(root):
        row = dict(directory=revision, slot=slot)
        try:
            info = inspect_save(data, keys)
            need(len(info['authenticated_as']) == 1, 'save authentication failed')
            row['authenticated_as'] = info['authenticated_as']
            row['inventory'] = inventory_rev0(data, info['block_lengths'][0])
        except (ValueError, struct.error) as exc:
            row['hold_reason'] = str(exc)
        result.append(row)
    return result


def self_test():
    b = bytearray(112)
    def put(p, value):
        struct.pack_into('<I', b, p, value)
    for p, target in ((0, 16), (16, 52), (52, 80)):
        b[p:p+3] = bytes((2, 0, 1)); put(p+3, target)
    b[7] = 0x6d; put(24, 1); put(60, 96); put(64, 8)
    struct.pack_into('<HHII', b, 68, 2, 0, 96, 104)
    a = inspect_scm(b)
    assert compare(a, a)['status'] == 'same_scm_bytes'
    b[81] ^= 1
    assert compare(a, inspect_scm(b))['changed_fields'] == ['main_sha256']
    b[104] ^= 1
    assert not compare(a, inspect_scm(b))['mission_ordinal_comparison'][1]['identical']
    def reject(fn):
        try:
            fn()
        except (ValueError, struct.error):
            return
        raise AssertionError('malformed input accepted')
    put(76, 96); reject(lambda: inspect_scm(b))
    reject(lambda: inspect_scm(b[:6]))
    d = bytearray(0x8a74+STRIDE)
    d[0x1f8:0x1fc] = b'SCR\0'
    for p,v in ((0x200,0x8620),(0x207,0x8620),(0x8a64,0x31f34),
                (0x8a68,0x7e98),(0x8a70,1),(0x8a84,0x12345),(0x8a88,0x23456)):
        struct.pack_into('<I', d, p, v)
    struct.pack_into('<H', d, 0x8aa0, 1)
    row = inventory_rev0(d, len(d)-4)['threads'][0]
    assert row['raw_ip'] == 0x12345 and row['raw_live_returns'] == [0x23456]
    struct.pack_into('<H', d, 0x8aa0, 7); reject(lambda: inventory_rev0(d, len(d)-4))
    reject(lambda: inventory_rev0(d, len(d)-5))
    print('SCM structural and thread inventory synthetic tests passed.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT)
    p.add_argument('--source', type=Path)
    p.add_argument('--target', type=Path)
    p.add_argument('--no-saves', action='store_true')
    p.add_argument('--self-test', action='store_true')
    args = p.parse_args()
    if args.self_test:
        self_test(); return
    a = inspect_scm(read_scm(args.source or args.root/'source/Rev0/data.zip'))
    b = inspect_scm(read_scm(args.target or args.root/'source/Rev1/data.zip'))
    report = dict(source=a, target=b, comparison=compare(a, b))
    if not args.no_saves:
        report['save_fixtures'] = fixtures(args.root)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
