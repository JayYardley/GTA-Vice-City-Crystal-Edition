"""The menu's switches, run against the game's own cheat routines (only text and drawing are faked).
usage: verify_cheats.py P99.xbe"""
import sys, struct
src = open('test_cheats.py').read()
exec(src[:src.index('# ---------------------------------------------------------------- opening and closing')])

def game():
    g = G(); e = g.e
    e.fn[0x117FA9] = lambda e: None                               # CHud::SetHelpMessage
    g.frame(); g.frame(L3, R3); g.frame()
    return g
def go(g, folder, label):
    while g.title() != 'CHEATS': g.tap(Bk)
    g.enter(folder); g.goto(label)
def shown(g, name):
    y = [o for o in g.ops if o[0] == 't' and o[-1] == name][0][2]
    return [o[-1] for o in g.ops if o[0] == 't' and o[6] == 'r' and abs(o[2] - y) < 2 and o[-1] in ('ON', 'OFF')]

# ---------------------------------------------------------------- every flag switch: on, off, on
for folder, label, flag, also in (
        ('Weather', 'Fast clock', 0x3CFC98, None), ('World', 'Flying cars', 0x3CFF5F, None),
        ('World', 'Flying boats', 0x3CFF65, None), ('World', 'Cars drive on water', 0x3CFF64, None),
        ('World', 'Perfect handling', 0x3CFF60, None), ('World', 'Invisible cars', 0x3CFF5E, None),
        ('World', 'Green lights', 0x3CFBA4, None), ('World', 'Aggressive drivers', 0x3CFB6C, None),
        ('World', 'Pink traffic', 0x3CFDFD, None), ('World', 'Black traffic', 0x3CFDFC, None),
        ('People', 'Pedestrians armed', 0x3CFD47, None), ('People', 'Women follow you', 0x3CFD2E, None)):
    g = game(); g.e.w8(flag, 0)
    if label == 'Women follow you': g.e.w32(0x3CFCBC, DATA + 0x7000); g.e.w32(DATA + 0x7008, 0)
    go(g, folder, label)
    seq = [(g.e.r8(flag), shown(g, label))]
    for _ in range(3): g.tap(A); seq.append((g.e.r8(flag), shown(g, label)))
    check('%s: off, on, off, on' % label, seq == [(0, ['OFF']), (1, ['ON']), (0, ['OFF']), (1, ['ON'])], seq)

# ---------------------------------------------------------------- women already following are let go
g = game(); e = g.e
POOL, FLAGS, PEDS = DATA + 0x7000, DATA + 0x7040, DATA + 0x9000
e.w32(0x3CFCBC, POOL); e.w32(POOL, PEDS); e.w32(POOL + 4, FLAGS); e.w32(POOL + 8, 4)
for i, (free, typ, leader, made) in enumerate(((0, 5, g.ped, 1), (0, 5, g.ped, 2), (0, 4, g.ped, 1), (0x80, 5, g.ped, 1))):
    p = PEDS + i * 0x6D8
    e.w8(FLAGS + i, free); e.w32(p + 0x3D4, typ); e.w32(p + 0x184, leader); e.w8(p + 0x160, made)
freed = []
e.fn[0xC802A] = lambda e: e.uc.reg_write(UC_X86_REG_EAX, 1)
e.fn[0xD3973] = lambda e: freed.append(('no objective', e.reg(UC_X86_REG_ESI)))
e.fn[0xCC57A] = lambda e: (freed.append(('wander', e.reg(UC_X86_REG_EAX))), g.retn(e, 4))
e.fn[0x3C8B9] = lambda e: e.uc.reg_write(UC_X86_REG_EAX, 3)
e.w8(0x3CFD2E, 1); go(g, 'People', 'Women follow you'); g.tap(A)
check('only the civilian woman who was following is released', [e.r32(PEDS + i * 0x6D8 + 0x184) for i in range(4)] == [0, g.ped, g.ped, g.ped])
check('and goes back to wandering', freed == [('no objective', PEDS), ('wander', PEDS)], freed)

# ---------------------------------------------------------------- weather and speed
g = game(); W3 = (0x3C2F4C, 0x3C2F54, 0x3C2F50)
w = lambda: [struct.unpack('<h', bytes(g.e.uc.mem_read(a, 2)))[0] for a in W3]
for label, v in (('Extra sunny', 4), ('Sunny', 0), ('Cloudy', 1), ('Rainy', 2), ('Foggy', 3)):
    go(g, 'Weather', label); g.tap(A)
    check('%s is forced' % label, w() == [v] * 3, w())
go(g, 'Weather', 'Normal weather'); g.tap(A)
check('normal weather releases the forced one', w()[0] == -1, w())
go(g, 'World', 'Faster game speed'); g.tap(A); g.tap(A)
go(g, 'World', 'Normal game speed'); g.tap(A); g.frame(L3, R3)
check('normal game speed comes back to 1', g.rf(TS) == 1.0, g.rf(TS))
g.frame(); g.frame(L3, R3); g.frame(); go(g, 'World', 'Slower game speed'); g.tap(A); g.frame(L3, R3)
check('slower game speed halves it', g.rf(TS) == 0.5, g.rf(TS))

# ---------------------------------------------------------------- riot, attack
def types(g, vals=None):
    if vals: 
        for i, v in enumerate(vals): g.e.w32(DATA + 0x6000 + 0x20 * i + 0x18, v)
    return [g.e.r32(DATA + 0x6000 + 0x20 * i + 0x18) for i in range(17)]
start = [(i * 0x136) & 0xFFFFE for i in range(17)]; start[3] |= 1
for label, on in (('Pedestrians riot', [0xFFFFF] * 17), ('People attack you', [v | 1 for v in start])):
    g = game(); types(g, start); go(g, 'People', label)
    check('%s starts OFF' % label, shown(g, label) == ['OFF'])
    g.tap(A); check('%s on' % label, types(g) == on and shown(g, label) == ['ON'], types(g))
    g.tap(A); check('%s off puts every kind of pedestrian back' % label, types(g) == start and shown(g, label) == ['OFF'], types(g))
    g = game(); types(g, on); go(g, 'People', label); g.tap(A)
    check('%s already in the save: says so, changes nothing' % label, types(g) == on and any('save' in t for t in g.texts()))

# ---------------------------------------------------------------- armed women
g = game(); e = g.e
for i, v in enumerate((62, 64, 0, 4, 5)): e.w32(0x485E3C + 4 * i, v)
for a in (0x128F59, 0x128FC3, 0x129568): e.fn[a] = lambda e: None
four = lambda: [e.r32(a) for a in (0x485E3C, 0x485E40, 0x485E48, 0x485E4C)]
was = four(); go(g, 'People', 'Armed women gang'); g.tap(A)
check('armed women on', four() == [0x11, 0x39, 0x1A, 0x1A] and shown(g, 'Armed women gang') == ['ON'], four())
g.tap(A); check('armed women off puts the gang back', four() == was and shown(g, 'Armed women gang') == ['OFF'], four())

# ---------------------------------------------------------------- big wheels: all of memory back as it was
g = game(); e = g.e
for a in range(0x520000, 0x525000, 4): g.wf(a, 1.5)
MI = DATA + 0xA000
for n, m in enumerate((141, 145, 207, 211)):
    e.w32(0x381AF8 + 4 * m, MI + n * 0x80); g.wf(MI + n * 0x80 + 0x40, 0.7)
for t in (0x523BB8, 0x5228D0):
    e.w8(t + 0x4A, 5); e.call(0x14E4A2, edx=t)
snap = lambda: bytes(e.uc.mem_read(0x520000, 0x5000)) + bytes(e.uc.mem_read(MI, 0x200))
before = snap(); go(g, 'World', 'Big wheels (sports cars)')
g.tap(A); after = snap()
check('big wheels changes wheels and handling', after != before and shown(g, 'Big wheels (sports cars)') == ['ON'] and abs(g.rf(MI + 0x40) - 0.91) < 1e-3)
g.tap(A); back = snap()
diff = [hex(0x520000 + i) for i in range(0x5000) if back[i] != before[i]]
check('off restores every byte', back == before and e.r8(0x3CFF66) == 0 and shown(g, 'Big wheels (sports cars)') == ['OFF'], diff[:20])
g.tap(A); check('and on again gives the same as the first time', snap() == after)
e.w8(0x3CFF66, 0); g.frame(); check('a game load clearing the flag still shows it as on', shown(g, 'Big wheels (sports cars)') == ['ON'])

# ---------------------------------------------------------------- skins, through the game's own swap routines
def skin_game():
    g = game(); e = g.e; VT = DATA + 0xB000; p = g.ped; mi = DATA + 0xB200
    g.got = []; e.w32(p, VT); e.w32(p + 0x3D4, 0); e.w32(p + 0x1F4, 7); e.w32(p + 0x3D8, DATA + 0xB400)
    e.w32(0x381AF8, mi); e.uc.mem_write(mi + 4, b'player\0')
    for off, a in ((0x18, 0xB0100), (0x0C, 0xB0200)): e.w32(VT + off, a)
    e.uc.mem_write(0xB0100, b'\xc3'); e.uc.mem_write(0xB0200, b'\xc3')
    e.fn[0xB0100] = lambda e: g.got.append('old body off')
    def setm(e):
        m = e.r32(e.reg(UC_X86_REG_ESP) + 4); g.got.append(('model', m))
        e.uc.mem_write(p + 0x5C, struct.pack('<H', m)); g.retn(e, 4)
    e.fn[0xB0200] = setm
    def special(e):
        esp = e.reg(UC_X86_REG_ESP); slot, nm = e.r32(esp + 4), e.r32(esp + 8)
        name = bytes(e.uc.mem_read(nm, 16)).split(b'\0')[0].decode(); g.got.append(('load', slot, name))
        if name != g.missing: e.uc.mem_write(mi + 4, name.encode() + b'\0'); e.w8(0x39BEB0, 1)
        else: e.w8(0x39BEB0, 0)
    g.missing = None
    e.fn[0x129042] = special
    e.fn[0x18252] = lambda e: e.uc.reg_write(UC_X86_REG_EAX, 0)
    for a, n in ((0xAA331, 'world remove'), (0xAA2BB, 'world add')):
        e.fn[a] = (lambda n: lambda e: (g.got.append(n), None)[1])(n)
    e.fn[0x128BFA] = lambda e: None
    g.model = lambda: struct.unpack('<h', bytes(e.uc.mem_read(p + 0x5C, 2)))[0]
    return g
def put_model(g, m): g.e.uc.mem_write(g.ped + 0x5C, struct.pack('<h', m))
want = lambda name: ['old body off', ('load', 0, name), 'world remove', ('model', 0), 'world add']
g = skin_game(); go(g, 'Skins', 'Lance Vance'); g.got.clear(); g.tap(A)
check('Lance: old body off, loaded, put on', g.got == want('igbuddy') and g.model() == 0, g.got)
go(g, 'Skins', 'Tommy (back to normal)'); g.got.clear(); g.tap(A)
check('back to Tommy in the outfit he had', g.got == want('player') and g.model() == 0, g.got)
put_model(g, 9); go(g, 'Skins', 'Ricardo Diaz'); g.got.clear(); g.tap(A)
check('a character goes on even after a street person', g.got == want('igdiaz') and g.model() == 0, (g.got, g.model()))
g.missing = 'igcandy'; go(g, 'Skins', 'Candy Suxxx'); g.got.clear(); g.tap(A)
check('not on the disc: Tommy instead, and says so', ('load', 0, 'player') in g.got and any('could not be loaded' in t for t in g.texts()), g.got)
g.missing = None; g.e.w8(g.ped + 0x3AC, 1); g.got.clear(); g.tap(A)
check('in a vehicle: nothing happens, and says so', not g.got and any('Get out' in t for t in g.texts()), (g.got, g.texts()))
g = skin_game(); g.models({9: ('WFYST', 0, None), 130: ('landstal', 0, 'Landstalker')}) if False else None
names = {9: 'HFYST', 17: 'WMYBU'}
for m, n in names.items():
    mi = DATA + 0xC000 + m * 0x40; g.e.w32(0x381AF8 + 4 * m, mi); g.e.uc.mem_write(mi + 4, n.encode() + b'\0')
go(g, 'Skins', 'Street people'); g.tap(A); rows = g.texts()[1:-1]; g.got.clear(); g.tap(A)
check('street people listed by plain name', len(rows) == 2 and all(r.split(',')[0] in ('Woman', 'Man') for r in rows), rows)
check('a street person goes on, and Tommy keeps his walk', g.got[0] == 'old body off' and g.got[1][0] == 'model' and g.model() in names and g.e.r32(g.ped + 0x1F4) == 7, (g.got, g.model()))
while g.title() != 'SKINS': g.tap(Bk)
g.e.uc.mem_write(DATA + 0xB200 + 4, b'igbuddy\0')                      # as after wearing a named character
seen = []
for _ in range(4):
    g.goto('Random person'); g.got.clear(); g.tap(A)
    seen.append(g.model())
    check('random person: a street person, although Tommy is no longer called "player"',
          g.got[:1] == ['old body off'] and g.got[1][0] == 'model' and g.got[1][1] == g.model() and g.model() in names, (g.got, g.model()))
check('random person: never the one he already is', all(a != b for a, b in zip(seen, seen[1:])), seen)
g.goto('Tommy (back to normal)'); g.got.clear(); g.tap(A)
check('and Tommy comes back from that too', g.got == want('player') and g.model() == 0, g.got)

# ---------------------------------------------------------------- the slow motion look
CAM, PV = 0x43F400, DATA + 0x500
def cam(g, fov=70.0, pos=(100.0, 192.0, 12.5)):
    for i, v in enumerate(pos): g.wf(CAM + 4 * i, v)
    g.wf(PV, fov); g.e.call(0x60600F, args=(CAM - 0x30, PV), max_ins=10000)
    return g.rf(PV), [g.rf(CAM + 4 * i) for i in range(3)]
def run(ms):
    for _ in range(ms // 16): g.frame()
g = game(); g.frame(L3, R3); run(900)
check('no zoom with the menu shut', cam(g) == (70.0, [100.0, 192.0, 12.5]), cam(g))
g.frame(); g.frame(L3, R3)
run(48); early = cam(g)[0]; run(640); f, p = cam(g)
import math
d0 = math.dist((100, 192, 12.5), (100, 200, 10.5)); d1 = math.dist(p, (100, 200, 10.5))
k0, k1 = math.tan(math.radians(35)), math.tan(math.radians(f / 2))
check('eases in: wider view, camera closer', 70 < early < f and 72 < f < 78 and d1 < d0, (early, f, p))
check('a dolly zoom: the player stays the same size', abs(d1 * k1 - d0 * k0) < 0.02 * d0 * k0, (d0 * k0, d1 * k1))
check('the gradient is drawn', len(g.look) >= 80, len(g.look))
g.frame(L3, R3); run(700)
check('and it all goes away afterwards', cam(g) == (70.0, [100.0, 192.0, 12.5]) and not g.look)
for W, H in ((640, 480), (1280, 720)):
    gg = G(W=W, H=H); gg.frame(); gg.frame(L3, R3)
    for _ in range(40): gg.frame()
    xs = [o[1] for o in gg.look] + [o[3] for o in gg.look]; ys = [o[2] for o in gg.look] + [o[4] for o in gg.look]
    check('gradient fits %dx%d' % (W, H), (min(xs), max(xs), min(ys), max(ys)) == (0, W, 0, H), (min(xs), max(xs), min(ys), max(ys)))
print('%d checks passed' % n_ok)
