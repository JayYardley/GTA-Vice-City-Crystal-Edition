"""Saves across versions: the real fixtures go through the game's own script loader on both builds.
Usage: test_save.py P94.xbe port/P94-rev1.xbe"""
import sys, struct, glob
sys.path.insert(0, '/tmp/w/port')
from unicorn import *
from unicorn.x86_const import *
from amap import XBE
from pool_model import pool
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)
U = lambda b, o: struct.unpack_from('<I', b, o)[0]
P32 = lambda v: struct.pack('<I', v & 0xFFFFFFFF)

# per XBE: call site, script space, idle head, active head, scripts, Init, building pool, ReplaceWithNewModel
ADDR = {0: (0x1307E4, 0x320AB0, 0x31C6A4, 0x31C6A8, 0x31C6B0, 0x569ED, 0x3CFCC4, 0x31A06, 0x67066),
        1: (0x130DCA, 0x320F78, 0x31CB6C, 0x31CB70, 0x31CB78, 0x56A81, 0x3D07CC, 0x31A90, 0x670FA)}
SCM = {r: open('/tmp/w/scm/Rev%d/data/main.scm' % r, 'rb').read() for r in (0, 1)}
POOL = {r: pool('Rev%d' % r) for r in (0, 1)}
STOCK = {r: glob.glob('/tmp/w/repo/source/Rev%d/*.xbe' % r)[0] for r in (0, 1)}
END = {0: 0x8620, 1: 0x8628}
ENT, FLG, PST, STK, BUF, RET = 0x2000000, 0x2200000, 0x2210000, 0x2300000, 0x2400000, 0x2500000

def load(path, rev, data_rev, block, stock=False):
    """run the game's load routine on a script block; returns the game state afterwards"""
    site, SS, IDLE, ACT, SCR, INIT, BPOOL, SWAP, LOAD = ADDR[rev]
    x = XBE(open(path, 'rb').read())
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(0x10000, 0x800000); u.mem_map(0x2000000, 0x600000)
    for q in x.secs:
        u.mem_write(q['va'], x.d[q['ra']:q['ra'] + q['rs']])
    pl = POOL[data_rev]
    ents = bytearray(0x64 * len(pl))
    for i, e in enumerate(pl):
        struct.pack_into('<h', ents, 0x64 * i + 0x5C, e[0]); ents[0x64 * i + 0x52] = 0xFF
    u.mem_write(ENT, bytes(ents)); u.mem_write(PST, struct.pack('<III', ENT, FLG, len(pl))); u.mem_write(BPOOL, P32(PST))
    def r32(a): return U(u.mem_read(a, 4), 0)
    def fresh():                                    # what CTheScripts::Init leaves behind
        u.mem_write(SS, SCM[data_rev][:0x3F9A0])
        u.mem_write(IDLE, P32(0)); u.mem_write(ACT, P32(0)); u.mem_write(SCR, bytes(128 * 0x88))
        for k in range(128):
            s = SCR + 0x88 * k; h = r32(IDLE)
            u.mem_write(s, P32(h) + P32(0))
            if h: u.mem_write(h + 4, P32(s))
            u.mem_write(IDLE, P32(s))
    swapped = []
    def hook(u, a, size, _):
        esp = u.reg_read(UC_X86_REG_ESP)
        if a == INIT: fresh()
        elif a == SWAP:
            esi = u.reg_read(UC_X86_REG_ESI); new = u.reg_read(UC_X86_REG_EDI) & 0xFFFF
            swapped.append(((esi - ENT) // 0x64, struct.unpack('<h', u.mem_read(esi + 0x5C, 2))[0], new))
            u.mem_write(esi + 0x5C, struct.pack('<H', new))
        else: return
        u.reg_write(UC_X86_REG_EIP, r32(esp)); u.reg_write(UC_X86_REG_ESP, esp + 4)
    for a in (INIT, SWAP): u.hook_add(UC_HOOK_CODE, hook, begin=a, end=a)
    fresh()
    u.mem_write(BUF, block)
    ins = u.mem_read(site, 5); target = site + 5 + struct.unpack('<i', ins[1:])[0]
    if not stock: assert ins[0] == 0xE8 and target != LOAD
    sp = STK + 0x80000 - 4; u.mem_write(sp, P32(RET)); u.mem_write(RET, b'\xc3')
    u.reg_write(UC_X86_REG_ESP, sp)
    regs = (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
    for i, r in enumerate(regs): u.reg_write(r, 0x1111 * (i + 1))
    u.reg_write(UC_X86_REG_EAX, BUF)
    u.emu_start(target, RET, count=10 ** 7)
    assert u.reg_read(UC_X86_REG_EIP) == RET and u.reg_read(UC_X86_REG_ESP) == sp + 4
    assert [u.reg_read(r) for r in regs] == [0x1111 * (i + 1) for i in range(4)]
    scripts, p = [], r32(ACT)
    while p:
        scripts.append(bytes(u.mem_read(p + 8, 0x80))); p = r32(p)
    hidden = [i for i in range(len(pl)) if u.mem_read(ENT + 0x64 * i + 0x52, 1)[0] != 0xFF]
    return dict(space=bytes(u.mem_read(SS, 0x3F9A0)), scripts=scripts, swapped=swapped, hidden=hidden,
                block=bytes(u.mem_read(BUF, len(block))), pool=pl)

def position(s):                    # name, ip, stack
    sp = struct.unpack_from('<H', s, 0x24)[0]
    return s[:8], U(s, 8), [U(s, 12 + 4 * i) for i in range(sp)]

def same_code(a, va, b, vb, n=24):
    """the bytes at a[va] and b[vb] are the same instructions, jump targets allowed to differ by the shift"""
    i = 0
    while i < n:
        if a[va + i] == b[vb + i]: i += 1; continue
        for k in range(4):              # the four-byte operand this byte belongs to
            if U(b, vb + i - k) - U(a, va + i - k) == 8: break
        else: return False
        i += 4 - k
    return True

def as_saved_by_11(r):
    """the block 1.1 would write for the state a converted load leaves behind"""
    b = r['block']; saved = U(b, 8); tail = 12 + saved + 12 + 400 + 160
    body = bytearray(P32(0x8628) + r['space'][:0x8628] + b[12 + saved:])
    struct.pack_into('<I', body, 4 + 0x8628 + 12 + 400 + 160 + 4, 204604)
    start = 4 + 0x8628 + 12 + 400 + 160 + 20
    order = r['scripts'][::-1]
    for i, s in enumerate(order): body[start + 0x88 * i + 8:start + 0x88 * i + 0x88] = s
    return b'SCR\0' + P32(len(body)) + bytes(body)

new10, new11 = sys.argv[1], sys.argv[2]
fixtures = sorted(glob.glob('/tmp/w/scm/sv/**/Data.b', recursive=True))
assert len(fixtures) == 3
for f in fixtures:
    d = open(f, 'rb').read(); j = d.find(b'SCR\0'); block = d[j:j + 8 + U(d, j + 4)]
    tag = f.split('/')[-2] + ('/alt' if '54540073' in f else '')
    ref = load(STOCK[0], 0, 0, block, stock=True)
    a = load(new10, 0, 0, block)
    check(tag + ': 1.0 save on 1.0 loads exactly as the stock game does',
          (a['space'], a['scripts'], a['swapped'], a['hidden']) == (ref['space'], ref['scripts'], ref['swapped'], ref['hidden']) and a['block'] == block)
    for label, path, rev in (('1.1 build', new11, 1), ('1.0 build dropped on 1.1 data', new10, 0)):
        b = load(path, rev, 1, block)
        sp = b['space']
        check('%s: %s, globals restored, size header stays 0x8628, object table intact' % (tag, label),
              U(sp, 3) == 0x8628 and sp[8:0x8620] == block[20:12 + 0x8620] and sp[:3] == SCM[1][:3] and sp[0x8628:0x3000 + 0x8628] == SCM[1][0x8628:0x3000 + 0x8628])
        pa = [position(s) for s in a['scripts']]; pb = [position(s) for s in b['scripts']]
        ok = len(pa) == len(pb) == 62 and all(n0 == n1 and i1 == i0 + 8 and s1 == [v + 8 for v in s0]
                                              for (n0, i0, s0), (n1, i1, s1) in zip(pa, pb))
        check('%s: %s, all 62 scripts and their return stacks move by 8' % (tag, label), ok, (len(pa), len(pb)))
        check('%s: %s, every one resumes on the same instructions' % (tag, label),
              all(same_code(SCM[0], i0, SCM[1], i1) for (_, x0, s0), (_, x1, s1) in zip(pa, pb)
                  for i0, i1 in zip([x0] + s0, [x1] + s1)))
        other = lambda r: [s[:8] + s[12 + 24 + 2:] for s in r['scripts']]
        check('%s: %s, timers, locals and flags untouched' % (tag, label), [s[0x28:] for s in a['scripts']] == [s[0x28:] for s in b['scripts']])
        names = lambda r: [(r['pool'][i][1], old, new) for i, old, new in r['swapped']]
        check('%s: %s, the same %d buildings are swapped (each was the old model first)' % (tag, label, len(a['swapped'])),
              names(a) == names(b) and len(a['swapped']) == 5 and all(b['pool'][i][0] == old for i, old, _ in b['swapped']), (names(a), names(b)))
        hid = lambda r: [r['pool'][i][1] for i in r['hidden']]
        check('%s: %s, the same hotel rooms are hidden' % (tag, label), hid(a) == hid(b) == ['mob_mobroom2', 'mob_detailsb'], (hid(a), hid(b)))
    b = load(new11, 1, 1, block)
    s11 = as_saved_by_11(b)
    c = load(new10, 0, 0, s11)
    check(tag + ': a 1.1 save on 1.0 comes back identical to the 1.0 original (scripts, buildings, globals)',
          c['scripts'] == a['scripts'] and c['swapped'] == a['swapped'] and c['hidden'] == a['hidden']
          and c['space'][8:0x8620] == a['space'][8:0x8620] and U(c['space'], 3) == 0x8620)
    check(tag + ': loading it does not write over the 1.0 object table',
          c['space'][0x8620:0x9000] == SCM[0][0x8620:0x9000])
    e = load(new11, 1, 1, s11)
    check(tag + ': a 1.1 save on 1.1 passes through untouched', e['block'] == s11 and e['scripts'] == b['scripts'] and e['swapped'] == b['swapped'])
print('ALL PASS', n_ok)
