"""What Crystal writes into each list is what that list's own stock game writes and reads.
Usage: test_savew.py P100.xbe port/P100-rev1.xbe"""
import sys
exec(open('/tmp/w/save_harness.py').read())
new10, new11 = sys.argv[1], sys.argv[2]
def block_of(f):
    d = open(f, 'rb').read(); j = d.find(b'SCR\0'); return d[j:j + 8 + U(d, j + 4)]
def state(r):
    nm = lambda i: r['pool'][i][1]
    return (sorted(r['scripts']), sorted((nm(i), o, n) for i, o, n in r['swapped']), sorted(nm(i) for i in r['hidden']),
            r['space'][8:0x8620])
def clean(b, v):
    """each script record starts with two list pointers (memory addresses, rebuilt on loading)"""
    b = bytearray(b); t = 12 + END[v] + 12 + 400 + 160
    for i in range(U(b, t + 16)): b[t + 20 + 0x88 * i:t + 28 + 0x88 * i] = bytes(8)
    return bytes(b)
BUILDS = (('1.0 Crystal', new10, 0, 0), ('1.1 Crystal', new11, 1, 1), ('1.1 build on 1.0 data', new11, 1, 0))
saves = [(f.split('/')[-2] + ('/alt' if '54540073' in f else ''), block_of(f), 0)
         for f in sorted(glob.glob('/tmp/w/scm/sv/**/Data.b', recursive=True))]
g = block_of('/tmp/w/scm/genuine11.b')
saves.append(('genuine 1.1', g, 1))
marked = bytearray(g); marked[12 + 0x8620:12 + 0x8628] = P32(0x11223344) + P32(0x55667788)
saves.append(('genuine 1.1 with its two extra globals set', bytes(marked), 1))
for tag, block, ver in saves:
    r = load(STOCK[ver], ver, ver, block, stock=True)
    native = resave(r, STOCK[ver], ver)                       # what its own stock game would write back
    want = state(r)
    # the state each stock game should get from this save, as the already-tested loader converts it
    wanted = {ver: want}
    other = 1 - ver
    wanted[other] = state(load(new11 if other else new10, other, other, block))
    check(tag + ': stock reads its own resave to the same state', state(load(STOCK[ver], ver, ver, native, stock=True)) == want)
    for label, path, rev, data in BUILDS:
        for view in (0, 1):
            out = resave(load(path, rev, data, block), path, rev, view, data)
            n = '%s: %s, saved to the %s list' % (tag, label, ('1.0', '1.1')[view])
            back = load(STOCK[view], view, view, out, stock=True)
            got = state(back)
            diff = [k for k, a, b in zip(('scripts', 'swapped', 'hidden', 'globals'), got, wanted[view]) if a != b]
            check(n + ': stock %s loads it to the right state' % ('1.0', '1.1')[view], not diff, diff)
            hdr = (U(out, 8), U(out, 4) + 8, len(out))
            check(n + ': sizes are that version\'s', hdr[0] == END[view] and hdr[1] == len(out)
                  and U(out, 12 + END[view] + 12 + 400 + 160 + 4) == (204596, 204604)[view], hdr)
            if view == ver:
                a, c = clean(out, view), clean(native, view)
                bad = [i for i in range(min(len(a), len(c))) if a[i] != c[i]]
                check(n + ': byte for byte what stock writes', a == c, (len(a), len(c), len(bad), bad[:8]))
print('ALL PASS', n_ok)
