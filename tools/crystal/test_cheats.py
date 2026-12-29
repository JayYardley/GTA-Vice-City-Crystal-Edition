"""The in-game cheat menu, run from the patched XBE with the game's own routines faked.
usage: test_cheats.py P95.xbe [ops.pkl]"""
import sys, struct, pickle
from test_legacy import *
from unicorn.x86_const import *

xbe = open(sys.argv[1], 'rb').read()
import json
S = json.load(open('cheat_sym.json'))                  # symbol addresses written by the build

CHON, CHX, CHY, CHS = 0x609FF0, 0x609FF1, 0x609FF2, 0x609FF3
PAD = 0x441058
TS = 0x37394C
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)

DATA = STACK + 0x10000

class G:
    def __init__(g, W=640, H=480, squeeze=1.0, on=1):
        e = g.e = Emu(xbe)
        g.now = 10000; g.log = []; g.ops = []; g.node = 3; g.veh = DATA + 0x8000; g.ground = None; g.strings = DATA + 0x4000
        g.names = {}
        e.w32(0x2C090C, W); e.w32(0x2C0908, H)
        g.wf(0x5D4438, squeeze); g.wf(0x52A8EC, squeeze)
        g.wf(TS, 1.0); e.w8(CHON, on); e.w8(CHS, 100)
        for i in range(17): e.w32(0x3808B0 + 4 * i, DATA + 0x6000 + 0x20 * i)      # the pedestrian types
        ped = g.ped = DATA + 0x1000
        e.w8(0x373B2C, 0); e.w32(0x2CA200, ped)
        for i, v in enumerate((100.0, 200.0, 10.0)): g.wf(ped + 0x34 + 4 * i, v)
        g.wf(ped + 0x14, 0.0); g.wf(ped + 0x18, 1.0)
        for a in (0x373924, 0x373925): e.w8(a, 0)
        e.uc.mem_write(0x3C7C98, b'\x80' * 0x4000)
        g.wf(0x3CCC98, 6.0)
        e.fn[0x19982D] = lambda e: e.uc.reg_write(UC_X86_REG_EAX, g.now)
        e.fn[0x132FD4] = g.text_get
        g.helps = []; g.names['CHEAT1'] = 'Cheat activated'
        e.fn[0x117FA9] = lambda e: (g.helps.append((g.wstr(e.r32(e.reg(UC_X86_REG_ESP) + 4)), e.r32(e.reg(UC_X86_REG_ESP) + 8),
                                                    e.r32(e.reg(UC_X86_REG_ESP) + 12), e.r32(0x39638C))), e.w32(0x39638C, 1))
        e.fn[0x1259D5] = g.rect
        e.fn[0x113D9F] = g.text
        e.fn[0x113705] = lambda e: g.log.append(('flush',))
        e.fn[0x5DCCEA] = lambda e: g.log.append(('stock popup',))
        e.fn[0x5E5B7E] = lambda e: (g.log.append(('cal input',)), e.uc.reg_write(UC_X86_REG_EAX, 0))
        e.fn[0x126D8D] = g.request
        for a, nm in ((0x128BFA, 'load'), (0x128F59, 'deletable'), (0x128FC3, 'deletable txd'), (0xAA2BB, 'world add')):
            e.fn[a] = (lambda nm: lambda e: g.log.append((nm, e.reg(UC_X86_REG_EAX))))(nm)
        e.fn[0x4F354] = g.find_node
        e.fn[0x154AAA] = lambda e: (g.log.append(('pool',)), e.uc.reg_write(UC_X86_REG_EAX, g.veh))
        e.fn[0x133180] = g.ctor('car', 8)
        e.fn[0x14456D] = g.ctor('bike', 4)
        e.fn[0x15A0BC] = g.ctor('boat', 4)
        e.hooks_ground = None
        uc = e.uc
        uc.mem_write(0xAD745, b'\xc3')
        e.fn[0xAD745] = g.find_ground

    def wf(g, a, v): g.e.uc.mem_write(a, struct.pack('<f', v))
    def rf(g, a): return struct.unpack('<f', bytes(g.e.uc.mem_read(a, 4)))[0]
    def retn(g, e, n):                                   # make the return pop n bytes, as the real routine does
        esp = e.reg(UC_X86_REG_ESP); ret = e.r32(esp)
        e.w32(esp + n, ret); e.uc.reg_write(UC_X86_REG_ESP, esp + n)
    def wstr(g, a):
        out = ''
        while True:
            c = struct.unpack('<H', bytes(g.e.uc.mem_read(a, 2)))[0]
            if not c: return out
            out += chr(c); a += 2
    def text_get(g, e):
        key = bytes(e.uc.mem_read(e.r32(e.reg(UC_X86_REG_ESP) + 4), 16)).split(b'\0')[0].decode()
        assert e.reg(UC_X86_REG_ESI) == 0x51F870
        s = g.names.get(key, key + ' missing')
        at = g.strings; e.uc.mem_write(at, (s + '\0').encode('utf-16le')); g.strings += 2 * len(s) + 2
        if g.strings > DATA + 0x7F00: g.strings = DATA + 0x4000
        e.uc.reg_write(UC_X86_REG_EAX, at); g.retn(e, 4)
    def rect(g, e):
        r = struct.unpack('<4f', bytes(e.uc.mem_read(e.reg(UC_X86_REG_EAX), 16)))
        col = bytes(e.uc.mem_read(e.reg(UC_X86_REG_ECX), 4))
        g.ops.append(('r', r[0], r[3], r[2], r[1], tuple(col)))
    def text(g, e):
        esp = e.reg(UC_X86_REG_ESP)
        x, y = g.rf(esp + 4), g.rf(esp + 8)
        align = 'r' if e.r8(0x518602) else 'c' if e.r8(0x518601) else 'l'
        g.ops.append(('t', x, y, g.rf(0x5185EC), g.rf(0x5185F0), tuple(e.uc.mem_read(0x5185E8, 4)), align,
                      g.wstr(e.reg(UC_X86_REG_EAX))))
    def request(g, e):
        esp = e.reg(UC_X86_REG_ESP); m, fl = e.r32(esp + 4), e.r32(esp + 8)
        g.log.append(('request', m, fl)); e.w8(0x39BEB0 + m * 20, g.load_state)
    load_state = 1
    def find_node(g, e):
        esp = e.reg(UC_X86_REG_ESP)
        g.log.append(('node search', g.rf(esp + 4), g.rf(esp + 8), g.rf(esp + 12), g.rf(esp + 16)))
        assert e.reg(UC_X86_REG_EDX) == 0x3DF720 and e.reg(UC_X86_REG_ECX) & 0xFF == 0
        e.uc.reg_write(UC_X86_REG_EAX, g.node & 0xFFFFFFFF); g.retn(e, 32)
    def ctor(g, kind, n):
        def f(e):
            esp = e.reg(UC_X86_REG_ESP)
            if kind == 'car': model, by, this = e.r32(esp + 4), e.r32(esp + 8), e.reg(UC_X86_REG_EAX)
            else: model, by, this = e.reg(UC_X86_REG_EAX), e.r32(esp + 4), e.reg(UC_X86_REG_EBX)
            g.log.append((kind, model, by, this)); e.uc.reg_write(UC_X86_REG_EAX, this); g.retn(e, n)
        return f
    def find_ground(g, e):
        esp = e.reg(UC_X86_REG_ESP)
        found = 0 if g.ground is None else 1
        e.w8(e.reg(UC_X86_REG_ESI), found)
        # xmm0 = x on entry, the height on return
        e.uc.reg_write(UC_X86_REG_XMM0, struct.unpack('<I', struct.pack('<f', g.ground or 0.0))[0])

    def models(g, spec):
        """spec: model id -> (key, vehicle type, shown name or None)"""
        for m, (key, typ, name) in spec.items():
            mi = DATA + 0x2000 + (m - 130) * 0x40
            g.e.w32(0x381AF8 + 4 * m, mi)
            g.e.w32(mi, 0x2A0000)
            g.e.uc.mem_write(mi + 0x32, key.encode() + b'\0')
            g.e.w32(mi + 0x3C, typ)
            if name: g.names[key] = name

    def pad(g, *down, ms=16, **analog):
        """one frame: these controls held"""
        g.now += ms
        st = [0] * 24
        for c in down: st[c] = 255
        for k, v in analog.items(): st[int(k[1:])] = v
        g.e.uc.mem_write(PAD + 0x18, struct.pack('<24h', *st))
        g.e.call(S['cheat_pad'], args=(PAD,), max_ins=3000000)
        return struct.unpack('<24h', bytes(g.e.uc.mem_read(PAD + 0x18, 48)))

    def frame(g, *down, **kw):
        out = g.pad(*down, **kw)
        g.draw()
        return out
    def draw(g):
        g.ops = []
        eip = g.e.call(S['cheat_draw_entry'], max_ins=3000000)
        assert eip == KERN + 0x300, hex(eip)
        dark = lambda o: o[0] == 'r' and o[5][:3] == (4, 2, 0)
        g.look = [o for o in g.ops if dark(o)]
        g.ops = [o for o in g.ops if not dark(o)]
        return g.ops
    def tap(g, *c, **kw):
        g.frame(*c, **kw); g.frame()
    def texts(g): return [o[-1] for o in g.ops if o[0] == 't']
    def title(g): return g.texts()[0] if g.texts() else None
    def chosen(g):
        bar = [o for o in g.ops if o[0] == 'r' and o[5][3] == 122]
        if not bar: return None
        _, x1, y1, x2, y2, _ = bar[0]
        return [o[-1] for o in g.ops if o[0] == 't' and y1 - 1 <= o[2] < y2 and o[6] == 'l'][0]
    def goto(g, label):
        for _ in range(200):
            if g.chosen() == label: return
            g.tap(DOWN)
        raise AssertionError(('no row', label, g.texts()))
    def enter(g, label): g.goto(label); g.tap(A)

LT, WHITE_, RT, BLACK, UP, DOWN, LEFT, RIGHT = 4, 5, 6, 7, 8, 9, 10, 11
X, Y, A, Bk, L3, R3, START = 16, 17, 18, 19, 20, 21, 12

# ---------------------------------------------------------------- opening and closing
g = G(on=0)
g.frame(); g.frame(L3, R3)
check('off by default: the sticks do nothing', not g.ops and g.rf(TS) == 1.0)
g = G()
g.frame(); g.frame(L3)
check('one stick alone does nothing', not g.ops)
out = g.frame(L3, R3)
check('the second stick, pressed later, opens it at once', g.title() == 'CHEATS', g.texts())
check('slow motion while open', abs(g.rf(TS) - 0.10) < 1e-6)
check('the game gets no input from that frame on', not any(out))
for _ in range(120): g.frame(L3, R3)
check('holding both sticks for two seconds keeps it open', g.title() == 'CHEATS')
g.frame(L3); g.frame(L3, R3)
check('letting go of only one and pressing again does not close it', g.title() == 'CHEATS')
g.frame()
out = g.frame(L3, R3)
check('a second click of both closes it and puts the speed back', not g.ops and g.rf(TS) == 1.0)
out = g.frame(L3, R3)
check('buttons still held after closing stay hidden from the game', not any(out))
g.frame(); out = g.frame(A)
check('and once released the pad is normal again', out[A] == 255)
g.wf(TS, 0.25); g.frame(); g.frame(L3, R3); g.frame(); g.frame(L3, R3)
check('a slowed game speed is restored as it was', g.rf(TS) == 0.25)
g.wf(TS, 1.0); g.frame()
g.frame(L3, R3); g.frame()
for a in (0x373924, 0x373925):
    g.e.w8(a, 1); g.pad(); g.draw()
    check('pause (%x) closes it' % a, not g.ops and g.rf(TS) == 1.0); g.e.w8(a, 0)
    g.frame(); g.frame(L3, R3); g.frame()
g.e.uc.mem_write(PAD + 0x7C, b'\x01\0'); g.pad(); g.draw()
check('controls taken away (cutscene) closes it', not g.ops and g.rf(TS) == 1.0)
g.pad(L3, R3); g.draw()
check('and it cannot be opened then', not g.ops)
g.e.uc.mem_write(PAD + 0x7C, b'\0\0'); g.pad(); g.draw()
g = G(); g.pad(); g.pad(L3, R3)
check('not opened while the game is not drawing (front end)', g.rf(TS) == 1.0)

# ---------------------------------------------------------------- missions, the adrenaline pill, cutscenes
WIDE, THIRD = 0x43F43D, struct.unpack('<f', struct.pack('<f', 1.0 / 3))[0]
g = G(); g.e.w32(0x31C670, 0x1234); g.e.w32(0x320AB0 + 0x1234, 1); g.frame(); g.frame(L3, R3)
check('opens during a mission as usual', g.title() == 'CHEATS' and abs(g.rf(TS) - 0.10) < 1e-6)

def pill(g, on=True):
    g.e.w8(g.ped + 0x63B, 1 if on else 0); g.e.w32(g.ped + 0x634, 50000 if on else 0)
g = G(); pill(g); g.wf(TS, THIRD); g.frame(); g.frame(L3, R3)
check('opens while the pill works', g.title() == 'CHEATS')
for _ in range(3): g.pad(); g.wf(TS, THIRD); g.draw()          # the game rewrites the pill speed every frame
check('and stays in slow motion though the pill keeps writing its speed', abs(g.rf(TS) - 0.10) < 1e-6)
check('the pill is left running', g.e.r32(g.ped + 0x634) == 50000)
g.frame(); g.frame(L3, R3)
check('closing returns to the pill speed', abs(g.rf(TS) - THIRD) < 1e-6)
g.frame(); g.frame(L3, R3); g.frame()
g.pad(); g.wf(TS, 1.0); g.draw()                               # the pill wears off with the menu open
g.frame(L3, R3)
check('a pill that wears off with the menu open leaves normal speed', g.rf(TS) == 1.0)

g = G(); g.frame(); g.frame(L3, R3); g.frame()
g.pad(); g.e.w8(WIDE, 1); g.draw()
check('a cutscene starting shuts the menu that same frame, at full speed', not g.ops and g.rf(TS) == 1.0)
g.frame(); g.frame(L3, R3)
check('it cannot be opened during a cutscene', not g.ops and g.rf(TS) == 1.0)
g.e.w8(WIDE, 0); g.frame(); g.frame(L3, R3)
check('it opens again after the cutscene', g.title() == 'CHEATS')

for on in (1, 0):
    g = G(on=on); pill(g); g.wf(TS, THIRD); g.frame()
    if on: g.frame(L3, R3); g.frame()
    g.pad(); g.e.w8(WIDE, 1); g.draw()
    check('a cutscene ends the pill (menu %s)' % ('open' if on else 'turned off'),
          g.rf(TS) == 1.0 and g.e.r32(g.ped + 0x634) == 0 and not g.ops, (g.rf(TS), g.e.r32(g.ped + 0x634)))

g = G(); g.e.w8(WIDE, 1); g.wf(TS, 0.5); g.frame()
check('a speed the cutscene script set is left alone', g.rf(TS) == 0.5)

# ---------------------------------------------------------------- folders
g = G(); g.frame(); g.frame(L3, R3); g.frame()
check('root folders', g.texts()[1:15:2] == ['Vehicles', 'Player', 'Skins', 'Weather', 'World', 'People', 'Experimental'], g.texts())
g.tap(DOWN)
check('down moves', g.chosen() == 'Player')
g.tap(A)
check('A opens a folder', g.title() == 'PLAYER' and g.chosen() == 'Full health')
g.tap(Bk)
check('B goes up, on the folder just left', g.title() == 'CHEATS' and g.chosen() == 'Player')
g.tap(UP); g.tap(UP)
check('up wraps', g.chosen() == 'Experimental')
g.frame(c1=127)
start = g.chosen()
for _ in range(10): g.frame(c1=127)
check('the stick moves, and only repeats after a moment', g.chosen() == start == 'Vehicles', (start, g.chosen()))
for _ in range(25): g.frame(c1=127)
check('then repeats while held', g.chosen() != 'Vehicles')
g.frame()

# ---------------------------------------------------------------- cheats
seen = []
def cheat(a, then=None):
    def f(e):
        seen.append((a, round(g.rf(TS), 4)))
        if then: then()
    g.e.fn[a] = f
g = G(); g.frame(); g.frame(L3, R3); g.frame()
cheat(0x91C4C)
g.enter('Player'); g.enter('Full health')
check('a cheat runs', [a for a, _ in seen] == [0x91C4C], seen)
check('and slow motion carries on', abs(g.rf(TS) - 0.10) < 1e-6 and g.title() == 'PLAYER')
g.tap(Bk); g.enter('World')
cheat(0x92241, lambda: g.wf(TS, g.rf(TS) * 2)); seen.clear()
g.enter('Faster game speed'); g.enter('Faster game speed')
g.frame(L3, R3)
check('the speed cheats change the speed you return to', g.rf(TS) == 4.0 and seen == [(0x92241, 1.0), (0x92241, 2.0)], (g.rf(TS), seen))
g.wf(TS, 1.0); g.frame(); g.frame(L3, R3); g.frame()
g.goto('Flying cars')
on_row = lambda name: [o[-1] for o in g.ops if o[0] == 't' and o[6] == 'r' and abs(o[2] - [p for p in g.ops if p[0] == 't' and p[-1] == name][0][2]) < 1]
check('a switch shows OFF', on_row('Flying cars') == ['OFF'])
cheat(0x92510, lambda: g.e.w8(0x3CFF5F, 1)); g.tap(A)
check('and ON once it is on', on_row('Flying cars') == ['ON'])
seen.clear(); g.tap(A)
check('A again switches it off without calling the game', on_row('Flying cars') == ['OFF'] and g.e.r8(0x3CFF5F) == 0 and not seen)
g.goto('Slower game speed')
check('a long folder scrolls', 'Blow up all cars' not in g.texts() and g.chosen() == 'Slower game speed')
g.tap(Bk); g.enter('People')
check('the cheats that stay in a save are marked', g.texts().count('SAVES') == 3 and 'SAVES: stays in your save game' in g.texts())
every = []
for folder in ('PLAYER', 'SKINS', 'WEATHER', 'WORLD', 'PEOPLE'):
    g = G(); g.frame(); g.frame(L3, R3); g.frame()
    for a_ in (0x3808B0,): pass
    g.enter(folder.title())
    n = {'PLAYER': 9, 'SKINS': 14, 'WEATHER': 7, 'WORLD': 14, 'PEOPLE': 5}[folder]
    for i in range(n):
        lab = g.chosen()
        hit = []
        for a in range(0x91800, 0x92B40): pass
        every.append(lab); g.tap(DOWN)
check('every cheat row is reachable', len(set(every)) == 49, len(set(every)))

# ---------------------------------------------------------------- money
g = G(); g.frame(); g.frame(L3, R3); g.frame(); g.enter('Player')
WALLET, SHOWN = 0x2CA2A0, 0x2CA2A4
def cash():
    """two halves: the 1.1 harness takes a whole word such as 250250 for an address and moves it"""
    return int.from_bytes(bytes(g.e.uc.mem_read(WALLET, 2)) + bytes(g.e.uc.mem_read(WALLET + 2, 2)), 'little')
g.e.w32(WALLET, 250); g.e.w32(SHOWN, 250); g.e.w32(WALLET + 0x170, 77)
before = bytes(g.e.uc.mem_read(0x2CA200, 0x2E0))
g.enter('$250,000')
after = bytes(g.e.uc.mem_read(0x2CA200, 0x2E0))
check('adds 250000 to the wallet', cash() == 250250, cash())
check('and changes nothing else about either player: the screen counts up by itself, as after a mission',
      [i for i in range(len(before)) if before[i] != after[i] and not 0xA0 <= i < 0xA4] == [], [i for i in range(len(before)) if before[i] != after[i]])
g.enter('$250,000')
check('again adds again', cash() == 500250, cash())
g.e.w32(WALLET, 99749999); g.enter('$250,000'); top_ = cash(); g.enter('$250,000')
check('stops at the eight digits the screen has', top_ == 99999999 and cash() == 99999999, (top_, cash()))

# ---------------------------------------------------------------- Wasted asks first
g = G(); g.frame(); g.frame(L3, R3); g.frame(); seen.clear(); cheat(0x92635)
g.enter('Player'); g.enter('Wasted')
check('Wasted asks first, with No already chosen', g.title() == 'ARE YOU SURE?' and g.chosen() == 'No' and not seen, (g.title(), g.chosen(), seen))
g.tap(A)
check('No goes back without doing it', g.title() == 'PLAYER' and g.chosen() == 'Wasted' and not seen)
g.tap(A); g.tap(Bk)
check('so does B', g.title() == 'PLAYER' and g.chosen() == 'Wasted' and not seen)
g.tap(A); g.tap(DOWN); g.tap(A)
check('Yes does it, once', [a for a, _ in seen] == [0x92635] and g.title() == 'PLAYER', (seen, g.title()))
g.tap(A)
check('and it asks again next time, on No', g.title() == 'ARE YOU SURE?' and g.chosen() == 'No')

# ---------------------------------------------------------------- vehicles
CARS = {130: ('landstal', 0, 'Landstalker'), 131: ('idaho', 0, 'Idaho'), 162: ('rhino', 0, 'Rhino'),
        166: ('pizzaboy', 5, 'Pizza Boy'), 191: ('pcj600', 5, 'PCJ 600'), 183: ('predator', 1, 'Predator'),
        155: ('hunter', 0, 'Hunter'), 165: ('chopper', 3, 'Chopper'), 181: ('deaddodo', 4, 'Dodo'), 180: ('airtrain', 4, None), 232: ('hotrina', 0, 'Hotring Racer'),
        233: ('hotrinb', 0, 'Hotring Racer'), 140: ('mymod', 0, None)}
def car_game(**kw):
    g = G(**kw); g.models(CARS); g.frame(); g.frame(L3, R3); g.frame(); g.enter('Vehicles'); return g
g = car_game()
check('vehicle folders', g.texts()[1:9:2] == ['Cars', 'Bikes', 'Boats', 'Helicopters'], g.texts())
g.enter('Cars')
rows = [t for t in g.texts()[1:-1] if t not in ('Spawning too many vehicles', 'at once can crash the game')]
check('cars by name, twins numbered, unnamed mod cars by their key',
      rows == ['Hotring Racer', 'Hotring Racer 2', 'Idaho', 'Landstalker', 'Rhino', 'mymod'] and g.title() == 'CARS', (g.title(), rows))
g.log.clear()
for i, v in enumerate((800, 1600, 48)): g.e.uc.mem_write(0x3DF724 + 3 * 20 + 2 * i, struct.pack('<h', v))
g.enter('Rhino')
k = [l[0] for l in g.log if l[0] != 'flush']
check('spawn: request, load, road node, pool, build, add', k == ['request', 'load', 'deletable', 'deletable txd', 'node search', 'pool', 'car', 'world add'], k)
check('the chosen model is built', ('car', 162, 1, g.veh) in g.log and ('request', 162, 1) in g.log, g.log)
ns = [l for l in g.log if l[0] == 'node search'][0]
check('searched just ahead of the player', ns[1:] == (100.0, 210.0, 10.0, 100.0), ns)
check('placed on the road node', [g.rf(g.veh + 0x34 + 4 * i) for i in range(3)] == [100.0, 200.0, 10.0])
check('unlocked, counted as a cheat', g.e.r32(g.veh + 0x230) == 1 and g.e.r8(0x3CFCB1) == 1 and g.e.r32(0x371090) == 1000)
g.log.clear(); g.node = -1; g.tap(A)
check('no road: nothing is built, and it says so', not any(l[0] in ('pool', 'car') for l in g.log) and 'No road nearby' in g.texts())
g.node = 3; g.log.clear(); g.load_state = 0; g.tap(A)
check('a model that will not load is left alone', not any(l[0] in ('pool', 'car') for l in g.log) and 'That vehicle could not be loaded' in g.texts())
g.load_state = 1; g.log.clear(); g.e.fn[0x154AAA] = lambda e: e.uc.reg_write(UC_X86_REG_EAX, 0); g.tap(A)
check('full vehicle pool: nothing is built', not any(l[0] in ('car', 'world add') for l in g.log))
g = car_game(); g.enter('Bikes')
check('bikes', g.texts()[1:3] == ['PCJ 600', 'Pizza Boy'], g.texts())
g.log.clear(); g.enter('Pizza Boy')
check('a bike is built as a bike', ('bike', 166, 1, g.veh) in g.log and ('world add', g.veh) in g.log, g.log)
g.tap(Bk)
check('B from a vehicle list goes to the vehicle folders', g.title() == 'VEHICLES')
g.enter('Boats'); g.log.clear(); g.tap(A)
check('no water: a boat does nothing but say so', not any(l[0] in ('pool', 'boat') for l in g.log) and 'No water nearby' in g.texts(), g.texts())
def wet(g, x0, x1, y0, y1):
    for x in range(int((x0 + 2448) / 32), int((x1 + 2448) / 32) + 1):
        for y in range(int((y0 + 2048) / 32), int((y1 + 2048) / 32) + 1):
            g.e.w8(0x3C7C98 + x * 128 + y, 0)
wet(g, 40, 200, 240, 320); g.log.clear(); g.tap(A)
pos = [g.rf(g.veh + 0x34 + 4 * i) for i in range(3)]
check('open water: the boat goes on it, ahead of the player', ('boat', 183, 1, g.veh) in g.log and pos[1] >= 224 and pos[2] == 7.0, (pos, g.log))
g.ground = 9.0; g.log.clear(); g.tap(A)
check('water cells with land above them are not used', not any(l[0] == 'boat' for l in g.log))
g.ground = -20.0; g.log.clear(); g.tap(A)
check('sea bed below is fine', any(l[0] == 'boat' for l in g.log))
g.tap(Bk); g.enter('Helicopters')
check('helicopters', g.texts()[1:-1] == ['Hunter'])
g.tap(Bk)
check('no planes folder, and neither scenery flyer is in any list', 'Planes' not in g.texts())
many = {m: ('veh%02d' % i, 0, 'Car %02d' % i) for i, m in enumerate([m for m in range(130, 240) if m not in (155, 177, 199, 217, 218, 227)][:90])}
g = G(); g.models(many); g.frame(); g.frame(L3, R3); g.frame(); g.enter('Vehicles'); g.enter('Cars')
for _ in range(20): g.tap(DOWN)
check('long list scrolls with the cursor', g.chosen() == 'Car 20' and len(g.texts()) == 16, (g.chosen(), len(g.texts())))
g.tap(RT)
check('LT / RT page', g.chosen() == 'Car 31', g.chosen())
g.tap(UP)

# ---------------------------------------------------------------- the panel at different shapes
for W, H, sq, name in ((640, 480, 1.0, '480p 4:3'), (640, 480, 4 / 3, '480p 16:9'), (1280, 720, 1.0, '720p')):
    for x, y, size in ((0, 0, 100), (80, 60, 160), (-10, -30, 60)):
        g = G(W=W, H=H, squeeze=sq); g.e.w8(CHX, x & 255); g.e.w8(CHY, y & 255); g.e.w8(CHS, size)
        keep = bytes(g.e.uc.mem_read(0x5185E8, 88))
        g.frame(); g.frame(L3, R3)
        rs = [o for o in g.ops if o[0] == 'r']
        check('%s at %d,%d x%d: panel on screen' % (name, x, y, size),
              all(o[1] >= -0.5 and o[2] >= -0.5 and o[3] <= W + 0.5 and o[4] <= H + 0.5 for o in rs))
        check('%s: text settings put back' % name, bytes(g.e.uc.mem_read(0x5185E8, 88)) == keep)
        if len(sys.argv) > 2 and (x, y, size) == (0, 0, 100):
            g.enter('Vehicles') if False else None

# ---------------------------------------------------------------- calibration screen
ST = DATA + 0x100
CNT, CNTX, CNTS = 0x609FF4, 0x609FF5, 0x609FF7
ROW, SUB = 0x5D4244, 0x5D4FFC
def cal(g, mode=2):
    g.e.w32(ST, mode); g.ops = []; g.log.clear(); g.marks = []
    g.e.fn[0x5E3A2D] = lambda e: g.marks.append(e.r32(e.reg(UC_X86_REG_ESP) + 8))
    g.e.call(S['cheat_cal_draw'], args=(ST, 0x1234), max_ins=3000000)
    return g.ops
def event(g, ev):
    g.log.clear()
    g.e.call(S['cal_event'], args=(ST, ev), max_ins=100000)
    g.e.w32(ROW, g.e.r32(ST + 4))
    return g.e.reg(UC_X86_REG_EAX), ('cal input',) in g.log
def step(g, *c, **kw):
    out = g.pad(*c, **kw); cal(g); return out
def mask(g): return int.from_bytes(bytes(g.e.uc.mem_read(S['gone'], 3)), 'little')     # (3 bytes: run11 would read 4 as an address)
def calscreen(on=1, cnt=0):
    g = G(on=on); g.e.uc.mem_write(ST, b'\0' * 0x100); g.e.w8(CNT, cnt); g.e.w8(CNTS, 100)
    g.e.w32(SUB, 0); g.e.w32(ROW, 0); g.e.w32(S['gone'], 0)
    for i in range(32): g.e.w32(0x5E9F20 + 4 * i, 0x5E0000 + i)
    return g
g = calscreen(on=0); cal(g)
check('calibration screen with the menu off: no sample', not g.ops)
g = calscreen(); cal(g, mode=1)
check('other popups: nothing added', not g.ops)
cal(g)
check('calibration screen with it on: a sample, marked as element 19 is, and no button text of its own',
      'CHEATS' in g.texts() and g.marks == [19] and not any('Y ' in t for t in g.texts()), (g.texts(), g.marks))
g.e.w32(ST + 4, 0x27); g.e.w32(ROW, 0x27); step(g)
out = step(g, WHITE_)
check('White hides the highlighted row, and the game does not see it', 'CHEATS' not in g.texts() and not any(out), g.texts())
step(g, WHITE_); check('... once a press', 'CHEATS' not in g.texts())
step(g); step(g, WHITE_); step(g)
check('White again shows it', 'CHEATS' in g.texts())
step(g, BLACK); step(g)
check('Black hides everything', mask(g) == 0x1FFFFE and 'CHEATS' not in g.texts(), hex(mask(g)))
step(g, BLACK); step(g)
check('and shows it again', mask(g) == 0 and 'CHEATS' in g.texts())
g.e.w32(ST + 4, 8); g.e.w32(ROW, 8); step(g, WHITE_); step(g)
check('a game row hides only itself', mask(g) == 2 and 'CHEATS' in g.texts(), hex(mask(g)))
step(g, BLACK); step(g); step(g, BLACK); step(g)
g.e.w32(ST + 4, 0x27); g.e.w32(ROW, 0x27)
saved = []
g.e.fn[S['SAVE_FN']] = lambda e: saved.append((g.e.r8(CHX), g.e.r8(CHY), g.e.r8(CHS)))
check('A opens the row: the game is not given it', event(g, 4) == (1, False) and g.e.r32(SUB) == 1)
check('left / right moves across', event(g, 3) == (1, False) and event(g, 3) == (1, False) and g.e.r8(CHX) == 2)
check('up / down is left to the game', event(g, 1)[1])
g.e.w32(SUB, 2); event(g, 3); g.e.w32(SUB, 3); event(g, 2)
check('down the rows: vertical, then size', (g.e.r8(CHX), g.e.r8(CHY), g.e.r8(CHS)) == (2, 1, 95))
g.e.w32(SUB, 0); g.e.w32(ST + 4, 0x25); event(g, 4)
check('Apply saves', saved == [(2, 1, 95)], saved)
g.e.w32(ST + 4, 0x27); event(g, 4); event(g, 3); g.e.w32(SUB, 0); g.e.w32(ST + 4, 0x26); event(g, 4)
check('Cancel puts it back', g.e.r8(CHX) == 2, g.e.r8(CHX))
g.e.w32(ST + 4, 0x24); event(g, 4)
check('reset all resets it too', (g.e.r8(CHX), g.e.r8(CHY), g.e.r8(CHS)) == (0, 0, 100))
g.frame(); g.frame(L3, R3)
check('the sticks do nothing on the calibration screen', g.rf(TS) == 1.0)

# ---------------------------------------------------------------- settings text
buf = DATA + 0x300; at = DATA + 0x380
def line(g, s):
    g.e.uc.mem_write(buf, s.encode())
    g.e.call(0x606005, args=(buf, buf + len(s)))
g = G()
g.e.call(0x60600A)
check('defaults: off, centred on its usual place, full size', [g.e.r8(a) for a in (CHON, CHX, CHY, CHS)] == [0, 0, 0, 100])
for s in ('CheatMenu=1', 'CheatMenuX=+12', 'CheatMenuY=-07', 'CheatMenuSize=130'): line(g, s + '\r')
check('the four keys load', [g.e.r8(a) for a in (CHON, CHX, CHY, CHS)] == [1, 12, 249, 130])
for s in ('CheatMenu=7', 'CheatMenuX=900', 'CheatMenuY=banana', 'CheatMenuSize=5'): line(g, s)
check('bad values leave that line alone', [g.e.r8(a) for a in (CHON, CHX, CHY, CHS)] == [1, 12, 249, 130])
g.e.uc.mem_write(at, struct.pack('<4H', 0, 2, 6, 10)); g.e.uc.mem_write(buf, b'?' * 16)
g.e.call(0x606000, args=(buf, at))
check('and are written back in the same form', bytes(g.e.uc.mem_read(buf, 13)) == b'1?+12?-07?130', bytes(g.e.uc.mem_read(buf, 13)))

# ---------------------------------------------------------------- every action says so
import re
src = open('/tmp/w/cheats.c').read()
def rows_of(name):
    body = re.search(r'static const struct item %s\[\] = \{(.*?)\n\};' % name, src, re.S).group(1)
    body = re.sub(r'/\*.*?\*/', '', body, flags=re.S)
    out = []
    for m in re.finditer(r'(DIR|VEH|DO|SW|ACT|SKIN|PERSON)\("([^"]+)"([^)]*)\)|\{ "([^"]+)", (K_\w+),([^}]*)\}', body):
        if m.group(1): kind, label, rest = m.group(1), m.group(2), m.group(3)
        else: kind, label, rest = m.group(5), m.group(4), m.group(6)
        out.append((kind, label, [int(x, 16) for x in re.findall(r'0x[0-9A-F]+', rest)]))
    return out
def world(g):
    """fake the game routines so each switch really changes what the menu reads"""
    e = g.e; ped = g.ped
    threats = lambda: [DATA + 0x6000 + 0x20 * i + 0x18 for i in range(17)]
    def does(a, f): e.fn[a] = lambda e, f=f: f()
    for name in ('PLAYER', 'WEATHER', 'WORLD', 'PEOPLE'):
        for kind, label, n in rows_of(name):
            if not n: continue
            if kind == 'SW' or (kind in ('K_CHEAT', 'K_BIG') and len(n) > 1): does(n[0], lambda f=n[1]: e.w8(f, 1))
            else: does(n[0], lambda: None)
    e.w32(0x381AF8 + 4 * 9, DATA + 0xB100); e.w8(0x39BEB0 + 9 * 20, 1)       # a street person for "Random person"
    does(0x128F59, lambda: None)
    does(0x92174, lambda: [e.w32(a, 0xFFFFF) for a in threats()])
    does(0x921BC, lambda: [e.w32(a, e.r32(a) | 1) for a in threats()])
    does(0x925B7, lambda: (e.w32(0x485E3C, 0x11), e.w32(0x485E40, 0x39)))
    for a in (0xD3726, 0x129042, 0xD3772, 0x14E4A2, 0xD439F, 0x11000, 0x11010): does(a, lambda: None)
    e.w32(0x3CFCBC, DATA + 0x9800); e.w32(DATA + 0x9800 + 8, 0)
    e.w32(ped, DATA + 0x9900); e.w32(DATA + 0x9900 + 0x18, 0x11000); e.w32(DATA + 0x9900 + 0x0C, 0x11010)
    for k, m in enumerate((141, 145, 207, 211)): e.w32(0x381AF8 + 4 * m, DATA + 0xA000 + 0x100 * k)
    for i in range(17): e.w32(DATA + 0x6000 + 0x20 * i + 0x18, 0x10)
    e.w8(0x39BEB0, 1); e.w32(0x381AF8, DATA + 0xB000)
SWITCHES = ('SW', 'K_BIG', 'K_RIOT', 'K_ATTACK', 'K_GIRLS', 'K_CHEAT')
said = 0
for folder, name in (('Player', 'PLAYER'), ('Skins', 'SKINS'), ('Skins/More characters', 'MORE'), ('Weather', 'WEATHER'),
                     ('World', 'WORLD'), ('People', 'PEOPLE')):
    for kind, label, n in rows_of(name):
        if kind in ('DIR', 'VEH'): continue
        g = G(); world(g); g.frame(); g.frame(L3, R3); g.frame()
        for part in folder.split('/'): g.enter(part)
        g.goto(label); g.helps.clear(); g.tap(A)
        off = kind == 'ACT' and label not in ('$250,000', 'Random person')                  # (the other ACT rows switch something off)
        want = 'Cheat deactivated' if off else 'Cheat activated'
        check('%s > %s: "%s" once' % (folder, label, want), g.helps == [(want, 1, 0, 0)], (g.helps, g.texts()))
        said += 1
        if kind in SWITCHES:
            g.helps.clear(); g.tap(A)
            want = 'Cheat deactivated'
            check('%s > %s: again says "%s"' % (folder, label, want), g.helps == [(want, 1, 0, 0)], (g.helps, g.texts()))
# the two Friends must stay out of the menu: wearing either as the player crashed the game
skins = {int(n) for n in re.findall(r'\bSKIN\("[^"]+", (\d+)\)', src)}
check('Friend 1 and 2 cannot be worn, every other character can', skins == set(range(35)) - {28, 29}, sorted(skins))
# ---------------------------------------------------------------- the warning about piling up vehicles
WARN = ['Spawning too many vehicles', 'at once can crash the game']
for folder, want in (('Cars', True), ('Bikes', True), ('Boats', True), ('Helicopters', False)):
    g = G(); g.frame(); g.frame(L3, R3); g.frame(); g.enter('Vehicles')
    check('no vehicle warning on the list of kinds', not set(WARN) & set(g.texts()))
    g.enter(folder)
    check('%s %s the vehicle warning' % (folder, 'shows' if want else 'has no'),
          [t for t in g.texts() if t in WARN] == (WARN if want else []), g.texts())
    check('%s keeps the controls hint' % folder, 'A select   B back   L3+R3 close' in g.texts(), g.texts())
# ---------------------------------------------------------------- B on the top folder closes the menu
g = G(); g.frame(); g.frame(L3, R3); g.frame()
g.enter('Player'); g.tap(Bk)
check('B in a folder goes back and leaves the menu open', g.title() == 'CHEATS')
g.wf(TS, 0.15); out = g.frame(Bk)
check('B on the top folder closes the menu', not g.texts() or g.title() != 'CHEATS', g.texts())
check('that B press is hidden from the game', out[Bk] == 0, list(out))
out = g.frame(Bk)
check('and stays hidden while it is held', out[Bk] == 0, list(out))
g.frame(); out = g.frame(Bk)
check('the next B press is the game\'s', out[Bk] == 255, list(out))
g.frame(); g.frame(L3, R3); g.frame()
check('the menu opens again after closing with B', g.title() == 'CHEATS')
# ---------------------------------------------------------------- giving the pad back
def lx(v): return {'k0': v}
g = G(); g.frame()
g.frame(RT, **lx(90)); out = g.frame(L3, R3, RT, **lx(90))
check('open: gas and steering are hidden', not any(out) and g.title() == 'CHEATS')
g.frame(RT); g.frame(RT)
out = g.frame(L3, R3, RT, **lx(-70))
check('closing with gas still held: gas and steering work at once', out[RT] == 255 and out[0] == -70, list(out))
check('the closing click itself is hidden', out[L3] == 0 and out[R3] == 0)
out = g.frame(L3, R3, RT, **lx(100))
check('and stays hidden while held, steering still live', out[L3] == 0 and out[0] == 100 and out[RT] == 255)
g.frame(RT); out = g.frame(L3, RT)
check('once let go the stick clicks work again', out[L3] == 255 and out[RT] == 255)
g.frame(); g.frame(L3, R3); g.frame()
g.frame(A); out = g.frame(A, L3, R3, **lx(55))
check('a button pressed inside the menu waits to be let go, the sticks do not', out[A] == 0 and out[0] == 55, list(out))
g.frame(); out = g.frame(A)
check('then works', out[A] == 255)
g.frame(); g.frame(RT); g.frame(L3, R3, RT); g.frame(RT); g.frame(); g.frame(RT)
out = g.frame(L3, R3, RT)
check('gas let go and pressed again inside the menu waits too', out[RT] == 0)

# ---------------------------------------------------------------- the muffle
from unicorn import UC_HOOK_MEM_WRITE
def wait():                                             # long enough for the sweep, in frames the game would have
    for _ in range(25): g.frame()
TABLE, PIO, NV = 0x03100000, 0xFE820000, 256
FCA = 0xB505C7C4

class Chip:
    """the audio processor: a table of voice records written through the register FIFO"""
    def __init__(c, g):
        e = c.e = g.e; uc = e.uc; c.cur = 0; c.writes = []; c.irql = []
        uc.mem_map(0x80000000 + TABLE, NV * 0x80)
        uc.mem_map(PIO, 0x1000); e.w32(PIO + 0x10, 0x200)
        e.w32(0x223DD4, TABLE)
        uc.hook_add(UC_HOOK_MEM_WRITE, c.write, begin=PIO, end=PIO + 0xFFF)
        for thunk, at, name in ((0x28DF80, KERN + 0x400, 'raise'), (0x28DF2C, KERN + 0x500, 'lower')):
            e.w32(thunk, at)
            e.fn[at] = (lambda name: lambda e: (c.irql.append((name, e.reg(UC_X86_REG_ECX) & 0xFF)),
                                                e.uc.reg_write(UC_X86_REG_EAX, 0)))(name)
        for h in range(NV):                                 # as the sound library leaves them
            c.set(h, 0x18, 0x5A031234 if h < 64 else 0x5A000567)
            c.set(h, 0x74, 0x1000 + h); c.set(h, 0x78, 0x2000 + h)
        for ch in range(29):
            e.w32(0x3D5C50 + 8 * ch, 40 + ch)
        for ch in range(29):                                # each channel's buffer, and the buffer's voice
            buf, voice = DATA + 0xA000 + 0x40 * ch, DATA + 0xB000 + 0x80 * ch
            e.w32(0x2D3728 if ch == 28 else 0x2D3730 + 4 * ch, buf)
            e.w32(buf - 0x10, voice)
            e.w8(voice + 0x64, 1); uc.mem_write(voice + 0xC, struct.pack('<H', 10 + ch))
    def write(c, uc, access, addr, size, value, _):
        value &= 0xFFFFFFFF
        if addr == PIO + 0x2F8: c.cur = value
        else:
            at = {PIO + 0x318: 0x18, PIO + 0x374: 0x74, PIO + 0x378: 0x78}[addr]
            c.set(c.cur, at, value); c.writes.append((c.cur, at, value))
    def set(c, h, at, v): c.e.w32(0x80000000 + TABLE + h * 0x80 + at, v)
    def get(c, h, at): return c.e.r32(0x80000000 + TABLE + h * 0x80 + at)
    def all(c): return [(c.get(h, 0x18), c.get(h, 0x74), c.get(h, 0x78)) for h in range(NV)]
    def low(c, h): return c.get(h, 0x18) & 0x30000 == 0x10000 and c.get(h, 0x74) == FCA and (h < 64 or c.get(h, 0x78) == FCA)

g = G(); chip = Chip(g); stock = chip.all()
g.frame(); g.frame()
check('menu shut: the sound chip is not touched', not chip.writes)
g.frame(L3, R3)
cut = lambda: chip.get(5, 0x74)
seen_cut = [cut()]
for _ in range(10): g.frame(); seen_cut.append(cut())
signed = lambda v: (v & 0xFFFF) - 0x10000 if v & 0x8000 else v & 0xFFFF
steps = [signed(v) for v in seen_cut]
check('the filter sweeps down on opening, a step a frame', steps == sorted(steps, reverse=True) and len(set(steps)) >= 6 and -2000 < steps[0] <= 0
      and all(v >> 16 == 0xB505 for v in seen_cut), steps)
wait()
check('menu open: every voice goes through the low-pass', all(chip.low(h) for h in range(NV)))
check('the other bits of each mode word are kept', chip.get(5, 0x18) == 0x5A011234 and chip.get(200, 0x18) == 0x5A010567, (hex(chip.get(5, 0x18)), hex(chip.get(200, 0x18))))
check('a 3D voice keeps its second filter word', chip.get(5, 0x78) == 0x2005)
check('registers are written at dispatch level and the level put back',
      chip.irql and chip.irql[0] == ('raise', 2) and chip.irql[1] == ('lower', 0) and len(chip.irql) == 2 * len(chip.writes))
n = len(chip.writes); g.frame(); g.frame()
check('and only once while nothing changes', len(chip.writes) == n)
chip.set(100, 0x18, 0x5A000999); chip.set(100, 0x74, 0x4321); g.frame()
check('a sound that starts while the menu is open is muffled too', chip.low(100) and chip.get(100, 0x18) == 0x5A010999)
# the cheat beep starts on channels 7 and 8 (voices 17, 18), which were muffled until now
g.e.w32(0x3D5C50 + 8 * 7, 356); g.e.w32(0x3D5C50 + 8 * 28, 357); g.frame()
check('the two voices playing the cheat beep are left clear',
      (chip.get(17, 0x18), chip.get(17, 0x74)) == stock[17][:2] and (chip.get(38, 0x18), chip.get(38, 0x74)) == stock[38][:2])
check('the rest stay muffled', all(chip.low(h) for h in range(NV) if h not in (17, 38, 100)))
g.e.w32(0x3D5C50 + 8 * 7, 40); g.e.w32(0x3D5C50 + 8 * 28, 41); g.frame()
check('when those channels move on to other sounds they are muffled again', chip.low(17) and chip.low(38))
chip.set(101, 0x74, 0x7777)                             # the game retunes a voice just as the menu shuts
g.frame(L3, R3); g.frame()
mid = cut()
g.frame(); g.frame()
up = [signed(mid), signed(cut())]
check('and sweeps back up on closing, still muffled on the way', signed(FCA) < up[0] < up[1] < 0 and chip.get(5, 0x18) & 0x30000 == 0x10000, up)
wait()
after = chip.all(); want = list(stock)
want[100] = (0x5A000999, 0x4321, stock[100][2]); want[101] = (stock[101][0], 0x7777, stock[101][2])
check('closing puts every register back', after == want, [(h, after[h], want[h]) for h in range(NV) if after[h] != want[h]][:4])
n = len(chip.writes); g.frame(); g.frame()
check('and then leaves the chip alone', len(chip.writes) == n)
for how in ('pause', 'cutscene'):
    g.frame(L3, R3); wait()
    assert all(chip.low(h) for h in range(NV))
    a = 0x373924 if how == 'pause' else 0x43F43D
    g.e.w8(a, 1)
    if how == 'pause': g.pad()
    else: g.draw()
    check('%s closes the menu and lifts the muffle at once' % how, chip.all() == want)
    g.e.w8(a, 0); g.frame()
g.e.w32(0x223DD4, 0); n = len(chip.writes); g.frame(L3, R3); g.frame()
check('no sound hardware behind the library: nothing is written', len(chip.writes) == n and g.title() == 'CHEATS')

print('%d checks passed' % n_ok)
