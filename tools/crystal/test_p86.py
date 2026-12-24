"""Trails parts: runs the game's own full-screen routine (0x11D566) with the graphics calls recorded.
Usage: test_p86.py P86.xbe   (compares against P85.xbe)"""
import sys, struct
from menu_harness import *
xbe = open(sys.argv[1], 'rb').read()
old = open('/tmp/w/P85.xbe', 'rb').read()
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)

RASTER, CAMP, DEV, TEX = 0x02050000, 0x02051000, 0x02052000, 0x02053000
A = 30 / 255

def rig(data, W, H):
    e = new(data)
    log = []
    def f(v): return struct.unpack('<f', struct.pack('<I', v))[0]
    def arg(e, i): return e.r32(e.reg(UC_X86_REG_ESP) + 4 + 4 * i)
    def stdcall(n, fn=None):
        def h(e):
            sp = e.reg(UC_X86_REG_ESP)
            if fn: fn(e)
            e.w32(sp + 4 * n, e.r32(sp)); e.uc.reg_write(UC_X86_REG_ESP, sp + 4 * n)
        return h
    def state(e): log.append(('rs', arg(e, 0), arg(e, 1)))
    def prim(e):
        v, n = arg(e, 1), arg(e, 2)
        log.append(('prim', arg(e, 0), v, tuple(tuple(struct.unpack('<4fI2f', bytes(e.uc.mem_read(v + 0x1C * i, 0x1C)))) for i in range(n))))
    def const(e):
        log.append(('const', arg(e, 0), tuple(struct.unpack('<4f', bytes(e.uc.mem_read(arg(e, 1), 16))))))
    def up(e): log.append(('pass', arg(e, 0), arg(e, 1), bytes(e.uc.mem_read(arg(e, 2), 4 * arg(e, 3)))))
    e.fn[0x1CE490] = state; e.fn[0x1CE510] = prim
    e.fn[0x278090] = stdcall(3, const); e.fn[0x278400] = stdcall(4, up)
    e.fn[0x276110] = stdcall(2, lambda e: log.append(('tex', arg(e, 0), arg(e, 1))))
    e.fn[0x277E80] = stdcall(1, lambda e: log.append(('shader', bool(arg(e, 0)))))
    e.fn[0x277A30] = stdcall(1); e.fn[0x276BE0] = stdcall(1)
    e.fn[0x2760D0] = lambda e: e.uc.reg_write(UC_X86_REG_EAX, TEX)
    e.fn[0x2742A0] = lambda e: log.append(('reg', e.reg(UC_X86_REG_ECX), e.reg(UC_X86_REG_EDX)))
    for a in (0x1D3520, 0x11DE48): e.fake[a] = 0
    e.w32(0x286BE8, DEV)
    e.w32(0x2C090C, W); e.w32(0x2C0908, H)
    e.w32(0x3CFE88, RASTER); e.w32(RASTER + 0xC, W); e.w32(RASTER + 0x10, H)
    e.w32(0x3CFE84, 0x1234); e.w32(0x3CFE8C, 0)
    e.uc.mem_write(CAMP + 0x80, struct.pack('<f', 0.9))
    e.fake[0x1CE470] = 0
    e.call(0x11D13E, esi=CAMP, max_ins=10 ** 5)
    return e, log

def run(data, trails=1, off=(0, 0, 0), rgb=(60, 50, 40), kind=2, W=1280, H=720, strength=0.0):
    e, log = rig(data, W, H)
    e.w8(0x2C5258, trails); e.uc.mem_write(0x600F54, bytes(off))
    e.uc.mem_write(0x3CFE8C, struct.pack('<f', strength))
    del log[:]
    colour = rgb[0] | rgb[1] << 8 | rgb[2] << 16 | 128 << 24
    e.call(0x11D566, args=(CAMP, RASTER, colour, kind), max_ins=10 ** 6)
    assert e.reg(UC_X86_REG_EIP) == KERN + 0x300, hex(e.reg(UC_X86_REG_EIP))
    assert e.reg(UC_X86_REG_ESP) == STACK + 0x80000 - 16, 'stack not balanced'
    return log

kinds = lambda log: [o[0] for o in log]
def passes(log): return [o for o in log if o[0] == 'pass']
def prims(log): return [o for o in log if o[0] == 'prim']
def consts(log): return {o[1]: o[2] for o in log if o[0] == 'const'}
def final_state(log):
    s = {}
    for o in log:
        if o[0] == 'rs': s[o[1]] = o[2]
    return s

# ---- nothing changes unless a part is switched off ----
same = True
for trails in (0, 1):
    for kind in (1, 2, 3, 5, 6, 8, 9):
        for st in (0.0, 0.5):
            same &= run(xbe, trails, kind=kind, strength=st) == run(old, trails, kind=kind, strength=st)
check('all parts on, or Trails off: every graphics call is identical to P85', same)
for off in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 1)):
    assert run(xbe, 0, off) == run(old, 0), off
check('Trails off: the part switches do nothing', True)

base = run(old)
check('the game: one previous-frame pass, its blur colour in the constants', len(passes(base)) == 1 and
      abs(consts(base)[0][0] - 60 / 255) < 1e-4 and abs(consts(base)[0][3] - A) < 1e-4, consts(base))
tex = [o for o in base if o[0] == 'tex']
check('the second texture of the pass is whatever stage 0 holds (the earlier frame), not a new image', tex[0] == ('tex', 1, TEX))

# ---- Motion Blur off, Colour on: flat multiply, no earlier frame ----
for rgb in ((60, 50, 40), (20, 30, 90), (0, 0, 0), (127, 100, 80), (255, 255, 255)):
    log = run(xbe, off=(0, 0, 1), rgb=rgb)
    assert not passes(log) and not consts(log) and not [o for o in log if o[0] in ('shader', 'tex', 'reg')], kinds(log)
    (p,) = prims(log)
    i = log.index(p)
    s = {}
    for o in log[:i]:
        if o[0] == 'rs': s[o[1]] = o[2]
    assert (s[1], s[10], s[11], s[12]) == (0, 9, 5, 1), s
    end = final_state(log[i + 1:])
    assert end[10] == 5 and end[11] == 6, end
    col = {v[4] for v in p[3]}
    assert len(col) == 1
    col = col.pop(); a, r, g, b = col >> 24, col >> 16 & 255, col >> 8 & 255, col & 255
    assert a == 225
    # what the game's loop settles at on a still picture, iterated from the constants it really loads
    c0 = consts(run(old, rgb=rgb))
    k1, k0 = c0[1], c0[0]
    for ch, got in zip(range(3), (r, g, b)):
        scene, x = 0.25, 0.25
        for _ in range(200):
            src = min(1.0, k1[ch] * x + k0[ch] * x + k0[ch] * x)       # stage 0: c1*T0 + c0*T1, stage 1 adds c0*T0
            x = min(1.0, src + (1 - k0[3]) * scene)
        flat = scene * (got + a) / 255
        if 2 * (1 + A) * rgb[ch] / 255 < 0.45:
            assert abs(x - flat) < 0.006, (rgb, ch, x, flat)
check('Blur off: one untextured quad, render states put back, same brightness and tint as the loop settles at', True)
quad = prims(run(xbe, off=(0, 0, 1)))[0][3]
xs, ys = [v[0] for v in quad], [v[1] for v in quad]
check('that quad covers the screen at 720p and 480p', min(xs) <= 0.5 and max(xs) >= 1279.5 and min(ys) <= 0.5 and max(ys) >= 719.5 and
      max(v[0] for v in prims(run(xbe, off=(0, 0, 1), W=640, H=480))[0][3]) >= 639.5, (xs, ys))
check('Blur and Colour both off: nothing full-screen is drawn', not passes(run(xbe, off=(0, 1, 1))) and not prims(run(xbe, off=(0, 1, 1))))

# ---- Colour off, Blur on: same calls, grey constants ----
log = run(xbe, off=(0, 1, 0))
strip = lambda l: [o for o in l if o[0] != 'const']
check('Colour off: the pass is the same, only its two constants differ', strip(log) == strip(base))
c = consts(log)
s = 2 * (1 + A) * (60 + 50 + 40) / 3 / 255
w = s / (1 - A + s)
g = w / (2 * (1 + A))
check('Colour off: grey, and a still picture keeps its brightness (weights add to one)',
      c[0][0] == c[0][1] == c[0][2] and abs(c[0][0] - g) < 1e-5 and abs(c[0][3] - w) < 1e-5 and abs(c[1][0] - g * 2 * A) < 1e-5 and
      abs((c[1][0] + 2 * c[0][0]) + (1 - c[0][3]) - 1) < 1e-5, c)

# ---- the other full-screen effects are left alone ----
for off in ((0, 0, 1), (0, 1, 1), (0, 1, 0)):
    a_, b_ = prims(run(xbe, off=off, strength=0.5))[-1], prims(run(old, strength=0.5))[-1]
    assert a_ == b_, off
check("the game's own strength overlay draws the same with any part off", True)
for kind in (1,):
    assert run(xbe, off=(0, 0, 1), kind=kind) == run(old, kind=kind)
check('sniper view is as before', True)

# ---- lighting ----
def lighting(data, trails, off):
    e = new(data)
    e.w8(0x2C5258, trails); e.uc.mem_write(0x600F54, bytes(off))
    e.call(0x12EFB1, eax=0x11223344, stop=0x12EFB8, max_ins=100)
    return e.reg(UC_X86_REG_EAX) & 255, bool(e.reg(UC_X86_REG_EFLAGS) & 0x40)
for trails in (0, 1):
    for bits in range(8):
        off = (bits & 1, bits >> 1 & 1, bits >> 2 & 1)
        on = trails and not off[0]
        assert lighting(xbe, trails, off) == (1 if on else 0, not on), (trails, off)
check('lighting set: the Trails one only with Trails on and Rich Lighting on', True)
print('ALL PASS', n_ok)
