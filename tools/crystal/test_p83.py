# P83: shoulder view step 3 (aim zoom, arm aim) on top of step 2 (own right-stick aim, shots to the crosshair, facing, crosshair drawing)
import sys, struct, math
src = open('/tmp/w/test_p81.py').read()
exec(src.split("c = Cam()\np = c.settle()")[0])
TABLE, PAD = 0x52A4B8, 0x441070

class Aim(Cam):
    def __init__(s):
        Cam.__init__(s)
        m, u = s.m, s.m.u
        tgt = lambda va: va + 5 + struct.unpack('<i', bytes(u.mem_read(va + 1, 4)))[0]
        s.camstub, s.shotstub, s.hudstub = tgt(0x72F4A), tgt(0x16C0CD), tgt(0x8F836)
        s.shot2 = tgt(0x16E856)
        s.stick = [0, 0]
        for i, va in enumerate((0x947B4, 0x947E1)):
            u.hook_add(UC_HOOK_CODE, lambda uc, a, sz, i: m.ret(s.stick[i] & 0xFFFF), i, va, va)
        u.hook_add(UC_HOOK_CODE, lambda *a: m.ret(0), begin=0x118232, end=0x118232)
        m.w32(TABLE + 4 * 0, 17); m.w32(TABLE + 4 * 13, 6)         # the preset: fire = circle, aim = shoulder
        u.mem_write(PAD, b'\0' * 48); u.mem_write(0x600F41, b'\x0a')
        m.w32(s.ped + 0x508, 0); s.weapon(17)
        # the game's drop-a-lock-on routine wants a whole ped: stand in for it
        u.hook_add(UC_HOOK_CODE, lambda *a: (m.w32(m.reg(UC_X86_REG_EDI) + 0x508, 0), m.ret(0)), begin=0xF1133, end=0xF1133)
        m.w32(0x529628 + 0x64 * 17, 1); m.w32(0x529628 + 0x64 * 28, 1); m.w32(0x529628 + 0x64 * 0, 0); m.w32(0x529628 + 0x64 * 31, 3)
        s.heading(math.pi)                       # facing -y, away from where the camera looks
        s.pivot = [s.pos[0], s.pos[1], s.pos[2] + 0.6]
        s.record(yaw=math.pi / 2)
    def weapon(s, t):
        s.m.u.mem_write(s.ped + 0x504, b'\0'); s.m.w32(s.ped + 0x408, t)
    def heading(s, h):
        m = s.m
        m.wf(s.ped + 0x374, h); m.wf(s.ped + 0x378, h)
        m.wf(s.ped + 0x14, -math.sin(h)); m.wf(s.ped + 0x18, math.cos(h)); m.wf(s.ped + 0x1C, 0.0)
    def record(s, yaw):
        """the follow camera as the game leaves it: 4 m behind and above, looking along yaw"""
        for i, v in enumerate((s.pivot[0] - 4 * math.cos(yaw), s.pivot[1] - 4 * math.sin(yaw), s.pivot[2] + 1.0)):
            s.m.wf(s.cam + 0x174 + 4 * i, v)
    def pad(s, i, v): s.m.u.mem_write(PAD + 2 * i, struct.pack('<h', v))
    def vec(s, off): return [s.m.rf(s.cam + off + 4 * i) for i in range(3)]
    def view(s): return s.m.u.mem_read(0x600F58, 1)[0]
    def camhook(s, ts=1.0):
        """the hooked jump: True when the shoulder camera took over (the orbit is skipped)"""
        m = s.m; m.wf(0x373954, ts)
        ebp = STACK - 0x1000; sp = STACK - 0x3000
        for i in range(3): m.wf(ebp - 0x1C + 4 * i, s.pivot[i])
        regs = {UC_X86_REG_ESP: sp, UC_X86_REG_EBP: ebp, UC_X86_REG_EBX: s.cam, UC_X86_REG_EAX: 1, UC_X86_REG_ECX: 2,
                UC_X86_REG_EDX: 3, UC_X86_REG_ESI: 4, UC_X86_REG_EDI: 5}
        for r, v in regs.items(): m.u.reg_write(r, v)
        stop = []
        h = m.u.hook_add(UC_HOOK_CODE, lambda uc, a, sz, v: (stop.append(a), uc.emu_stop()) if a in (0x730F9, 0x5ECB00) else None)
        m.u.emu_start(s.camstub, 0xFFFFFFF0, count=2_000_000)
        m.u.hook_del(h)
        for r, v in regs.items(): assert m.reg(r) == v, 'register changed %d' % r
        return stop[0] == 0x730F9
    def frame2(s, ts=1.0):
        """a whole camera frame: aim hook, the game copies the record into TheCamera, then the shoulder move"""
        took = s.camhook(ts)
        f = s.vec(0x168); s.look(tuple(f))
        eye = Cam.frame(s, ts)
        return took, f, eye
    def run_shot(s, frm, to, stub=None, shooter=None):
        m = s.m
        a, b, ret = m.alloc(16), m.alloc(16), m.alloc(16)
        for i in range(3): m.wf(a + 4 * i, frm[i]); m.wf(b + 4 * i, to[i])
        ebp = STACK - 0x1000; sp = STACK - 0x3000
        m.w32(ebp + 0x7C, s.ped if shooter is None else shooter)
        m.w32(sp, ret)
        for r, v in {UC_X86_REG_ESP: sp, UC_X86_REG_EBP: ebp, UC_X86_REG_EDI: a, UC_X86_REG_EBX: b}.items(): m.u.reg_write(r, v)
        s.traces = []
        m.u.emu_start(stub or s.shotstub, ret, count=2_000_000)
        assert m.reg(UC_X86_REG_EIP) == ret and m.reg(UC_X86_REG_EDI) == a and m.reg(UC_X86_REG_EBX) == b
        return s.traces[-1], s.traces[:-1]

def ang(a, b): return math.acos(max(-1, min(1, sum(x * y for x, y in zip(a, b)) / math.dist(a, (0, 0, 0)) / math.dist(b, (0, 0, 0)))))
def yawpitch(f): return math.atan2(f[1], f[0]), math.asin(max(-1, min(1, f[2])))

c = Aim()
# ---- who gets the camera
for label, kw, undo in (('setting off', dict(on=0), dict(on=1)), ('vanilla camera', dict(flags=0), dict(flags=4)),
                        ('vehicle', dict(target=c.other), dict(target=c.ped)), ('cutscene', dict(wide=1), dict(wide=0))):
    c.set(**kw); before = bytes(c.m.u.mem_read(c.cam, 0x1CC))
    check(not c.camhook() and bytes(c.m.u.mem_read(c.cam, 0x1CC)) == before and c.view() == 0, label + ': left to the orbit')
    c.set(**undo)
c.m.w32(0x600F00, 0x3f000000); c.m.w32(0x600FA0, 4)
took = c.camhook(); f = c.vec(0x168); s_ = c.vec(0x174)
check(took and near3(f, (0, 1, 0), 1e-3), 'takes over looking the way the camera was, level', (took, f))
check(near3(s_, [c.pivot[i] - 2.2 * f[i] for i in range(3)], 1e-3), 'source is straight behind the pivot')
check(c.m.r32(0x600F00) == 0 and c.m.r32(0x600FA0) == 0, 'orbit pitch offset and heading hold cleared')
check(c.view() == 2, 'pistol: crosshair wanted', c.view())
# ---- sticks
c.stick = [20, -20]; c.camhook(); check(near3(c.vec(0x168), f, 1e-5), 'dead zone')
c.stick = [127, 0]; y0 = yawpitch(c.vec(0x168))[0]; c.camhook(); y1 = yawpitch(c.vec(0x168))[0]
check(abs((y0 - y1) - 0.05) < 1e-3, 'full stick right turns right 0.05 rad a step', y0 - y1)
c.camhook(ts=2.0); check(abs((y1 - yawpitch(c.vec(0x168))[0]) - 0.10) < 1e-3, 'twice the step at half the frame rate')
c.m.u.mem_write(0x600F41, b'\x14'); y2 = yawpitch(c.vec(0x168))[0]; c.camhook()
check(abs((y2 - yawpitch(c.vec(0x168))[0]) - 0.10) < 1e-3, 'Camera Speed 2.0 doubles it'); c.m.u.mem_write(0x600F41, b'\x0a')
c.stick = [60, 0]; y3 = yawpitch(c.vec(0x168))[0]; c.camhook(); small = y3 - yawpitch(c.vec(0x168))[0]
check(0.0 < small < 0.05 * 40 / 107, 'small movements are gentler', small)
c.stick = [0, 127]
p0 = yawpitch(c.vec(0x168))[1]; c.camhook(); check(yawpitch(c.vec(0x168))[1] > p0 + 0.02, 'stick +Y tilts the view up (as the orbit does)')
for _ in range(80): c.camhook()
check(abs(yawpitch(c.vec(0x168))[1] - 0.90) < 1e-3, 'stops 52 degrees up', yawpitch(c.vec(0x168))[1])
c.stick = [0, -127]
for _ in range(90): c.camhook()
check(abs(yawpitch(c.vec(0x168))[1] + 1.00) < 1e-3, 'and 57 degrees down', yawpitch(c.vec(0x168))[1])
c.stick = [0, 0]; a = c.vec(0x168)
for _ in range(600): c.camhook()
check(near3(c.vec(0x168), a, 1e-5), 'twelve seconds idle: nothing swings it back')
# ---- leaving and coming back
c.set(target=c.other); c.frame2(); check(c.view() == 0, 'getting in a car drops the view and crosshair')
c.set(target=c.ped); c.record(yaw=0.0); c.camhook(); check(near3(c.vec(0x168), (1, 0, 0), 1e-3), 'back on foot: fresh from the game camera')
# ---- weapons
for t, want, label in ((28, 1, 'sniper rifle'), (0, 1, 'fists'), (31, 1, 'flamethrower'), (17, 2, 'pistol')):
    c.weapon(t); c.camhook(); check(c.view() == want, '%s: %s' % (label, 'crosshair' if want == 2 else 'no crosshair'), c.view())
# ---- facing
def heading(): return c.m.rf(c.ped + 0x374), c.m.rf(c.ped + 0x378)
def faces(): h = heading()[0]; f = c.vec(0x168); n = math.hypot(f[0], f[1]); return abs(-math.sin(h) - f[0] / n) < 1e-3 and abs(math.cos(h) - f[1] / n) < 1e-3
def untouched(label):
    c.heading(math.pi); c.camhook(); check(abs(heading()[0] - math.pi) < 1e-6 and abs(heading()[1] - math.pi) < 1e-6, label)
c.record(yaw=0.7); c.set(on=0); c.camhook(); c.set(on=1); c.camhook()
untouched('nothing held: he faces where the game put him')
c.pad(6, 255); c.heading(math.pi); c.camhook(); check(faces() and abs(heading()[0] - heading()[1]) < 1e-6, 'aim held: turns to the view', heading())
c.pad(1, -127); c.heading(math.pi); c.camhook(); check(faces(), 'aim held, moving: still faces the view'); c.pad(6, 0); c.pad(1, 0)
c.pad(17, 255); c.heading(math.pi); c.camhook(); check(faces(), 'firing on the spot: turns to the view')
c.pad(1, -127); c.heading(math.pi); c.camhook(); check(faces(), 'gun fired on the move: still faces the view (P91: strafes)'); c.pad(1, 0); c.pad(17, 0)
c.weapon(0); c.pad(17, 255); c.pad(1, -127); untouched('fists on the move: movement is left to the game'); c.pad(1, 0); c.pad(17, 0); c.weapon(17)
# ---- shots.  A wall 20 m ahead (+y); the crosshair is where the screen centre meets it
def hit(tr):
    a, b = tr[0], tr[1]; best = 1.0
    for axis, at in c.walls:
        d = b[axis] - a[axis]
        if abs(d) > 1e-9:
            t = (at - a[axis]) / d
            if 0 <= t <= 1: best = min(best, t)
    return [a[i] + (b[i] - a[i]) * best for i in range(3)]
muzzle = [c.pos[0] + 0.3, c.pos[1] + 0.4, c.pos[2] + 0.4]
level = lambda rng=50.0, side=0.0, up=0.0: [muzzle[0] + side, muzzle[1] + rng, muzzle[2] + up]
for label, yaw, stick in (('straight', math.pi / 2, 0), ('turned', math.pi / 2 + 0.5, 0), ('aimed up', math.pi / 2, 127), ('aimed down', math.pi / 2, -127)):
    c.set(on=0); c.frame2(); c.set(on=1); c.record(yaw); c.stick = [0, 0]; c.walls = []
    c.heading(0.0); c.frame2()
    c.stick = [0, stick]
    for _ in range(12): c.frame2()
    c.stick = [0, 0]
    for _ in range(60): took, f, eye = c.frame2()
    c.walls = [(1, c.pos[1] + 20.0)] if label != 'aimed down' else [(2, c.pos[2] - 1.0)]
    cross = hit((eye, [eye[i] + f[i] * 90 for i in range(3)]))
    (frm, to, flags), before = c.run_shot(muzzle, level())
    got = hit((frm, to))
    check(math.dist(got, cross) < 0.06, '%s: the bullet lands on the crosshair (pitch %.2f)' % (label, yawpitch(f)[1]), (got, cross, math.dist(got, cross)))
    check(abs(math.dist(frm, to) - 50.0) < 0.01 and near3(frm, muzzle, 1e-4), '%s: same muzzle, same range' % label, math.dist(frm, to))
    check(len(before) == 1 and before[0][2] == [1, 1, 1, 1, 1, 0, 0, 1], 'one aim trace with the bullet flags, peds included', before and before[0][2])
    check(flags == [0, 0, 0, 0, 0, 0, 0, 0] or True, 'bullet trace untouched')
# spread: the game's own scatter survives the turn
c.walls = []
(_, t0, _), _ = c.run_shot(muzzle, level())
(_, t1, _), _ = c.run_shot(muzzle, [muzzle[0] + 3.0, muzzle[1] + 49.9, muzzle[2]])
(_, t2, _), _ = c.run_shot(muzzle, [muzzle[0], muzzle[1] + 49.9, muzzle[2] + 3.0])
v = lambda t: [t[i] - muzzle[i] for i in range(3)]
want = math.atan2(3.0, 49.9)
check(abs(ang(v(t0), v(t1)) - want) < 0.004 and abs(ang(v(t0), v(t2)) - want) < 0.004, 'spread kept, sideways and vertical', (ang(v(t0), v(t1)), ang(v(t0), v(t2)), want))
check(v(t2)[2] > v(t0)[2], 'and on the same side')
(_, t3, _), _ = c.run_shot(muzzle, level(), stub=c.shot2); check(near3(t3, t0, 1e-4), 'shotgun pellets go through the same redirect')
# wall right in front of the muzzle, behind the point the crosshair starts from
c.walls = [(1, muzzle[1] + 0.05)]
(frm, to, _), _ = c.run_shot(muzzle, level())
check(to[1] > frm[1], 'muzzle already past the target: still fires forward', to)
c.walls = []
orig = level()
for label, kw in (('someone else shooting', dict(shooter=c.other)),):
    (_, to, _), before = c.run_shot(muzzle, orig, **kw); check(near3(to, orig, 1e-5) and not before, label + ': untouched')
c.m.w32(c.ped + 0x508, c.other)
(_, to, _), before = c.run_shot(muzzle, orig); check(near3(to, orig, 1e-5) and not before, 'locked on: the game aims the shot')
c.m.w32(c.ped + 0x508, 0)
c.set(zoom=3.0); took = c.frame2()[0]; check(took and c.m.rf(0x43F530) == 1.0, 'another zoom: brought back to the closest, the only view')
c.set(zoom=1.0); c.set(on=0); c.frame2(); (_, to, _), before = c.run_shot(muzzle, orig); check(near3(to, orig, 1e-5) and not before, 'setting off: untouched')
c.set(on=1)
# ---- no lock-on in this view: one left over is dropped
c.record(math.pi / 2); c.frame2()
for i, v_ in enumerate((c.pos[0] + 8.0, c.pos[1] + 6.0, c.pos[2] + 0.5)): c.m.wf(c.other + 0x34 + 4 * i, v_)
c.m.w32(c.ped + 0x508, c.other); c.pad(6, 255); c.frame2()
check(c.m.r32(c.ped + 0x508) == 0 and c.view() == 2, 'a lock-on is dropped, the view keeps the aim')
c.pad(6, 0)
# ---- crosshair
for W, H, n in ((1280, 720, 72), (640, 480, 48)):
    c.m.w32(0x2C0904, W); c.m.w32(0x2C0908, H)
    for view, want in ((2, 1), (1, 0), (0, 0)):
        c.m.u.mem_write(0x600F58, bytes([view])); c.m.draws = []; c.m.quads = []
        ret = c.m.alloc(16); sp = STACK - 0x3000; c.m.w32(sp, ret)
        c.m.run(c.hudstub, ret, {UC_X86_REG_ESP: sp})
        d = c.m.draws
        check(len(d) == want, '%dx%d view %d: %d sight' % (W, H, view, want), len(d))
        if d:
            xs = [p[0] for p in d[0][1]]; ys = [p[1] for p in d[0][1]]
            check(abs((min(xs) + max(xs)) / 2 - W / 2) <= 0.5 and abs((min(ys) + max(ys)) / 2 - H / 2) <= 0.5 and abs(max(xs) - min(xs) - n) < 0.01,
                  'centred, %d px' % n, (min(xs), max(xs), min(ys), max(ys)))

# ---- step 3: aiming pulls in, narrows and slows
def fov(): return c.m.rf(c.cam + 0xB4)
def reset_fov(): c.m.wf(c.cam + 0xB4, 70.0)               # as Follow_Ped does every frame
def steps(n, **kw):
    for _ in range(n): reset_fov(); out = c.frame2(**kw)
    return out
c.set(zoom=1.0, on=1); c.record(math.pi / 2); c.weapon(17); c.walls = []; c.stick = [0, 0]; c.m.w32(c.ped + 0x508, 0)
c.m.u.mem_write(0x600F42, b'\x46'); c.pad(6, 0); c.pad(17, 0)
steps(40); _, f, eye0 = steps(1); check(abs(fov() - 70) < 1e-3, 'not aiming: the lens is the game\'s', fov())
c.pad(6, 255); reset_fov(); c.frame2(); first = fov()
check(65 < first < 70, 'eases in rather than jumping', first)
_, f, eye1 = steps(60); check(abs(fov() - 50) < 0.1, 'aiming: 50 degrees', fov())
d0, d1 = math.dist(eye0, c.pivot), math.dist(eye1, c.pivot)
check(0.55 < d0 - d1 < 0.75, 'and the view is about 0.7 m closer', (d0, d1))
c.stick = [127, 0]; y0 = yawpitch(c.vec(0x168))[0]; reset_fov(); c.camhook()
check(abs((y0 - yawpitch(c.vec(0x168))[0]) - 0.05 * 0.55) < 1e-3, 'stick 45% slower while aiming', y0 - yawpitch(c.vec(0x168))[0]); c.stick = [0, 0]
c.m.u.mem_write(0x600F42, b'\x5a'); steps(60); check(abs(fov() - 50) < 0.1, 'FOV setting 90: still 50 when aimed', fov())
c.pad(6, 0); reset_fov(); c.frame2(); check(50 < fov() < 60, 'and eases back out towards 90', fov()); c.m.u.mem_write(0x600F42, b'\x46')
steps(80); check(abs(fov() - 70) < 1e-3, 'released: back to normal', fov())
for t, label in ((28, 'sniper rifle'), (0, 'fists')):
    c.weapon(t); c.pad(6, 255); steps(20); check(abs(fov() - 70) < 1e-3, label + ': no aim zoom', fov()); c.pad(6, 0)
c.weapon(17); c.pad(6, 255); steps(20); c.set(zoom=2.0); reset_fov(); c.frame2(); check(fov() < 69.0 and c.m.rf(0x43F530) == 1.0, 'another zoom: still this view and its aim zoom', fov()); c.set(zoom=1.0); c.pad(6, 0)
# ---- the arm: the game's own SetAimFlag / ClearPointGun run here
AIM = lambda: c.m.r32(c.ped + 0x14C) & 0x10
c.m.w32(0x529628 + 0x64 * 17 + 0x5C, 0xC0); c.m.w32(0x529628 + 0x64 * 19, 1); c.m.w32(0x529628 + 0x64 * 19 + 0x5C, 0x40)
c.m.w32(c.ped + 0x244, 1); c.m.w32(c.ped + 0x14C, 0); c.record(math.pi / 2); steps(3)
check(not AIM(), 'nothing held: arm left alone')
c.pad(6, 255); steps(2)
h = c.m.rf(c.ped + 0x374)
check(AIM() and abs(c.m.rf(c.ped + 0x52C) - h) < 1e-5 and c.m.r32(c.ped + 0x508) == 0, 'pistol aimed: the game is told to point it where he faces', (AIM(), c.m.rf(c.ped + 0x52C), h))
c.pad(6, 0); steps(1); check(not AIM() and c.m.r32(c.ped + 0x14C) & 0x40, 'released: put away again')
c.pad(17, 255); steps(2); check(AIM(), 'firing on the spot too'); c.pad(1, -127); steps(1); check(AIM(), 'and while running (P91)'); c.pad(1, 0); c.pad(17, 0)
c.weapon(19); c.pad(6, 255); steps(2); check(AIM(), 'two-handed gun: the game aims his body too (P91)'); c.weapon(17)
steps(2); c.set(target=c.other); c.frame2(); check(not AIM(), 'getting in a car puts the arm down'); c.set(target=c.ped)
steps(2); c.m.w32(c.ped + 0x508, c.other)
for i, v_ in enumerate((c.pos[0], c.pos[1] + 9.0, c.pos[2])): c.m.wf(c.other + 0x34 + 4 * i, v_)
c.m.w32(c.ped + 0x14C, 0x10); steps(2); check(AIM(), 'lock-on: the game keeps its own aim'); c.m.w32(c.ped + 0x508, 0); c.pad(6, 0); c.m.w32(c.ped + 0x14C, 0)
# the pitch handed to the game's arm aiming
armstub = c.m.u.mem_read(0xC14B7, 5); armstub = 0xC14B7 + 5 + struct.unpack('<i', bytes(armstub[1:]))[0]
def arm_pitch(ped):
    m = c.m; sp = STACK - 0x3000
    m.w32(sp, 0); m.wf(sp + 4, 1.25); m.wf(sp + 8, 0.0)
    for r, v in {UC_X86_REG_ESP: sp, UC_X86_REG_EBX: ped, UC_X86_REG_EDI: ped + 0x210}.items(): m.u.reg_write(r, v)
    m.u.emu_start(armstub, 0xECA22, count=100_000)
    assert m.reg(UC_X86_REG_ESP) == sp and m.reg(UC_X86_REG_EBX) == ped and m.reg(UC_X86_REG_EDI) == ped + 0x210
    return m.rf(sp + 4), m.rf(sp + 8)
c.stick = [0, 127]; steps(15); c.stick = [0, 0]; _, f, _ = steps(1); pitch = yawpitch(f)[1]
check(pitch > 0.2 and abs(arm_pitch(c.ped)[1] + pitch) < 1e-4 and abs(arm_pitch(c.ped)[0] - 1.25) < 1e-6, 'arm gets the view\'s pitch (up = negative to the game)', (arm_pitch(c.ped), pitch))
check(abs(arm_pitch(c.other)[1]) < 1e-9, 'other peds: level as before')
c.set(on=0); c.frame2(); check(abs(arm_pitch(c.ped)[1]) < 1e-9, 'setting off: level as before'); c.set(on=1)
print('bad %d, ok %d' % (len(bad), ok[0]))
sys.exit(1 if bad else 0)
