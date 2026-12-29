# the shoulder view's extras: aim assist, heavy guns, free legs, only view on foot, no lock-on, sprint fling, reticles
import sys, struct, math
src = open('/tmp/w/test_p83.py').read()
exec(src.split("# ---- who gets the camera")[0])
c = Aim(); m, u = c.m, c.m.u; c.walls = []
def tgt(va): return va + 5 + struct.unpack('<i', bytes(u.mem_read(va + 1, 4)))[0]
walk = [0, 0]
for i, va in enumerate((0x94078, 0x940A0)):
    u.hook_add(UC_HOOK_CODE, lambda uc, a, sz, i: m.ret(walk[i] & 0xFFFF), i, va, va)
for t, kind, rng in ((17, 1, 30.0), (19, 1, 40.0), (26, 1, 90.0), (30, 2, 55.0), (31, 3, 5.0), (32, 1, 90.0), (24, 1, 45.0)):
    m.w32(0x529628 + 0x64 * t, kind); m.wf(0x52962C + 0x64 * t, rng)
def byte(a, v=None):
    if v is None: return u.mem_read(a, 1)[0]
    u.mem_write(a, bytes([v]))
check(byte(0x670F0C) == 4 and byte(0x670F0D) == 2, 'defaults: assist 4, crystal reticle', (byte(0x670F0C), byte(0x670F0D)))

# ---- ped pool
pool, peds, flags = m.alloc(16), m.alloc(0x6D8 * 3), m.alloc(16)
m.w32(pool, peds); m.w32(pool + 4, flags); m.w32(pool + 8, 3); m.w32(0x3CFCBC, pool)
u.mem_write(flags, b'\x00\x80\x80'); foe = peds
def put(dist, side, dz=0.0):
    """a person that far ahead of the player (the view looks along +y), that far to the right"""
    for i, v in enumerate((c.pos[0] + side, c.pos[1] + dist, c.pos[2] + dz)): m.wf(foe + 0x34 + 4 * i, v)
    m.w32(foe + 0x244, 1); byte(foe + 0x3AC, 0); m.w32(foe + 0x184, 0); m.w32(foe + 0x508, 0); m.w32(foe + 0x164, 0)
def stick(x=0, y=0): c.stick = [x, y]
def fresh(assist=10, gun=17, aim=1, fire=0):
    """view settled, looking straight up the y axis"""
    u.mem_write(0x600F58, b'\0'); c.weapon(gun); byte(0x670F0C, assist); stick(); walk[:] = [0, 0]
    c.record(math.pi / 2); c.pad(6, 255 * aim); c.pad(17, 255 * fire)
    for _ in range(60): c.frame2()
def yaw(): f = c.vec(0x168); return math.atan2(f[1], f[0])
def steps(n=1):
    for _ in range(n): c.frame2()

# ---- aim assist
u.mem_write(flags, b'\x80\x80\x80'); fresh(); y0 = yaw()
u.mem_write(flags, b'\x00\x80\x80'); put(12.0, 1.0); steps(30)
check(abs(yaw() - y0) < 1e-5, 'sticks still, standing: the aim never moves by itself', yaw() - y0)
walk[:] = [0, -127]; steps(30); d = yaw() - y0
check(d < -0.01, 'walking: the view leans towards the person on the right', d)
walk[:] = [0, 0]
def turn(x, n=10, **kw):
    fresh(**kw); a = yaw(); stick(x, 0); steps(n); stick(); return yaw() - a
u.mem_write(flags, b'\x80\x80\x80'); plain = turn(60, 3)
u.mem_write(flags, b'\x00\x80\x80'); put(12.0, 0.0); on_target = turn(60, 3)
check(plain < 0 and abs(on_target) < abs(plain) * 0.8, 'the stick drags over a person', (on_target, plain))
u.mem_write(flags, b'\x80\x80\x80'); away = turn(-60)
u.mem_write(flags, b'\x00\x80\x80'); put(12.0, 0.6); a2 = turn(-60)
check(a2 > 0 and a2 <= away + 1e-6, 'turning away: nothing pulls against the stick', (a2, away))
def leans(**kw):
    fresh(**kw); a = yaw(); walk[:] = [0, -127]; steps(20); walk[:] = [0, 0]; return abs(yaw() - a) > 0.005
put(12.0, 1.0); check(leans(), 'assist on a living person')
check(not leans(assist=0), 'assist 0: nothing')
check(not leans(aim=0, fire=1), 'hip fire: nothing')
for label, off, val in (('dead', 0x244, 55), ('dying', 0x244, 54), ('in a car', 0x3AC, 1), ('following you', 0x184, None)):
    put(12.0, 1.0)
    if label == 'in a car': byte(foe + off, val)
    else: m.w32(foe + off, c.ped if val is None else val)
    check(not leans(), label + ': left alone')
put(60.0, 4.0); check(not leans(), 'beyond 35 m: left alone')
put(12.0, 3.0); check(not leans(), 'well off the crosshair: left alone')
put(12.0, 1.0); c.walls = [(1, c.pos[1] + 6.0)]; check(not leans(), 'behind a wall: left alone'); c.walls = []
u.mem_write(flags, b'\x80\x80\x80')

# ---- the only view on foot, no lock-on
fresh(); c.set(zoom=3.0); steps(); check(m.rf(0x43F530) == 1.0 and c.view() == 2, 'another zoom is brought back to the closest')
def stub_call(va, game, ebx):
    st = tgt(va); hit = []
    ret = m.alloc(16); sp = STACK - 0x3000; m.w32(sp, ret); m.w32(sp + 4, 0x1234)
    h = u.hook_add(UC_HOOK_CODE, lambda *a: (hit.append(m.r32(m.reg(UC_X86_REG_ESP) + 4)), m.ret(1), u.reg_write(UC_X86_REG_ESP, m.reg(UC_X86_REG_ESP) + 4)), begin=game, end=game)
    u.reg_write(UC_X86_REG_ESP, sp); u.reg_write(UC_X86_REG_EBX, ebx); u.reg_write(UC_X86_REG_EAX, 77)
    u.emu_start(st, ret, count=1000); u.hook_del(h)
    assert m.reg(UC_X86_REG_ESP) == sp + 8, 'stack'
    return hit, m.reg(UC_X86_REG_EAX)
fresh()
check(stub_call(0xF0B5F, 0xF116B, c.ped)[0] == [], 'shoulder view: the game does not look for a lock-on')
check(stub_call(0xF0B5F, 0xF116B, c.other)[0] == [0x1234], 'other peds: it does')
c.set(on=0); steps(); check(stub_call(0xF0B5F, 0xF116B, c.ped)[0] == [0x1234], 'view off: lock-on as before')
check(stub_call(0x7D102, 0x942DB, c.ped)[0] == [0x1234], 'view off: the view button works')
c.set(on=1); r = stub_call(0x7D102, 0x942DB, c.ped)
check(r == ([], 0), 'view on: the view button does nothing on foot', r)
c.set(flags=0); check(stub_call(0x7D102, 0x942DB, c.ped)[0] == [0x1234], 'vanilla camera: it works'); c.set(flags=4)

# ---- heavy guns and free legs
m.w32(0x3CFAE0, 0x20); clump = m.alloc(0x40); head = m.alloc(8); m.w32(c.ped + 0x4C, clump); m.w32(clump + 0x20, head)
def seq(name):
    s = m.alloc(0x40); u.mem_write(s + 8, name.encode() + b'\0'); return s
def assoc(flag, anim, names=(), speed=1.0):
    a, nodes = m.alloc(0x40), m.alloc(0x1C * 8 + 4)
    u.mem_write(a + 0xC, struct.pack('<h', len(names))); m.w32(a + 0x10, nodes); m.w32(a + 0x14, 0x111111)
    m.wf(a + 0x24, speed)
    u.mem_write(a + 0x2C, struct.pack('<h', anim)); u.mem_write(a + 0x2E, struct.pack('<H', flag))    # apart: 1.1's runner reads 4 bytes as an address
    for i, n in enumerate(names): m.w32(nodes + 0x1C * i + 0x14, seq(n))
    return a, nodes, names
run_ = assoc(0x20, 1); start = assoc(0x00, 5); gunfire = assoc(0x10, 60, ('Root', 'Pelvis', 'L Thigh', 'R Calf', 'L Foot', 'Spine', 'Head'))
chain = [run_, start, gunfire]
m.w32(head, chain[0][0] + 4)
for x, y in zip(chain, chain[1:] + [None]): m.w32(x[0] + 4, y[0] + 4 if y else 0)
def speed(a): return round(m.rf(a[0] + 0x24), 4)
def kept(): return [n for i, n in enumerate(gunfire[2]) if m.r32(gunfire[1] + 0x1C * i + 0x14)]
ALL = list(gunfire[2])
def move(gun, aim=1, fire=0, go=True):
    c.weapon(gun); c.pad(6, 255 * aim); c.pad(17, 255 * fire); walk[:] = [0, -127] if go else [0, 0]; steps(3)
    return speed(run_)
byte(0x670F0C, 0)
for gun, want, label in ((19, 0.56, 'shotgun'), (26, 0.6, 'M4'), (32, 0.48, 'M60'), (30, 0.4, 'rocket launcher'), (24, 0.8, 'SMG'), (17, 0.8, 'pistol')):
    s = move(gun); check(abs(s - want) < 1e-3 and speed(start) == s and speed(gunfire) == 1.0, '%s aimed: strafes at %.2f' % (label, want), (s, speed(start), speed(gunfire)))
check(abs(move(19, aim=0, fire=1) - 0.7) < 1e-3, 'shotgun from the hip: 0.70')
check(move(31, aim=0, fire=1) == 1.0, 'flamethrower from the hip: unchanged')
move(19); check(kept() == ['Spine', 'Head'], 'strafing: the gun\'s animation gives up the legs', kept())
move(19, go=False); check(kept() == ALL and speed(run_) == 1.0, 'standing: legs and speed put back', (kept(), speed(run_)))
move(19); move(19, aim=0, fire=0); check(kept() == ALL and speed(run_) == 1.0, 'let go: put back')
move(19); m.wf(run_[0] + 0x24, 0.9); s = move(19); check(abs(s - 0.9 * 0.56) < 1e-3, 'the game changing a speed is respected', s)
move(19, aim=0); check(speed(run_) == 0.9, 'and put back to its own', speed(run_)); m.wf(run_[0] + 0x24, 1.0)
move(19); c.set(on=0); steps(); check(kept() == ALL and speed(run_) == 1.0, 'view switched off: everything put back', (kept(), speed(run_))); c.set(on=1)
move(19); c.set(target=c.other); steps(); c.set(target=c.ped)
u.mem_write(0x600F58, b'\0'); walk[:] = [0, 0]; c.pad(6, 0); steps(2); check(kept() == ALL and speed(run_) == 1.0, 'after a car or cutscene: put back', (kept(), speed(run_)))
m.w32(c.ped + 0x4C, 0)

# ---- the flamethrower sweeps faster than other guns under LT
def aimed(gun):
    fresh(assist=0, gun=gun); a = yaw(); stick(80, 0); steps(10); stick(); return yaw() - a
p, f = aimed(17), aimed(31)
check(f < p < 0, 'flamethrower aim keeps more turning speed', (f, p))
c.pad(6, 0)

# ---- sprint fling
g, s = tgt(0xC56CF), tgt(0xC43D7)
def stub(st, reg, ts, start):
    ret = m.alloc(16); sp = STACK - 0x3000; m.w32(sp, ret); m.wf(0x373954, ts)
    u.reg_write(UC_X86_REG_ESP, sp); u.reg_write(reg, struct.unpack('<I', struct.pack('<f', start))[0])
    u.reg_write(UC_X86_REG_EFLAGS, 0x246); u.emu_start(st, ret, count=100)
    assert u.reg_read(UC_X86_REG_EFLAGS) & 0x8D5 == 0x44, 'flags %X' % u.reg_read(UC_X86_REG_EFLAGS)
    return struct.unpack('<f', struct.pack('<I', u.reg_read(reg) & 0xFFFFFFFF))[0]
for fps, ts, shove in ((60, 50 / 60.0, 2.0), (30, 50 / 30.0, 4.0), (20, 2.5, 4.0)):
    a = stub(g, UC_X86_REG_XMM6, ts, ts); b = stub(s, UC_X86_REG_XMM1, ts, 0.0)
    want = min(-0.15 * ts, -0.25)
    check(abs(a - want) < 1e-4 and abs(b - shove) < 1e-3, '%d FPS: ground reach %.3f, shove %.1f' % (fps, want, shove), (a, b))

# ---- reticles
W, H = 1280, 720; m.w32(0x2C0904, W); m.w32(0x2C0908, H)
game = []
def sight(*a):
    sp = m.reg(UC_X86_REG_ESP)
    game.append(([m.rf(m.reg(UC_X86_REG_EAX) + 4 * i) for i in range(4)], m.r32(m.reg(UC_X86_REG_ECX)), m.r32(sp + 4), [m.rf(sp + 8 + 4 * i) for i in range(7)]))
    m.ret(0); u.reg_write(UC_X86_REG_ESP, m.reg(UC_X86_REG_ESP) + 0x20)
u.hook_add(UC_HOOK_CODE, sight, begin=0x125193, end=0x125193)
def cross(choice, view=2):
    byte(0x670F0D, choice); byte(0x600F58, view); m.draws = []; del game[:]
    ret = m.alloc(16); sp = STACK - 0x3000; m.w32(sp, ret); m.run(c.hudstub, ret, {UC_X86_REG_ESP: sp})
    return m.draws
def mid(d): p = [q for x in d for q in x[1]]; return (min(q[0] for q in p) + max(q[0] for q in p)) / 2, (min(q[1] for q in p) + max(q[1] for q in p)) / 2, max(q[0] for q in p) - min(q[0] for q in p)
d = cross(2); check(len(d) == 1 and abs(mid(d)[2] - 72) < 0.1 and not game, 'crystal: our ring', len(d))
d = cross(1); x, y, w = mid(d); check(len(d) == 4 and abs(x - W / 2) <= 0.5 and abs(y - H / 2) <= 0.5 and 9 < w < 12 and not game, 'dot: small, centred', (len(d), x, y, w))
d = cross(0); r = game[0] if game else None
check(len(d) == 0 and len(game) == 1 and r[0] == [W / 2 - 48, H / 2 + 48, W / 2 + 48, H / 2 - 48] and r[1] == 0xFFFFFFFF and r[2] == 0x519B58 and r[3] == [0, 1, 0, 0, 1, 1, 1],
      'vanilla: the game\'s sight, centred, its own size', r)
check(len(cross(1, view=1)) == 0 and not game, 'no gun: no mark')
byte(0x670F18, 200); m.wf(0x670F10, 0.25); m.wf(0x670F14, -0.5)
d = cross(2, view=0); x, y, w = mid(d) if d else (0, 0, 0)
check(len(d) == 4 and abs(x - W * 0.625) <= 1 and abs(y - H * 0.75) <= 1, 'drive-by dot drawn where carcam put it', (len(d), x, y))
byte(0x670F18, 0); check(len(cross(2, view=0)) == 0, 'and nothing otherwise')
def prep(choice):
    byte(0x670F0D, choice); m.draws = []
    rect, col = m.alloc(16), m.alloc(8)
    for i, v in enumerate((592.0, 408.0, 688.0, 312.0)): m.wf(rect + 4 * i, v)
    m.w32(col, 0xFFFFFFFF)
    st = tgt(0x118A1A); ret = m.alloc(16); sp = STACK - 0x3000; m.w32(sp, ret); m.w32(sp + 4, 0x519B58)
    out = []
    h = u.hook_add(UC_HOOK_CODE, lambda *a: (out.append((m.reg(UC_X86_REG_EAX), m.r32(m.reg(UC_X86_REG_ESP) + 4))), u.emu_stop()), begin=0x5DC92B, end=0x5DC92B)
    for reg, v in ((UC_X86_REG_ESP, sp), (UC_X86_REG_EAX, rect), (UC_X86_REG_ECX, col)): u.reg_write(reg, v)
    u.emu_start(st, ret, count=2_000_000); u.hook_del(h)
    eax, spr = out[0]
    return [m.rf(eax + 4 * i) for i in range(4)], spr, m.draws, eax == rect, rect
r, spr, d, same, _ = prep(0); check(same and spr == 0x519B58 and not d, 'rifle sight, vanilla: untouched')
r, spr, d, same, _ = prep(1); check(r == [640, 360, 640, 360] and len(d) == 4, 'rifle sight, dot: the game\'s shrinks away, our dot drawn', (r, len(d)))
r, spr, d, same, _ = prep(2); check(r == [640, 360, 640, 360] and spr != 0x519B58 and len(d) == 1, 'rifle sight, crystal: as before', (r, hex(spr), len(d)))
byte(0x670F0D, 2)
print('bad %d, ok %d' % (len(bad), ok[0]))
