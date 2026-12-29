# P81: over-the-shoulder camera, step 1 (position, wall collision, setting)
import sys, struct
exec(open('/tmp/w/test_ammo.py').read().replace("if __name__ == '__main__':", "if 0:"))
xbe = sys.argv[1]; bad = []; ok = [0]
def check(c, n, d=''):
    if c: ok[0] += 1; print('ok  ', n)
    else: bad.append(n); print('FAIL', n, d)

TC = 0x43F3D0
class Cam:
    def __init__(s):
        m = s.m = A(1280, 720); u = m.u
        rel = struct.unpack('<i', bytes(u.mem_read(0x81722, 4)))[0]
        s.stub = 0x81726 + rel
        s.ped = m.alloc(0x800); s.other = m.alloc(0x800)
        s.cam = 0x43F554
        u.mem_write(0x43F446, b'\0'); u.mem_write(0x43F43D, b'\0')
        m.w32(0x3C70E8, 0x12345678)
        s.walls = []; s.traces = []; s.near = []
        u.hook_add(UC_HOOK_CODE, lambda *a: m.ret(s.ped), begin=0xB140F, end=0xB140F)
        u.hook_add(UC_HOOK_CODE, s.los, begin=0xAAB4D, end=0xAAB4D)
        u.hook_add(UC_HOOK_CODE, s.nearclip, begin=0x1CFA30, end=0x1CFA30)
        s.set(on=1, mode=4, zoom=1.0, flags=4, target=s.ped)
        s.peds((10.0, 20.0, 5.0))
        s.look((0.0, 1.0, 0.0))
    def set(s, on=None, mode=None, zoom=None, flags=None, target=None, wide=None):
        m, u = s.m, s.m.u
        if on is not None: u.mem_write(0x600F4F, bytes([on]))
        if mode is not None: u.mem_write(s.cam + 0xC, struct.pack('<H', mode))
        if zoom is not None: m.wf(0x43F530, zoom)
        if flags is not None: u.mem_write(0x600F40, bytes([flags]))
        if target is not None: m.w32(s.cam + 0x1B0, target)
        if wide is not None: u.mem_write(0x43F43D, bytes([wide]))
    def peds(s, p):
        s.pos = p
        for i in range(3): s.m.wf(s.ped + 0x34 + 4 * i, p[i])
    def look(s, f):
        s.fwd = f
    def nearclip(s, *a):
        s.near.append((s.m.arg(1), s.m.rf(s.m.reg(UC_X86_REG_ESP) + 8))); s.m.ret(0)
    def los(s, *a):
        m, u = s.m, s.m.u
        p = lambda r: [m.rf(m.reg(r) + 4 * i) for i in range(3)]
        a0, b0 = p(UC_X86_REG_EDI), p(UC_X86_REG_EBX)
        esp = m.reg(UC_X86_REG_ESP)
        args = [m.r32(esp + 4 + 4 * i) for i in range(10)]
        s.traces.append((a0, b0, args[2:]))
        best = None
        for axis, at in s.walls:
            d = b0[axis] - a0[axis]
            if abs(d) > 1e-9:
                t = (at - a0[axis]) / d
                if 0 <= t <= 1 and (best is None or t < best): best = t
        if best is None: m.ret(0); return
        for i in range(3): m.wf(args[0] + 4 * i, a0[i] + (b0[i] - a0[i]) * best)
        m.ret(1)
    def frame(s, ts=1.0):
        """one pass of the hooked call; returns where the camera is drawn from"""
        m, u = s.m, s.m.u
        m.wf(0x373954, ts)
        base = (s.pos[0] - s.fwd[0] * 4, s.pos[1] - s.fwd[1] * 4, s.pos[2] + 1.0)
        for i in range(3): m.wf(TC + 0x10 + 4 * i, s.fwd[i]); m.wf(TC + 0x30 + 4 * i, base[i])
        s.base = base
        ret = m.alloc(16); sp = STACK - 0x3000
        m.w32(sp, ret); m.w32(sp + 4, TC)
        regs = {UC_X86_REG_ESP: sp, UC_X86_REG_EBP: STACK - 0x1000, UC_X86_REG_EBX: TC, UC_X86_REG_EAX: 0x11, UC_X86_REG_ECX: 0x22,
                UC_X86_REG_EDX: 0x33, UC_X86_REG_ESI: 0x44, UC_X86_REG_EDI: 0x55}
        s.traces = []; s.near = []
        m.run(s.stub, 0x81B51, regs)
        assert m.reg(UC_X86_REG_ESP) == sp and m.r32(sp) == ret and m.r32(sp + 4) == TC, 'stack changed'
        for r, v in regs.items():
            if r != UC_X86_REG_ESP: assert m.reg(r) == v, 'register changed'
        return [m.rf(TC + 0x30 + 4 * i) for i in range(3)]
    def settle(s, n=90, ts=1.0):
        for _ in range(n): p = s.frame(ts)
        return p

def rel(c, p):
    """camera position relative to the ped as (right, forward, up)"""
    d = [p[i] - c.pos[i] for i in range(3)]; f = c.fwd
    r = (f[1], -f[0], 0.0); n = (r[0] ** 2 + r[1] ** 2) ** .5
    return ((d[0] * r[0] + d[1] * r[1]) / n, sum(d[i] * f[i] for i in range(3)), d[2])
def near3(a, b, e=0.02): return all(abs(x - y) < e for x, y in zip(a, b))

c = Cam()
p = c.settle()
check(near3(rel(c, p), (0.55, -2.2, 0.65)), 'on: 0.55 right, 2.2 back, 0.65 above his middle', rel(c, p))
check(c.near == [(0x12345678, 0.25)] or (len(c.near) == 1 and abs(c.near[0][1] - 0.25) < 1e-6), 'near clip pulled in', c.near)
check(len(c.traces) == 6 and all(t[2] == [1, 1, 0, 1, 1, 1, 1, 0] for t in c.traces), 'six traces: buildings, vehicles, objects, no peds', c.traces[:1])
for f in ((1, 0, 0), (-0.6, -0.8, 0), (0.0, 0.94, -0.342)):
    c.look(f); p = c.settle()
    r = rel(c, p)
    lift = -2.2 * f[2] + 0.55 + 0.10
    check(abs(r[0] - 0.55) < 0.02 and abs(p[2] - c.pos[2] - lift) < 0.02, 'follows the view direction %s' % (f,), (r, lift))
c.look((0.0, 1.0, 0.0)); c.settle()

c.set(on=0); p = c.frame()
check(near3(p, c.base, 1e-4) and not c.traces and not c.near, 'setting off: view untouched, nothing traced', p)
c.set(on=1)
p = c.frame(); r = rel(c, p)
check(-4.0 < r[1] < -3.0, 'comes in smoothly', r)
c.settle()
c.set(zoom=2.0); p = c.frame()
check(-4.0 < rel(c, p)[1] < -2.2, 'other White zooms: eases back out', rel(c, p))
p = c.settle(); check(near3(p, c.base, 1e-3), 'medium zoom: game camera', p)
c.set(zoom=3.0); check(near3(c.settle(), c.base, 1e-3), 'far zoom: game camera')
c.set(zoom=1.0); c.settle()
for label, kw, undo in (('another camera (scope)', dict(mode=16), dict(mode=4)), ('vehicle', dict(target=c.other), dict(target=c.ped)),
                        ('vanilla camera', dict(flags=0), dict(flags=4)), ('cutscene', dict(wide=1), dict(wide=0))):
    c.set(**kw); p = c.frame()
    check(near3(p, c.base, 1e-4) and not c.near, '%s: untouched at once' % label, p)
    c.set(**undo); c.settle()

# getting into a car: the view eases out from the moment he heads for the door, not only once the camera changes
import struct as _s
for label, off, val in (('sitting in a vehicle', 0x3AC, 1), ('heading for a car door', 0x244, 0x18), ('driving', 0x244, 0x32), ('climbing in', 0x244, 0x3A), ('climbing out', 0x244, 0x3C)):
    c.m.w32(c.ped + off, val); p = c.settle()
    check(near3(p, c.base, 1e-3), '%s: game camera' % label, p)
    c.m.w32(c.ped + off, 1 if off == 0x244 else 0); p = c.settle()
    check(abs(rel(c, p)[0] - 0.55) < 0.02, '... and back over the shoulder on foot', rel(c, p))

# walls.  Facing +y: right is +x
c.walls = [(0, c.pos[0] + 0.40)]
p = c.frame(); r = rel(c, p)
check(abs(r[0] - 0.20) < 0.02, 'wall on the right pulls the view inward on the first frame', r)
c.walls = []
p = c.frame(); check(0.2 < rel(c, p)[0] < 0.3, 'and it eases back out', rel(c, p))
check(abs(rel(c, c.settle())[0] - 0.55) < 0.02, 'fully back')
c.walls = [(1, c.pos[1] - 1.0)]
p = c.frame(); r = rel(c, p)
check(abs(r[1] + 0.80) < 0.03, 'wall behind: stops 0.2 short on the first frame', r)
check(p[1] > c.walls[0][1], 'camera is on the player side of the wall', p)
c.walls = []
r = rel(c, c.frame()); check(-1.2 < r[1] < -0.8, 'eases back out', r)
c.walls = [(1, c.pos[1] - 0.05)]
r = rel(c, c.settle()); check(abs(r[1] + 0.15) < 0.02, 'back against a wall: held just off his shoulder', r)
c.walls = [(2, c.pos[2] + 0.9)]
p = c.settle(); check(p[2] < c.pos[2] + 0.9, 'under a low ceiling', p)
c.walls = []; c.settle()

a = [c.settle(ts=1.0)]
c.set(on=0); c.frame(); c.set(on=1); b = c.settle(45, ts=2.0)
check(near3(a[0], b, 0.02), 'same place at half the frame rate')
c.frame(ts=0.0); check(near3(c.frame(ts=0.0), b, 0.02), 'paused: holds still')

# the game's own camera record is not written
before = bytes(c.m.u.mem_read(c.cam, 0x1CC)); c.settle()
check(bytes(c.m.u.mem_read(c.cam, 0x1CC)) == before, 'the follow camera record is left alone')

# setting and ini
from sim_restart import Console
k = Console(open(xbe, 'rb').read(), 1280, 720, packs=()); k.boot(); e = k.e
flag = lambda: k.e.r8(0x600F4F)
check(flag() == 0 and b'\r\nShoulderCamera=0\r\n' in bytes(e.fileb), 'default is off and listed in the ini')
k.open(); k.goto(3, 1); k.press(3)
check(flag() == 1 and b'\r\nShoulderCamera=1\r\n' in bytes(k.e.fileb), 'menu turns it on and writes the ini at once')
k.powercycle(); check(flag() == 1, 'still on after a restart')
k.open(); k.goto(3, 1); k.press(2); k.powercycle(); check(flag() == 0, 'and off again')
k.ini = bytes(k.e.fileb).replace(b'\r\nShoulderCamera=0\r\n', b'\r\nShoulderCamera=1\r\n'); k.boot()
check(flag() == 1, 'hand edit honoured')
k.ini = bytes(k.e.fileb).replace(b'\r\nShoulderCamera=1\r\n', b'\r\nShoulderCamera=9\r\n'); k.boot()
check(flag() == 0, 'a bad value means off')
print('bad %d, ok %d' % (len(bad), ok[0]))
sys.exit(1 if bad else 0)
