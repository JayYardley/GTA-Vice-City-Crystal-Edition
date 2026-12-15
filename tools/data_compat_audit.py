#!/usr/bin/env python3
"""Read-only data archive comparison. No migration or load authorization.

Compare ZIPs containing the game's data tree, or extracted data directories.
Model-name matches are candidates, not proof of semantic equivalence. IPL
ordinals are never assumed to be persistent identities. All IDE files are
inventoried, not necessarily all loaded by the game. Verify DAT load order
and native model table before using a candidate map at runtime.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tempfile
import zipfile

MAX_FILE = 64 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024
MODEL_SECTIONS = frozenset('objs tobj hier cars peds weap anim tanm'.split())
REFERENCE_SECTIONS = frozenset('path 2dfx'.split())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def path_key(name):
    name = name.replace('\\', '/')
    parts = name.split('/')
    require(all(p not in ('', '.', '..') and ':' not in p for p in parts),
            f'invalid relative path: {name!r}')
    if parts[0].lower() == 'data':
        parts = parts[1:]
    require(bool(parts), 'empty data path')
    return '/'.join(parts).lower()


def entries(root):
    if root.is_dir():
        if (root / 'data').is_dir():
            root = root / 'data'
        for p in sorted(root.rglob('*')):
            require(not p.is_symlink(), f'symlink rejected: {p}')
            if p.is_file():
                require(p.stat().st_size <= MAX_FILE, f'oversize: {p}')
                with p.open('rb') as f:
                    yield p.relative_to(root).as_posix(), f.read(MAX_FILE + 1)
    else:
        with zipfile.ZipFile(root) as z:
            total = sum(i.file_size for i in z.infolist() if not i.is_dir())
            require(total <= MAX_TOTAL, 'archive exceeds audit budget')
            for i in z.infolist():
                if not i.is_dir():
                    require(i.file_size <= MAX_FILE, f'oversize: {i.filename}')
                    with z.open(i) as f:
                        b = f.read(MAX_FILE + 1)  # zipfile validates CRC on EOF
                    require(len(b) == i.file_size, f'size mismatch: {i.filename}')
                    yield i.filename, b


def sections(b, path):
    section = None
    for line_no, raw in enumerate(b.decode('latin-1').splitlines(), 1):
        row = raw.split('#', 1)[0].strip()
        if not row:
            continue
        if section is None:
            require(re.fullmatch(r'[a-zA-Z0-9_]+', row) and row.lower() != 'end',
                    f'{path}:{line_no}: invalid section')
            section = row.lower()
        elif row.lower() == 'end':
            section = None
        else:
            yield section, line_no, re.split(r'[\s,]+', row)
    require(section is None, f'{path}: unterminated section')


def inventory(root):
    files, models, instances = {}, {}, {}
    unsupported = set()
    total = 0
    for name, b in entries(root):
        p = path_key(name)
        total += len(b)
        require(len(b) <= MAX_FILE and total <= MAX_TOTAL, 'audit budget exceeded')
        require(p not in files, f'duplicate normalized data path: {p}')
        files[p] = (len(b), hashlib.sha256(b).hexdigest())
        ext = PurePosixPath(p).suffix
        if ext not in ('.ide', '.ipl'):
            continue
        if ext == '.ipl':
            instances[p] = []
        for s, line, a in sections(b, p):
            if ext == '.ide' and s in MODEL_SECTIONS:
                require(len(a) >= (4 if s == 'cars' else 3) and a[0].isascii()
                        and a[0].isdecimal(), f'{p}:{line}: invalid model record')
                mid = int(a[0])
                require(mid <= 0xFFFFFFFF and mid not in models,
                        f'{p}:{line}: ambiguous model ID {mid}')
                key = (s, a[1].lower(), a[3].lower() if s == 'cars' else '')
                models[mid] = dict(identity=key, definition=tuple(a[1:]), file=p)
            elif ext == '.ipl' and s == 'inst':
                require(len(a) >= 2 and re.fullmatch(r'-?[0-9]+', a[0]),
                        f'{p}:{line}: invalid instance')
                instances[p].append(tuple(a))
            elif ext == '.ide' and s not in REFERENCE_SECTIONS:
                unsupported.add((ext, s))
    require(bool(files), 'empty data tree')
    return files, models, instances, sorted(unsupported)


def compare(source, target):
    af, am, ai, au = source
    bf, bm, bi, bu = target
    by_a, by_b = defaultdict(list), defaultdict(list)
    for mid, row in am.items():
        by_a[row['identity']].append(mid)
    for mid, row in bm.items():
        by_b[row['identity']].append(mid)
    candidates, unresolved = [], []
    for mid, row in sorted(am.items()):
        key = row['identity']
        matches = by_b[key]
        if len(by_a[key]) != 1 or len(matches) != 1:
            unresolved.append(dict(old_id=mid, identity=key, target_ids=matches,
                                   reason='missing_identity' if not matches else 'ambiguous_identity'))
            continue
        new = matches[0]
        candidates.append(dict(old_id=mid, new_id=new, identity=key,
                               definition_changed=row['definition'] != bm[new]['definition']))
    changed = sorted(p for p in af.keys() & bf.keys() if af[p] != bf[p])
    ipl = []
    for p in sorted(ai.keys() | bi.keys()):
        a, b = ai.get(p, []), bi.get(p, [])
        if a != b:
            ca, cb = Counter(a), Counter(b)
            ipl.append(dict(path=p, old_count=len(a), new_count=len(b),
                            removed_records=sum((ca-cb).values()), added_records=sum((cb-ca).values()),
                            reordered_only=ca == cb))
    return dict(source_files=len(af), target_files=len(bf), changed_files=changed,
                added_files=sorted(bf.keys()-af.keys()), removed_files=sorted(af.keys()-bf.keys()),
                source_model_count=len(am), target_model_count=len(bm),
                added_model_ids=sorted(bm.keys()-am.keys()), removed_model_ids=sorted(am.keys()-bm.keys()),
                reassigned_existing_ids=[mid for mid in sorted(am.keys() & bm.keys())
                                         if am[mid]['identity'] != bm[mid]['identity']],
                model_candidates=candidates, unresolved_models=unresolved,
                source_instance_count=sum(map(len, ai.values())), target_instance_count=sum(map(len, bi.values())),
                changed_instance_files=ipl, unsupported_ide_sections=sorted(set(au+bu)),
                runtime_load_authorized=False, runtime_migration_authorized=False)


def self_test():
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d)/'a.zip', Path(d)/'b.zip'
        def write(p, ide, ipl):
            with zipfile.ZipFile(p, 'w', compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr('data/default.ide', ide)
                z.writestr('data/map.ipl', ipl)
                z.writestr('data/handling.cfg', 'unchanged')
        write(a, 'cars\n130, car_a, txd, car\n131, car_b, txd, boat\nend\nobjs\n300, tree, txd\nend\n',
              'inst\n300, tree, 0, 1, 2\n300, tree, 1, 2, 3\nend\n')
        write(b, 'cars\n131, CAR_A, txd, car\n130, car_b, txd, boat\nend\nobjs\n301, tree, txd\nend\n',
              'inst\n301, tree, 1, 2, 3\n301, tree, 0, 1, 2\nend\n')
        r = compare(inventory(a), inventory(b))
        assert r['reassigned_existing_ids'] == [130, 131]
        assert [(m['old_id'],m['new_id']) for m in r['model_candidates']] == [(130,131),(131,130),(300,301)]
        assert not r['unresolved_models'] and not r['runtime_migration_authorized']
        assert r['added_model_ids'] == [301] and r['removed_model_ids'] == [300]
        assert r['changed_instance_files'][0]['added_records'] == 2
        write(b, 'cars\n130, car_a, txd, boat\nend\nobjs\n301, tree, txd\n302, tree, txd\nend\n', 'inst\nend\n')
        r = compare(inventory(a), inventory(b))
        assert len(r['unresolved_models']) == 3 and not r['model_candidates']
        write(b, 'objs\n300, tree, txd\n300, other, txd\nend\n', 'inst\nend\n')
        try:
            inventory(b)
        except ValueError:
            pass
        else:
            raise AssertionError('duplicate ID accepted')
    print('Data compatibility audit: synthetic tests passed.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', nargs='?', type=Path)
    p.add_argument('target', nargs='?', type=Path)
    p.add_argument('--self-test', action='store_true')
    args = p.parse_args()
    if args.self_test:
        self_test(); return
    root = Path(__file__).resolve().parents[1] / 'source'
    print(json.dumps(compare(inventory(args.source or root/'Rev0/data.zip'),
                             inventory(args.target or root/'Rev1/data.zip')), indent=2))


if __name__ == '__main__':
    main()
