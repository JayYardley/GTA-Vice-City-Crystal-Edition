import sys, struct
from test_legacy import *
xbe = open(sys.argv[1], 'rb').read()
ok = [0]
def check(n, c, d=''):
    print(('PASS  ' if c else 'FAIL  ') + n + ('  ' + str(d) if d != '' else '')); assert c, n; ok[0] += 1
import capstone
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
def hook(va):
    e = new(xbe); return int(next(cs.disasm(bytes(e.uc.mem_read(va, 5)), va)).op_str, 16)
BOOT_OUT = 0x175208
MAP, LBL, VAL, HND = hook(0x5DCB32), hook(0x5DCBEC), hook(0x5DCC42), hook(0x5DCB84)
BOOT = hook(0x5DA8EE)
G = (0x2C2EF8, 0x2C2F9C, 0x2C34C4, 0x2C34C8)
def game(e): return (struct.unpack('<f', bytes(e.uc.mem_read(G[0], 4)))[0], struct.unpack('<f', bytes(e.uc.mem_read(G[1], 4)))[0], e.r32(G[2]), e.r32(G[3]))
def raw(e): return b''.join(bytes(e.uc.mem_read(a, 4)) for a in G)
STOCK = struct.pack('<ffII', 1.0, 0.6, 25, 40)
def boot(ini):
    e = new(xbe, ini)
    ebp = STACK + 0x90000
    e.call(BOOT, ebp=ebp, stop=BOOT_OUT)
    return e

# the full ini the game creates for a first run
DEF = None
e0 = new(xbe)
i = xbe.find(b'[Crystal]\r\n'); tpl_end = xbe.index(b'DeadzoneFix=1\r\n', i) + 15
TPL = xbe[i:tpl_end]; OFS = 0x1FAA
def ini(**kw):
    t = TPL
    for k, v in kw.items():
        a = t.index(b'\n' + k.encode() + b'=') + len(k) + 2
        b = t.index(b'\r', a)
        t = t[:a] + v.encode() + t[b:]
    return b'\0' * OFS + t
check('template has both keys, default 100', b'RenderDistance=100\r\n' in TPL and b'PedDensity=100\r\n' in TPL)
e = boot(None)
check('no ini: game values are exactly stock', raw(e) == STOCK, game(e))
e = boot(ini())
check('default ini: game values are exactly stock', raw(e) == STOCK, game(e))
for rd, pd, out, inn in ((180, 200, 50, 80), (130, 50, 12, 20), (100, 150, 37, 60)):
    e = boot(ini(RenderDistance='%d' % rd, PedDensity='%03d' % pd)); g = game(e)
    check('ini %d/%d applied' % (rd, pd), abs(g[0] - rd / 100) < 1e-5 and abs(g[1] - 0.6 * pd / 100) < 1e-5 and g[2:] == (out, inn), g)
for bad in (dict(RenderDistance='90', PedDensity='201'), dict(RenderDistance='181', PedDensity='49'), dict(RenderDistance='abc', PedDensity='')):
    e = boot(ini(**bad)); check('invalid %s -> stock' % list(bad.values()), raw(e) == STOCK, game(e))
e = boot(ini(Fov='85', CameraFollow='03', PedDensity='125', RenderDistance='140'))
check('other keys still load alongside', (e.r8(0x600F42), e.r8(0x600F43), e.r8(0x600F45), e.r8(0x600F44)) == (85, 3, 125, 140))

# ---- menu plumbing ----
def run(e, start, stops, regs=None, ebp_words=None):
    ebp = STACK + 0x90000
    for off, v in (ebp_words or {}).items(): e.w32(ebp + off, v)
    regs = regs or {}
    return e.call(start, ebp=ebp, stop=list(stops), **regs)
for row, want in zip(range(1, 19), [12, 13, 14, 15, 4, 5, 6, 7, 8, 9, 16, 17, 18, 19, 10, 11, 2, 0]):
    e = new(xbe); e.call(MAP, edx=row, max_ins=200)
    assert e.reg(UC_X86_REG_EAX) == want, (row, e.reg(UC_X86_REG_EAX))
check('rows map to ids, new rows sit after FOV', True)
i = next(cs.disasm(bytes(new(xbe).uc.mem_read(0x5DE814, 3)), 0x5DE814)); check('row count +2', i.op_str == 'eax, 0x12', i.op_str)
def cstr(e, a): return bytes(e.uc.mem_read(a, 40)).split(b'\0')[0]
for rid, nm in ((18, b'render distance'), (19, b'ped density'), (17, b'fov'), (16, b'camera follow'), (10, b'deadzone fix')):
    e = new(xbe); run(e, LBL, [0x5D8615], regs=dict(eax=rid))
    check('label %d' % rid, cstr(e, e.reg(UC_X86_REG_EAX)).lower() == nm, cstr(e, e.reg(UC_X86_REG_EAX)))

# ---- sliders ----
def press(e, rid, ev): run(e, HND, [0x5D86D6], regs=dict(eax=rid), ebp_words={8: ev, 0xC: ev})
for rid, mem, lo, hi, step in ((18, 0x600F44, 100, 180, 10), (19, 0x600F45, 50, 200, 25)):
    e = boot(ini())
    seq = []
    for _ in range(12): press(e, rid, 3); seq.append(e.r8(mem))
    check('row %d right goes up and stops at %d' % (rid, hi), seq[0] == 100 + step and seq[-1] == hi and max(seq) == hi, seq)
    opened = []
    e.hooks_open = opened
    e.uc.hook_add(UC_HOOK_CODE, lambda uc, a, s_, _: opened.append(1), begin=KERN + 0x100, end=KERN + 0x100)
    press(e, rid, 3)
    check('row %d at the end: ini not touched' % rid, not opened and e.r8(mem) == hi)
    press(e, rid, 2)
    check('row %d a change does write the ini' % rid, len(opened) == 1)
    for _ in range(12): press(e, rid, 2)
    check('row %d left stops at %d' % (rid, lo), e.r8(mem) == lo)
    press(e, rid, 4); check('row %d A steps up' % rid, e.r8(mem) == lo + step)
    g = game(e)
    check('row %d change applies immediately' % rid, raw(e) != STOCK if lo + step != 100 else True, g)
    e = boot(ini()); e.ini = None; press(e, rid, 3)
    check('row %d failed save reverts value and game' % rid, e.r8(mem) == 100 and raw(e) == STOCK, game(e))
    for ev in (1, 5):
        e = boot(ini()); press(e, rid, ev); check('row %d ignores event %d' % (rid, ev), e.r8(mem) == 100 and raw(e) == STOCK)

print('ALL PASS', ok[0])
