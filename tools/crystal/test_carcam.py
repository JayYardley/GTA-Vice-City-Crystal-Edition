# car camera: orbit, look questions, drive-by side and direction, dot
import sys, struct, math
src = open('/tmp/w/test_p83.py').read()
exec(src.split("# ---- who gets the camera")[0])
c = Aim(); m, u = c.m, c.m.u; c.walls = []
def tgt(va): return va + 5 + struct.unpack('<i', bytes(u.mem_read(va + 1, 4)))[0]
def byte(a, v=None):
    if v is None: return u.mem_read(a, 1)[0]
    u.mem_write(a, bytes([v]))
veh, mi, col, mat = m.alloc(0x600), m.alloc(0x200), m.alloc(0x80), m.alloc(64)
def vec3(a, v):
    for i in range(3): m.wf(a + 4 * i, v[i])
def rd3(a): return [m.rf(a + 4 * i) for i in range(3)]
car = [c.pos[0], c.pos[1], c.pos[2]]
def place():
    vec3(veh + 4, (1, 0, 0)); vec3(veh + 0x14, (0, 1, 0)); vec3(veh + 0x24, (0, 0, 1)); vec3(veh + 0x34, car)
place()
u.mem_write(veh + 0x5C, struct.pack('<H', 130)); m.w32(0x381AF8 + 4 * 130, mi); m.w32(mi + 0x1C, col); m.wf(col + 0x1C, 1.0)
m.w32(mi + 0x3C, 0); vec3(mi + 0x68, (0.4, 0.2, 0.2)); m.w32(0x529628 + 0x64 * 23, 1)
def seat(on=True):
    byte(c.ped + 0x3AC, 1 if on else 0); m.w32(c.ped + 0x3A8, veh if on else 0)
    u.mem_write(0x43F560, struct.pack('<H', 18)); byte(0x43F446, 0); byte(0x43F43D, 0); byte(0x600F40, 4)
    m.wf(0x43F554 + 0xB4, 70.0); u.mem_write(0x4410D4, b'\0\0')
def game_matrix():
    """what the game's car camera leaves: 8 m behind, 2.2 above the pivot-to-be, looking north"""
    for i, v in enumerate((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, car[0], car[1] - 8.0, car[2] + 3.0, 1)): m.wf(mat + 4 * i, v)
def frame(n=1, move=0.0):
    for _ in range(n):
        car[1] += move; place(); game_matrix(); m.wf(0x373954, 1.0)
        ebp = STACK - 0x1000; sp = STACK - 0x3000
        for r, v in {UC_X86_REG_ESP: sp, UC_X86_REG_EBP: ebp, UC_X86_REG_EBX: mat}.items(): u.reg_write(r, v)
        u.emu_start(tgt(0x81721), 0x81B51, count=3_000_000)
        assert m.reg(UC_X86_REG_EIP) == 0x81B51 and m.reg(UC_X86_REG_EBX) == mat and m.reg(UC_X86_REG_ESP) == sp
def heading(): f = rd3(mat + 16); return math.degrees(math.atan2(f[1], f[0]))
def eye(): return rd3(mat + 48)
def stick(x=0, y=0): c.pad(2, x); c.pad(3, y)
m.w32(0x52A4B8 + 4 * 24, 19)          # drive-by fire on the right stick click, as the game has it
def trigger(on): c.pad(19, 255 * on)
def turn_to(deg):
    """from straight behind, push the stick until the view is about deg off the nose (positive = right)"""
    seat(False); frame(); seat(); frame()
    for _ in range(200):
        d = 90 - heading() if 'heading' else 0
        d = (90 - heading() + 180) % 360 - 180
        if abs(d - deg) < 2: break
        stick(127 if deg > d else -127, 0); frame(); 
    stick(); return (90 - heading() + 180) % 360 - 180

seat(False); frame(); game = rd3(mat + 48)
check(rd3(mat + 48) == game and byte(0x670F18) == 0, 'on foot: the camera is left alone')
seat(); frame(); base = eye()
check(abs(heading() - 90) < 1e-3 and math.dist(base, (car[0], car[1] - 8, car[2] + 3)) < 1e-3, 'stick untouched: exactly the game camera')
stick(127, 0); frame(8); stick()
check(heading() < 80, 'stick right: the view swings round to the right', heading())
check(abs(math.dist(eye()[:2], car[:2]) - 8) < 0.05 and eye()[0] < car[0] - 0.5, 'it circles the car', eye())
h = heading(); frame(200)
check(abs(heading() - h) < 1e-3, 'standing still: it stays where you put it', heading() - h)
stick(127, 0); frame(2); stick(); h = heading(); frame(20, 0.5); check(abs(heading() - 90) > abs(90 - h) * 0.2, 'at speed: not back inside half a second', heading())
frame(60, 0.5); check(abs(heading() - 90) < 1.0, 'and then swings back behind', heading())
h0 = turn_to(90); frame(45, 0.1)
check(abs(((90 - heading() + 180) % 360 - 180) - h0) < 1e-3, 'crawling: waits a full second', heading())
stick(0, 127); frame(10); stick(); up = eye()[2]; turn = math.asin(rd3(mat + 16)[2])
seat(False); frame(); seat(); stick(0, -127); frame(10); stick()
check(math.asin(rd3(mat + 16)[2]) != turn and abs(eye()[2] - up) > 0.3, 'the stick tilts up and down', (up, eye()[2]))
seat(False); frame(); seat(); c.walls = [(0, car[0] - 3.0)]; stick(127, 0); frame(14); stick()
check(eye()[0] > car[0] - 3.0, 'a wall: the eye comes in front of it', eye()[0] - car[0]); c.walls = []

# ---- the camera's look questions
def ask(va, game):
    hit = []; ret = m.alloc(16); sp = STACK - 0x3000; m.w32(sp, ret)
    h = u.hook_add(UC_HOOK_CODE, lambda *a: (hit.append(1), m.ret(1)), begin=game, end=game)
    u.reg_write(UC_X86_REG_ESP, sp); u.reg_write(UC_X86_REG_EAX, 0x1234); u.reg_write(UC_X86_REG_ESI, 7)
    u.emu_start(tgt(va), ret, count=1_000_000); u.hook_del(h)
    return len(hit), m.reg(UC_X86_REG_EAX) & 0xFFFF, m.reg(UC_X86_REG_ESI)
for va, game_fn, name in ((0x7325A, 0x1548B1, 'behind'), (0x73284, 0x15496D, 'left'), (0x7329C, 0x1549BB, 'right')):
    seat(); check(ask(va, game_fn) == (0, 0, 7), 'look %s: no, while the stick orbits' % name, ask(va, game_fn))
    seat(False); check(ask(va, game_fn)[0] == 1, 'look %s: the game asks as usual otherwise' % name)
seat(); byte(0x600F40, 0); check(ask(0x73284, 0x15496D)[0] == 1, 'vanilla camera: untouched')
frame(); check(abs(heading() - 90) < 1e-3, 'vanilla camera: the view is the game\'s')

# ---- drive-by: side, dot, direction
def gun(left=0, right=0):
    ret = m.alloc(16); sp = STACK - 0x3000; ebp = STACK - 0x1000; m.w32(sp, ret)
    byte(ebp - 0xC, left); byte(ebp - 1, right)
    for r, v in {UC_X86_REG_ESP: sp, UC_X86_REG_EBP: ebp, UC_X86_REG_EDI: c.ped}.items(): u.reg_write(r, v)
    u.emu_start(tgt(0x172126), ret, count=1_000_000)
    assert m.reg(UC_X86_REG_EAX) == m.r32(c.ped + 0x3A8)
    return byte(ebp - 0xC), byte(ebp - 1)
def bike(left=0, right=0):
    ret = m.alloc(16); sp = STACK - 0x3000; ebp = STACK - 0x1000; m.w32(sp, ret)
    byte(ebp - 5, left); byte(ebp - 1, right)
    u.reg_write(UC_X86_REG_ESP, sp); u.reg_write(UC_X86_REG_EBP, ebp)
    stop = []
    h = u.hook_add(UC_HOOK_CODE, lambda uc, a, sz, v: (stop.append(a), uc.emu_stop()) if a in (ret, 0x17242C) else None)
    u.emu_start(tgt(0x1723E0), 0, count=1_000_000); u.hook_del(h)
    assert m.reg(UC_X86_REG_ESP) == sp + 4
    return stop[0] == 0x17242C, byte(ebp - 5), byte(ebp - 1)
c.weapon(23); trigger(0); seat(); frame()
check(gun() == (0, 0) and bike() == (False, 0, 0), 'view ahead: no side')
r = turn_to(90); frame()
check(gun() == (0, 1) and bike() == (False, 0, 1), 'looking right: fires from the right', (r, gun()))
check(byte(0x670F18) == 0, 'no dot while only driving')
trigger(1); frame()
dx, dy = m.rf(0x670F10), m.rf(0x670F14)
check(byte(0x670F18) == 255 and abs(dx) < 0.1 and abs(dy) < 0.3, 'firing: the dot, mid-screen', (byte(0x670F18), dx, dy))
trigger(0); frame(40); check(0 < byte(0x670F18) < 255, 'it stays a moment after, fading', byte(0x670F18)); frame(15); check(byte(0x670F18) == 0, 'then goes')
c.weapon(17); trigger(1); frame(); check(byte(0x670F18) == 0, 'a pistol in hand: no dot'); c.weapon(23); trigger(0)
r = turn_to(-90); frame(); check(gun() == (1, 0) and bike() == (True, 1, 0), 'looking left: fires from the left', (r, gun()))
def aim(view_deg, side):
    r = turn_to(view_deg); frame()
    frm, to, ret = m.alloc(16), m.alloc(16), m.alloc(16); sp = STACK - 0x3000
    vec3(frm, car); vec3(to, (car[0] + side * 25, car[1], car[2] - 0.5))
    for i, v in enumerate((ret, c.ped, veh, to)): m.w32(sp + 4 * i, v)
    h = u.hook_add(UC_HOOK_CODE, lambda *a: m.ret(0), begin=0x17161B, end=0x17161B)
    u.reg_write(UC_X86_REG_ESP, sp); u.reg_write(UC_X86_REG_EBX, frm); u.reg_write(UC_X86_REG_EBP, STACK - 0x1000)
    u.emu_start(tgt(0x170A70), ret, count=1_000_000); u.hook_del(h)
    d = [a - b for a, b in zip(rd3(to), rd3(frm))]
    return (90 - math.degrees(math.atan2(d[1], d[0])) + 180) % 360 - 180, math.hypot(*d[:2]), d[2], r
for want, side in ((40, 1), (90, 1), (140, 1), (-40, -1), (-140, -1)):
    got, length, z, r = aim(want, side)
    check(abs(got - r) < 0.5 and abs(length - 25) < 0.01 and abs(z + 0.5) < 0.01, 'bullets follow a view %d off the nose' % want, (got, r, length, z))
seat(False); frame(); seat(); frame()
d = aim(0, 1); check(abs(d[0] - 90) < 0.01, 'view ahead: the game aims them', d[0])
print('done')
