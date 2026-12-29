"""Payphones and cranes are saved as map building numbers: load and save them across versions with the game's own code.
Usage: test_savep.py P100.xbe port/P100-rev1.xbe"""
import sys
exec(open('/tmp/w/save_harness.py').read())
new10, new11 = sys.argv[1], sys.argv[2]
def blocks(f):
    d = open(f, 'rb').read(); o = 0; r = []
    for i in range(24):
        n = U(d, o); r.append(d[o + 4:o + 4 + n]); o += 4 + ((n + 3) & ~3)
    return d, r
def scr(d):
    j = d.find(b'SCR\0'); return d[j:j + 8 + U(d, j + 4)]
# the game's own call sites and, on each version, its own routines
S = {'cl': 'cranesload_stub', 'pl': 'phonesload_stub', 'cs': 'cranessave_stub', 'ps': 'phonessave_stub'}
SITE = {0: {'cl': 0x13096C, 'pl': 0x1309DD, 'cs': 0x130121, 'ps': 0x1301AC}}
SITE[1] = {k: sites(new11, SYM[v])[0] for k, v in S.items()}
assert all(sites(new10, SYM[v]) == [SITE[0][k]] for k, v in S.items())
def imm_before(path, at, op):
    x = XBE(open(path, 'rb').read()); q = [q for q in x.secs if q['va'] <= at < q['va'] + q['rs']][0]
    o = q['ra'] + at - q['va']; b = x.d[o - 16:o]; k = b.rfind(bytes([op])); return U(b, k + 1)
PHONES = {v: imm_before(STOCK[v], SITE[v]['pl'], 0xB8) for v in (0, 1)}
def mem_of(path, rev):
    """where this version keeps its crane records"""
    fn = call_target(STOCK[rev], SITE[rev]['cl']); x = XBE(open(STOCK[rev], 'rb').read())
    q = [q for q in x.secs if q['va'] <= fn < q['va'] + q['rs']][0]; o = q['ra'] + fn - q['va']
    body = x.d[o:o + 40]; k = body.find(b'\xba'); return U(body, k + 1)      # mov edx, cranes
CRANES = {v: mem_of(STOCK[v], v) for v in (0, 1)}
BUF2, SIZ = 0x2430000, 0x2460000
def run(r, fn, **regs):
    u = r['u']; sp = STK + 0x60000; u.mem_write(sp, P32(RET)); u.reg_write(UC_X86_REG_ESP, sp)
    R = dict(eax=UC_X86_REG_EAX, ecx=UC_X86_REG_ECX, edx=UC_X86_REG_EDX, ebx=UC_X86_REG_EBX)
    u.reg_write(UC_X86_REG_EBX, 0x1234)
    for k, v in regs.items(): u.reg_write(R[k], v)
    u.emu_start(fn, RET, count=10 ** 7)
    assert u.reg_read(UC_X86_REG_EIP) == RET and u.reg_read(UC_X86_REG_ESP) == sp + 4
def load_extra(r, path, rev, cranes, phones):
    u = r['u']
    u.mem_write(BUF2, cranes); run(r, call_target(path, SITE[rev]['cl']), eax=BUF2)
    u.mem_write(BUF2 + 0x8000, phones); run(r, call_target(path, SITE[rev]['pl']), eax=PHONES[rev], edx=BUF2 + 0x8000)
def save_extra(r, path, rev, view=None):
    u = r['u']
    if view is not None: u.mem_write(SYM['view'], bytes([view]))
    u.mem_write(BUF2 + 0x10000, b'\0' * 0x8000)
    run(r, call_target(path, SITE[rev]['cs']), eax=BUF2 + 0x10000, ecx=SIZ)
    n = U(u.mem_read(SIZ, 4), 0); c = bytes(u.mem_read(BUF2 + 0x10000, n))
    run(r, call_target(path, SITE[rev]['ps']), eax=PHONES[rev], ecx=SIZ, edx=BUF2 + 0x10000)
    n = U(u.mem_read(SIZ, 4), 0); p = bytes(u.mem_read(BUF2 + 0x10000, n))
    return c, p
def which(r, data):
    """the buildings the loaded payphones and cranes point at, identified the same way on either map"""
    u = r['u']; out = []
    for base, n, stride, field in ((CRANES[r['rev']], 8, 0x7C, 0), (PHONES[r['rev']] + 8, 50, 0x34, 0x28)):
        for j in range(n):
            p = U(u.mem_read(base + stride * j + field, 4), 0)
            if not p: out.append(None); continue
            assert (p - ENT) % 0x64 == 0, hex(p)
            i = (p - ENT) // 0x64
            if data == 1 and i >= 4506: i = 'the new one' if i == 4506 else i - 1
            out.append((i, r['pool'][(p - ENT) // 0x64][1]))
    return out
def get(path, rev, data, block, stock=False):
    r = load(path, rev, data, block, stock=stock); r['rev'] = rev; return r
BUILDS = (('1.0 Crystal', new10, 0, 0), ('1.1 Crystal', new11, 1, 1), ('1.1 build on 1.0 data', new11, 1, 0))
saves = [(f.split('/')[-2] + ('/alt' if '54540073' in f else ''), f, 0) for f in sorted(glob.glob('/tmp/w/scm/sv/**/Data.b', recursive=True))]
saves.append(('genuine 1.1', '/tmp/w/scm/genuine11.b', 1))
for tag, f, ver in saves:
    d, bl = blocks(f); block, cranes, phones = scr(d), bl[7], bl[9]
    cranes, phones = cranes[4:], phones[4:]                     # each block starts with its own size
    ref = get(STOCK[ver], ver, ver, block, stock=True); load_extra(ref, STOCK[ver], ver, cranes, phones)
    want = which(ref, ver); nc, np_ = save_extra(ref, STOCK[ver], ver)
    used = [w for w in want if w]
    print('  %s: %d building links, %d after the added one' % (tag, len(used), sum(i >= 4506 for i, _ in used)))
    for label, path, rev, data in BUILDS:
        r = get(path, rev, data, block); load_extra(r, path, rev, cranes, phones)
        got = which(r, data)
        check('%s: %s loads every payphone and crane onto the same building' % (tag, label), got == want,
              [(a, b) for a, b in zip(got, want) if a != b][:4])
        for view in (0, 1):
            r = get(path, rev, data, block); load_extra(r, path, rev, cranes, phones)
            c, p = save_extra(r, path, rev, view)
            other = get(STOCK[view], view, view, block if view == ver else
                        resave(get(path, rev, data, block), path, rev, view, data), stock=True)
            load_extra(other, STOCK[view], view, c, p)
            n = '%s: %s saved to the %s list' % (tag, label, ('1.0', '1.1')[view])
            back = which(other, view)
            check(n + ': stock %s puts them on the same buildings' % ('1.0', '1.1')[view], back == want,
                  [(a, b) for a, b in zip(back, want) if a != b][:4])
            if view == ver:
                check(n + ': byte for byte what stock writes', (c, p) == (nc, np_),
                      (len(c), len(nc), [i for i in range(min(len(p), len(np_))) if p[i] != np_[i]][:8]))
print('ALL PASS', n_ok)
