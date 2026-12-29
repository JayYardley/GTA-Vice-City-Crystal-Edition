# P91: over-the-shoulder finished: strafe/backpedal animations and movement, flame and thrown weapons follow the pitch,
# the view rises over his head when squeezed
import sys, struct, math
src = open('/tmp/w/test_p83.py').read()
exec(src.split("# ---- who gets the camera")[0].replace("exec(src.split", "exec(src.split", 1))
m, u = c.m, c.m.u
m.w32(TABLE + 4 * 5, 0); m.w32(TABLE + 4 * 6, 1)          # walk across / up-down: the left stick
def tgt(va): return va + 5 + struct.unpack('<i', bytes(u.mem_read(va + 1, 4)))[0]
group, move, flame, throw = tgt(0xEECD7), tgt(0xC1CB8), tgt(0x16FA26), tgt(0x16963D)
def w(t, kind): c.weapon(t); m.w32(0x529628 + 0x64 * t, kind)
for t, k in ((17, 1), (30, 2), (31, 3), (33, 1), (11, 0), (12, 2), (19, 1), (34, 2)): m.w32(0x529628 + 0x64 * t, k)
calls = []
u.hook_add(UC_HOOK_CODE, lambda *a: (calls.append('game'), m.ret(0)), begin=0xF108B, end=0xF108B)
def reapply(*a):
    calls.append(('reapply', m.arg(0))); m.ret(0); u.reg_write(UC_X86_REG_ESP, m.reg(UC_X86_REG_ESP) + 4)
u.hook_add(UC_HOOK_CODE, reapply, begin=0xEF22B, end=0xEF22B)
def stick(x, y): c.pad(0, x); c.pad(1, y)
def run_group(ped=None):
    calls.clear(); ped = c.ped if ped is None else ped
    ret = m.alloc(16); sp = STACK - 0x3000; m.w32(sp, ret)
    regs = {UC_X86_REG_ESP: sp, UC_X86_REG_EBP: STACK - 0x1000, UC_X86_REG_EBX: ped, UC_X86_REG_ECX: ped, UC_X86_REG_EAX: 5,
            UC_X86_REG_EDX: 6, UC_X86_REG_ESI: 0x441058, UC_X86_REG_EDI: 8}
    for r, v in regs.items(): u.reg_write(r, v)
    m.run(group, ret, {UC_X86_REG_ESP: sp})
    assert m.reg(UC_X86_REG_EBX) == ped and m.reg(UC_X86_REG_ESI) == 0x441058 and m.reg(UC_X86_REG_EDI) == 8
    return m.r32(ped + 0x1F4), list(calls)
def aimframe(aim=1, fire=0):
    c.pad(6, 255 * aim); c.pad(17, 255 * fire); c.camhook()

c.set(on=1, zoom=1.0); m.w32(c.ped + 0x244, 1); m.w32(c.ped + 0x508, 0); c.record(math.pi / 2)
w(17, 1); c.camhook(); m.w32(c.ped + 0x1F4, 32); stick(0, 127); aimframe(0, 0)
g, k = run_group(); check(k == ['game'] and g == 32, 'nothing held: the game picks the animations', k)
aimframe()
for label, x, y, want in (('back', 0, 127, 52), ('left', -127, 0, 53), ('right', 127, 0, 54), ('back-left (135)', -90, 90, 52),
                          ('forward-left (60)', -110, -64, 53)):
    stick(x, y); g, k = run_group()
    check(g == want and 'game' not in k, 'pistol, stick %s: group %d' % (label, want), (g, k))
g, k = run_group(); check(k == [], 'same direction again: nothing reapplied', k)
for label, x, y in (('forward', 0, -127), ('forward-right (30)', 60, -110), ('centred', 0, 0)):
    stick(x, y); g, k = run_group(); check(k == ['game'], 'stick %s: the game\'s own group' % label, k)
m.w32(c.ped + 0x1F4, 32); stick(0, 127)
g, k = run_group(); check(('reapply', c.ped) in k, 'a change reapplies the move animations for him', k)
for t, kind, base, label in ((30, 2, 55, 'rocket launcher'), (31, 3, 58, 'flamethrower'), (33, 1, 58, 'minigun')):
    w(t, kind); aimframe()
    got = []
    for x, y in ((0, 127), (-127, 0), (127, 0)): stick(x, y); got.append(run_group()[0])
    check(got == [base, base + 1, base + 2], label + ': its own back/left/right', got)
for t, kind, label in ((0, 0, 'fists'), (11, 0, 'chainsaw'), (34, 2, 'detonator')):
    w(t, kind); aimframe(); stick(0, 127); g, k = run_group(); check(k == ['game'], label + ': no strafing', k)
w(17, 1); aimframe(); stick(0, 127)
g, k = run_group(c.other); check(k == ['game'], 'other peds: untouched', k)
m.w32(c.ped + 0x508, c.other); aimframe(); g, k = run_group(); check(m.r32(c.ped + 0x508) == 0 and g == 52, 'a lock-on is dropped: he strafes', (g, k))
c.set(on=0); c.frame2(); aimframe(); g, k = run_group(); check(k == ['game'], 'setting off: the game\'s own', k); c.set(on=1)
aimframe(); c.set(target=c.other); c.frame2(); g, k = run_group(); check(k == ['game'], 'in a car: the game\'s own', k); c.set(target=c.ped)
# held on through the end of a throw or burst
w(12, 2); c.camhook(); m.w32(c.ped + 0x244, 16); c.heading(math.pi); aimframe(0, 0)
check(abs(m.rf(c.ped + 0x374) - math.pi) > 0.5, 'attack still running with the button released: still faces the view')
m.w32(c.ped + 0x244, 1); c.heading(math.pi); aimframe(0, 0); check(abs(m.rf(c.ped + 0x374) - math.pi) < 1e-5, 'attack over: the game turns him again')

# ---- the game's own movement code, with our gate in front of it
def game_move(x, y):
    """CPed::UpdatePosition from the camera test to the new walking velocity"""
    stick(x, y)
    ebp = STACK - 0x800; sp = STACK - 0x3000
    mv = c.ped + 0x36C
    m.wf(mv, 0.0); m.wf(mv + 4, 1.0)                      # the animation says: 1 unit forward
    for r, v in {UC_X86_REG_ESP: sp, UC_X86_REG_EBP: ebp, UC_X86_REG_ESI: c.ped, UC_X86_REG_EDI: mv}.items(): u.reg_write(r, v)
    stop = []
    h = u.hook_add(UC_HOOK_CODE, lambda uc, a, sz, d: (stop.append(a), uc.emu_stop()) if a in (0xC1D94, 0xC1F01) else None)
    u.emu_start(0xC1CA6, 0xFFFFFFF0, count=200_000); u.hook_del(h)
    return stop[0], m.rf(mv), m.rf(mv + 4)
w(17, 1); m.w32(c.ped + 0x50, (m.r32(c.ped + 0x50) & ~7) | 3); m.w32(c.ped + 0x3D4, 0); m.w32(c.ped + 0x244, 1)
c.record(math.pi / 2); c.camhook(); aimframe()
at, mx, my = game_move(0, 127)
h = m.rf(c.ped + 0x374); fwd = (-math.sin(h), math.cos(h))
check(at == 0xC1D94 and abs(mx + fwd[0]) < 0.01 and abs(my + fwd[1]) < 0.01, 'stick back: he moves backwards, away from where he faces', (hex(at), mx, my, fwd))
at, mx, my = game_move(80, -80)
want = (-math.sin(h - math.radians(45)), math.cos(h - math.radians(45)))    # stick up-right of the view
check(abs(mx - want[0]) < 0.03 and abs(my - want[1]) < 0.03, 'diagonal: moves that way while facing the view', (mx, my))
aimframe(0, 0); at, mx, my = game_move(0, 127)
check(at == 0xC1F01 and abs(my - 1.0) < 1e-5, 'nothing held: the movement code is skipped as before', (hex(at), mx, my))

# ---- flamethrower
w(31, 3); c.record(math.pi / 2); c.camhook(); c.stick = [0, 127]
for _ in range(12): c.camhook()
c.stick = [0, 0]; c.camhook(); pitch = yawpitch(c.vec(0x168))[1]
def run_flame(shooter):
    ebp = STACK - 0x800; sp = STACK - 0x3000; ret = m.alloc(16)
    d = (0.3, 0.4, 0.0); src_ = (1.0, 2.0, 3.0)
    for i in range(3): m.wf(ebp - 0xC + 4 * i, d[i])
    m.w32(sp, ret); m.w32(sp + 4, shooter)
    for i in range(3): m.wf(sp + 8 + 4 * i, src_[i]); m.wf(sp + 20 + 4 * i, src_[i] + d[i])
    seen = []
    h = u.hook_add(UC_HOOK_CODE, lambda uc, a, sz, v: (seen.append(a), uc.emu_stop()), begin=0x169D3C, end=0x169D3C)
    for r, v in {UC_X86_REG_ESP: sp, UC_X86_REG_EBP: ebp, UC_X86_REG_EAX: 31, UC_X86_REG_ECX: shooter}.items(): u.reg_write(r, v)
    u.emu_start(flame, 0xFFFFFFF0, count=200_000); u.hook_del(h)
    assert seen and m.reg(UC_X86_REG_ESP) == sp and m.reg(UC_X86_REG_ECX) == shooter and m.r32(sp) == ret
    return [m.rf(ebp - 0xC + 4 * i) for i in range(3)], [m.rf(sp + 20 + 4 * i) - src_[i] for i in range(3)]
d, t = run_flame(c.ped)
check(pitch > 0.2 and abs(math.atan2(d[2], math.hypot(d[0], d[1])) - pitch) < 1e-3 and abs(math.dist(d, (0, 0, 0)) - 0.5) < 1e-3,
      'flame tilts with the view, same length', (d, pitch))
check(near3(d, t, 1e-4), 'and its damage point goes with the particles', (d, t))
d, t = run_flame(c.other); check(near3(d, (0.3, 0.4, 0.0), 1e-6) and near3(t, d, 1e-6), 'another ped\'s flame: level', d)

# ---- thrown weapons
def run_throw(thrower, kind, v):
    ebp = STACK - 0x800; sp = STACK - 0x3000; ret = m.alloc(16)
    obj = m.alloc(0x200); slot = m.alloc(16); m.w32(slot, obj); m.w32(ebp - 0xC, slot); m.w32(ebp + 8, thrower); m.w32(ebp + 0xC, kind)
    for i in range(3): m.wf(obj + 0x70 + 4 * i, v[i])
    m.w32(sp, ret)
    for r, val in {UC_X86_REG_ESP: sp, UC_X86_REG_EBP: ebp, UC_X86_REG_EBX: 0x1234, UC_X86_REG_ESI: 0, UC_X86_REG_EAX: 0}.items(): u.reg_write(r, val)
    m.run(throw, ret, {UC_X86_REG_ESP: sp})
    assert m.reg(UC_X86_REG_ESI) == slot and m.reg(UC_X86_REG_EAX) == obj and m.reg(UC_X86_REG_EBX) == 0x1234
    return [m.rf(obj + 0x70 + 4 * i) for i in range(3)]
v0 = (0.0, 0.30, 0.18)
el = lambda v: math.atan2(v[2], math.hypot(v[0], v[1]))
for kind in (12, 13, 14, 15):
    v = run_throw(c.ped, kind, v0)
    check(abs(el(v) - min(1.35, el(v0) + pitch)) < 1e-3 and abs(math.dist(v, (0, 0, 0)) - math.dist(v0, (0, 0, 0))) < 1e-4 and abs(v[0]) < 1e-6,
          'weapon %d: thrown higher by the view\'s pitch, same speed and direction' % kind, v)
check(near3(run_throw(c.other, 12, v0), v0, 1e-6), 'another ped\'s grenade: untouched')
check(near3(run_throw(c.ped, 16, v0), v0, 1e-6), 'a rocket: untouched')
check(near3(run_throw(c.ped, 12, (0, 0, 0)), (0, 0, 0), 1e-9), 'a dropped grenade: untouched')
c.set(on=0); c.frame2(); check(near3(run_throw(c.ped, 12, v0), v0, 1e-6), 'setting off: untouched'); c.set(on=1)

# ---- squeezed against walls
def eye_after(walls):
    c.set(on=1); w(17, 1); c.pad(6, 0); c.pad(17, 0); stick(0, 0); c.record(math.pi / 2); c.walls = walls
    for _ in range(80): took, f, eye = c.frame2()
    return eye
free = eye_after([])
tight = eye_after([(1, c.pos[1] - 0.3)])                          # a wall 30 cm behind him
check(free[2] - c.pos[2] < 0.7, 'open ground: the usual height', free[2] - c.pos[2])
check(tight[2] - c.pos[2] > 0.95, 'back to a wall: the view rises over his head', tight[2] - c.pos[2])
low = eye_after([(1, c.pos[1] - 0.3), (2, c.pos[2] + 0.95)])      # ... under a low ceiling
check(low[2] - c.pos[2] < 0.80, 'but stays under a low ceiling', low[2] - c.pos[2])
print('bad %d, ok %d' % (len(bad), ok[0]))
sys.exit(1 if bad else 0)
