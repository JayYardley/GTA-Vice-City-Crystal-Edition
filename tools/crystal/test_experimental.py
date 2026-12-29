"""The cheat menu's Experimental folder, run from the patched XBE.  The script commands go through the game's own script
engine; what they reach is checked.
usage: test_experimental.py crystal.xbe"""
import sys, struct
exec(open('test_cheats.py').read().split('# ---------------------------------------------------------------- opening and closing')[0])
from unicorn import UC_HOOK_CODE

SCRIPT, PLAYER_INFO = 0x320AB0, 0x2CA2CC
SPOT = 0x668FF0
def opened(g):
    g.frame(); g.frame(L3, R3); g.frame()
def experimental(g):
    opened(g); g.enter('Experimental'); g.enter('Yes, I understand'); return g

def ran(g):
    """the script commands run since the last call: (opcode, ok)"""
    out, g.ran_ = g.ran_, []
    return out

def rig(**kw):
    g = G(**kw); e = g.e
    g.ran_ = []
    def spy(uc, a, size, _):
        g.ran_.append(struct.unpack('<H', bytes(uc.mem_read(S['exp_code'], 2)))[0])     # the buffer the script runs
    e.uc.hook_add(UC_HOOK_CODE, spy, begin=0x56F18, end=0x56F18)
    return g

# ---------------------------------------------------------------- the folder and its warning
g = rig(); opened(g); g.enter('Experimental')
check('the warning comes first, on "No"', g.title() == 'WARNING' and g.chosen() == 'No, go back', g.texts())
check('it says so', 'Experimental: these can break' in g.texts() and 'the game, missions and saves' in g.texts(), g.texts())
g.tap(A)
check('"No" goes back', g.title() == 'CHEATS', g.texts())
experimental_ = g.enter('Experimental'); g.enter('Yes, I understand')
check('"Yes" opens the folder', g.title() == 'EXPERIMENTAL' and g.chosen() == 'Teleport', g.texts())
check('with the warning', 'Experimental: can break the game.' in g.texts() and 'Save to a spare slot first' in g.texts())
g.tap(Bk); check('B from it goes to the top', g.title() == 'CHEATS')
g.enter('Experimental')
check('the warning is on "No" again', g.chosen() == 'No, go back')

# ---------------------------------------------------------------- rows
g = experimental(rig())
for name in ('Teleport', 'Flip car upright', 'Complete side missions', 'Hidden packages on map'):
    check('row ' + name, name in g.texts(), g.texts())
g.enter('Teleport')
seen = []
for folder, title, n in (('Vice Beach south', 'BEACH SOUTH', 8), ('Vice Beach north', 'BEACH NORTH', 7), ('Islands', 'ISLANDS', 3),
                         ('Downtown', 'DOWNTOWN', 8), ('Little Haiti and south', 'HAITI AND SOUTH', 9)):
    g.enter(folder)
    check(folder + ' opens', g.title() == title, g.texts())
    rows = []
    for i in range(n):
        rows.append(g.chosen()); g.tap(DOWN)
    check('%s has %d places' % (folder, n), len(set(rows)) == n and g.chosen() == rows[0], rows)
    seen += rows
    g.tap(Bk)
check('35 places in all', len(seen) == 35, len(seen))

# ---------------------------------------------------------------- side missions, through the real script engine
def G_(g, n): return struct.unpack('<i', bytes(g.e.uc.mem_read(SCRIPT + 4 * n, 4)))[0]
def side(label, var, value, cmds, probe=None):
    g = experimental(rig()); g.enter('Complete side missions')
    check(label + ': the menu says what it does', 'Completes the mission and gives' in g.texts() and 'its reward. Stays in your save' in g.texts())
    reached = []
    for a in (probe or ()):
        g.e.uc.hook_add(UC_HOOK_CODE, (lambda a: lambda *_: reached.append(a))(a), begin=a, end=a)
    g.ran_ = []
    g.enter(label)
    check('%s: the script commands run' % label, ran(g) == cmds, [hex(c) for c in g.ran_])
    check('%s: the script remembers it' % label, G_(g, var) == value, G_(g, var))
    check('%s: shows DONE' % label, 'DONE' in g.texts(), g.texts())
    return g
def try_(f):
    try: f()
    except Exception as ex: print('FAIL', type(ex).__name__, ex)

PINFO, PROGRESS = 0x2CA200, 0x371220
def lookups(g):
    """one pedestrian pool slot, holding the player, as $3"""
    pool, flags = DATA + 0xC000, DATA + 0xC100
    g.e.w32(0x3CFCBC, pool); g.e.w32(pool, g.ped - 0x6D8); g.e.w32(pool + 4, flags); g.e.w32(pool + 8, 8)
    g.e.w8(flags + 1, 5); g.e.w32(SCRIPT + 4 * 3, 0x105)
DATA_LO, DATA_HI = 0x2C0000, 0x440000
def run_side(label, var, value, cmds):
    g = rig(); lookups(g); experimental(g); g.enter('Complete side missions')
    check(label + ': the menu says what it does', 'Completes the mission and gives' in g.texts() and 'its reward. Stays in your save' in g.texts())
    g.ran_ = []
    before = bytes(g.e.uc.mem_read(DATA_LO, DATA_HI - DATA_LO)); ped0 = bytes(g.e.uc.mem_read(g.ped, 0x6D8))
    p0 = g.rf(PROGRESS)
    g.goto(label); g.tap(A)
    check('%s: the script commands run' % label, ran(g) == cmds, [hex(c) for c in g.ran_])
    check('%s: the script remembers it' % label, G_(g, var) == value, G_(g, var))
    check('%s: the row says DONE' % label, 'DONE' in g.texts(), g.texts())
    after = bytes(g.e.uc.mem_read(DATA_LO, DATA_HI - DATA_LO)); ped1 = bytes(g.e.uc.mem_read(g.ped, 0x6D8))
    ch = [DATA_LO + i for i in range(len(before)) if before[i] != after[i] and not (SCRIPT <= DATA_LO + i < SCRIPT + 0x3F9A0)]
    g.changed, g.ped_changed, g.progress = ch, [i for i in range(0x6D8) if ped0[i] != ped1[i]], g.rf(PROGRESS) - p0
    g.ran_ = []; g.tap(A)
    check('%s: a second time does nothing' % label, ran(g) == [], [hex(c) for c in g.ran_])
    print('   changed', [hex(a) for a in ch][:40], 'ped', [hex(i) for i in g.ped_changed][:12], 'progress', g.progress)
    return g

g = run_side('Paramedic', 1581, 2, [0x403, 0x330, 0x30C, 0x595, 0x4])
g = run_side('Firefighter', 1583, 1, [0x55D, 0x30C, 0x595, 0x4])
g = run_side('Vigilante', 1582, 1, [0x55F, 0x35F, 0x30C, 0x595, 0x4])
g = run_side('Taxi driver', 373, 1, [0x572, 0x30C, 0x595, 0x4])
g = run_side('Pizza Boy', 389, 1, [0x14C, 0x55E, 0x30C, 0x595, 0x4])

# ---------------------------------------------------------------- teleports
PLACES = {
 'Vice Beach south': [('Ocean View Hotel', 224.24, -1266.85, 9.88), ('Ammu-Nation', -55.40, -1481.80, 9.40), ('Hospital', -108.30, -974.40, 9.42),
   ('1102 Washington Street', 94.16, -810.36, 9.42), ("Ken Rosenberg's office", 127.05, -825.34, 9.42), ('Police station', 405.45, -465.26, 9.08),
   ("Colonel Cortez's yacht", -239.53, -1353.43, 7.07), ('Ocean Heights', 23.98, -1494.03, 14.36)],
 'Vice Beach north': [('Malibu Club', 507.80, -63.80, 9.54), ('Police station', 505.57, 504.58, 10.30), ('Hospital', 493.50, 703.10, 11.06),
   ('Links View Apartment', 312.50, 376.30, 12.18), ('El Swanko Casa', 421.75, 601.46, 11.14), ('North Point Mall', 357.91, 1056.63, 17.00),
   ('3321 Vice Point', 519.40, 1273.70, 15.61)],
 'Islands': [('Vercetti mansion', -386.25, -538.46, 16.24), ('Starfish Island', -236.75, -489.74, 10.17), ('Film studio', 4.06, 975.45, 9.90)],
 'Downtown': [('Hyman Condo', -828.15, 1302.46, 10.62), ('Ammu-Nation', -683.67, 1195.62, 10.03), ('Skumole Shack', -552.10, 703.60, 19.47),
   ('Biker bar', -589.91, 655.96, 10.03), ('Hospital', -819.37, 1160.12, 10.03), ('Police station', -657.28, 757.07, 10.29),
   ('Kaufman Cabs', -1002.84, 175.94, 9.76), ("Phil's Place", -1099.54, 335.35, 10.22)],
 'Little Haiti and south': [('Auntie Poulet', -959.34, 150.39, 8.20), ('Print Works', -1054.75, -280.36, 10.26), ('Hospital', -882.98, -467.07, 12.07),
   ('Police station', -871.90, -682.30, 10.19), ('Cuban cafe', -1176.65, -602.46, 10.60), ('Cherry Popper', -896.50, -575.10, 11.97),
   ('Sunshine Autos', -1011.57, -848.01, 12.05), ('Airport', -1473.90, -825.30, 13.83), ('Boatyard', -657.45, -1480.74, 12.48)],
}
V, MI, COL, VEH, VMI = DATA + 0xD000, DATA + 0xD100, DATA + 0xD200, DATA + 0xE000, DATA + 0xD300
ON_FOOT, IN_CAR = KERN + 0x600, KERN + 0x700

def world(**kw):
    g = rig(**kw); e = g.e
    g.moved, g.loaded = [], []
    def teleport(kind):
        def f(e):
            esp = e.reg(UC_X86_REG_ESP)
            at = tuple(g.rf(esp + 4 + 4 * i) for i in range(3))
            this = e.reg(UC_X86_REG_ECX)
            g.moved.append((kind, this, at))
            for i in range(3): g.wf(this + 0x34 + 4 * i, at[i])
            g.retn(e, 12)
        return f
    e.fn[ON_FOOT] = teleport('ped'); e.fn[IN_CAR] = teleport('car')
    e.w32(g.ped, V); e.w32(V + 0x2C, ON_FOOT)
    e.w16 = lambda a, v: e.uc.mem_write(a, struct.pack('<H', v))
    e.w16(g.ped + 0x5C, 0); e.w32(0x381AF8, MI); e.w32(MI + 0x1C, COL); g.wf(COL + 0x18, -1.0)
    e.w32(VEH, V + 0x100); e.w32(V + 0x100 + 0x2C, IN_CAR)
    e.w16(VEH + 0x5C, 1); e.w32(0x381AFC, VMI); e.w32(VMI + 0x1C, COL)
    for i, v in enumerate((100.0, 200.0, 10.0)): g.wf(VEH + 0x34 + 4 * i, v)
    e.fn[0x128E56] = lambda e: g.loaded.append(tuple(g.rf(e.reg(UC_X86_REG_EAX) + 4 * i) for i in range(3)))
    return g
def drive(g, kind=0):
    g.e.w8(g.ped + 0x3AC, 1); g.e.w32(g.ped + 0x3A8, VEH); g.e.w32(VEH + 0x29C, kind)
def close(a, b): return all(abs(x - y) < 0.07 for x, y in zip(a, b))
def pick(g, *path):
    experimental(g)
    for p in path: g.goto(p); g.tap(A)
    return g

for folder, places in PLACES.items():
    for name, x, y, z in places:
        g = pick(world(), 'Teleport', folder, name)
        ok = (g.ran_ == [0x3CB, 0x55] and len(g.loaded) == 1 and close(g.loaded[0], (x, y, z))
              and len(g.moved) == 1 and g.moved[0][:2] == ('ped', g.ped) and close(g.moved[0][2], (x, y, z + 1.0))
              and not g.ops and g.rf(TS) == 1.0 and g.helps == [('Cheat activated', 1, 0, 0)])
        check('teleport %s / %s' % (folder, name), ok, (g.ran_, g.loaded, g.moved, g.texts(), g.helps))

def refused(what, g, msg):
    check(what + ': refused, and says why', not g.moved and not g.ran_ and msg in g.texts() and g.title() is not None, (g.ran_, g.moved, g.texts()))
FIRST = ('Teleport', 'Vice Beach south', 'Ocean View Hotel')
g = world(); g.e.w32(0x3CFC6C, 4); refused('inside a building', pick(g, *FIRST), 'Leave the building first')
g = world(); drive(g, 1); refused('in a boat', pick(g, *FIRST), 'Leave the boat first')
g = world(); g.e.w8(PLAYER_INFO, 1); pick(g, *FIRST)
check('wasted: nothing happens', not g.moved and not g.ran_)
g = world(); drive(g); pick(g, *FIRST)
check('in a car the car goes', len(g.moved) == 1 and g.moved[0][:2] == ('car', VEH) and close(g.moved[0][2][:2], (224.24, -1266.85)), g.moved)

# ---------------------------------------------------------------- saved spot
def save_fake(g, ok=1):
    g.saves = []
    g.e.fn[S['SAVE_FN']] = lambda e: (g.saves.append(tuple(struct.unpack('<3i', bytes(e.uc.mem_read(SPOT, 12))))),
                                      e.uc.reg_write(UC_X86_REG_EAX, ok))
g = world(); g.ground = None; save_fake(g); pick(g, 'Teleport', 'Go to saved spot')
refused('nothing saved', g, 'No spot saved yet')
g = world(); save_fake(g); g.ground = 9.0; pick(g, 'Teleport', 'Save this spot')
check('saving writes the ini once, with the spot on the ground', g.saves == [(1000, 2000, 90)] and 'Spot saved' in g.texts(), (g.saves, g.texts()))
g.moved.clear(); g.loaded.clear(); g.ran_ = []
for i, v in enumerate((-500.0, 40.0, 30.0)): g.wf(g.ped + 0x34 + 4 * i, v)
g.goto('Go to saved spot'); g.tap(A)
check('and goes back there', g.ran_ == [0x3CB, 0x55] and close(g.moved[0][2], (100.0, 200.0, 10.0)), (g.ran_, g.moved))
g = world(); save_fake(g, 0); g.ground = 9.0; pick(g, 'Teleport', 'Save this spot')
check('a failed write keeps the old spot and says so', bytes(g.e.uc.mem_read(SPOT, 12)) == bytes(12) and 'Could not write CrystalHD.ini' in g.texts(), g.texts())
g = world(); save_fake(g); g.e.w32(0x3CFC6C, 4); refused('saving inside a building', pick(g, 'Teleport', 'Save this spot'), 'Not inside a building')
check('and writes nothing', g.saves == [])
g = world(); e = g.e; e.uc.mem_write(SPOT, struct.pack('<3i', 30000, 0, 0))
refused('a spot off the map', pick(g, 'Teleport', 'Go to saved spot'), 'The saved spot is off the map')

# ---------------------------------------------------------------- flip car
def flags(g): return [o[-1] for o in g.ops if o[0] == 't']
def vec(g, a): return tuple(g.rf(a + 4 * i) for i in range(3))
def setv(g, a, v):
    for i, x in enumerate(v): g.wf(a + 4 * i, x)
g = world(); refused('flip on foot', pick(g, 'Flip car upright'), 'Get in a car first')
g = world(); drive(g, 1); refused('flip a boat', pick(g, 'Flip car upright'), 'Get in a car first')
for heading, what in (((0.6, 0.8, 0.0), 'on its roof'), ((0.3, 0.4, 0.866), 'nose up')):
    g = world(); drive(g)
    setv(g, VEH + 4, (1.0, 0.0, 0.0)); setv(g, VEH + 0x14, heading); setv(g, VEH + 0x24, (0.0, 0.0, -1.0))
    pick(g, 'Flip car upright')
    check('flip %s: the car is lifted a metre' % what, len(g.moved) == 1 and close(g.moved[0][2], (100.0, 200.0, 11.0)), g.moved)
    check('flip %s: level, upright, same heading' % what,
          close(vec(g, VEH + 4), (0.8, -0.6, 0.0)) and close(vec(g, VEH + 0x14), (0.6, 0.8, 0.0)) and close(vec(g, VEH + 0x24), (0.0, 0.0, 1.0)),
          (vec(g, VEH + 4), vec(g, VEH + 0x14), vec(g, VEH + 0x24)))

# ---------------------------------------------------------------- the mission marker
TRACES, POOL = 0x441368, DATA + 0xF000
def trace(g, i, type_, pos=(0, 0, 0), handle=0, sprite=0, display=2, used=1):
    t = TRACES + 0x38 * i; e = g.e
    e.w32(t + 4, type_); e.w32(t + 8, handle); setv(g, t + 0x18, pos)
    e.w8(t + 0x27, used); e.uc.mem_write(t + 0x32, struct.pack('<HH', display, sprite))
def marked(g):
    for i in range(75): g.e.w8(TRACES + 0x38 * i + 0x27, 0)
    return g
def go(g): return pick(g, 'Teleport', 'Go to mission marker')
g = marked(world()); refused('no blip', go(g), 'No marker on the radar')
g = marked(world()); trace(g, 0, 4, (101, 201, 5), sprite=3); trace(g, 1, 4, (101, 201, 5), display=0)
trace(g, 2, 5, (101, 201, 5)); trace(g, 3, 4, (101, 201, 5), used=0)
refused('icons, hidden blips and contacts are not objectives', go(g), 'No marker on the radar')
g = marked(world()); trace(g, 0, 4, (900, 900, 20)); trace(g, 1, 4, (300, 250, 14.5)); go(g)
check('the nearest marked place', close(g.moved[0][2], (300, 250, 15.5)), g.moved)
for type_, pool, size, name in ((1, 0x3CFCC0, 0x5DC, 'car'), (2, 0x3CFCBC, 0x6D8, 'person')):
    g = marked(world()); e = g.e
    ent = DATA + 0xB000
    e.w32(pool, POOL); e.w32(POOL, ent - 2 * size); e.w32(POOL + 4, POOL + 0x40); e.w32(POOL + 8, 8); e.w8(POOL + 0x42, 9)
    e.uc.mem_write(ent, bytes(size)); setv(g, ent + 0x34, (500, 600, 12.0))
    trace(g, 0, type_, handle=0x209); go(g)
    check('a marked %s: set down beside it' % name, len(g.moved) == 1 and close(g.moved[0][2], (503, 603, 12.5)), (g.moved, g.texts()))
g = marked(world()); trace(g, 0, 1, handle=0x209); e = g.e
e.w32(0x3CFCC0, POOL); e.w32(POOL, DATA); e.w32(POOL + 4, POOL + 0x40); e.w32(POOL + 8, 8); e.w8(POOL + 0x42, 1)
refused('a blip whose car has gone', go(g), 'No marker on the radar')
# a marker whose height nothing says
g = marked(world()); trace(g, 0, 4, (300, 250, -100)); g.ground = None; go(g)
check('height unknown: held high while it loads', close(g.moved[0][2], (300, 250, 61.0)), g.moved)
for _ in range(5): g.frame()
check('held again each frame', len(g.moved) >= 4 and close(g.moved[-1][2], (300, 250, 61.0)), g.moved)
g.ground = 12.0; g.frame()
check('set down once there is ground', close(g.moved[-1][2], (300, 250, 13.0)), g.moved[-1])
n = len(g.moved); g.frame(); g.frame()
check('and then left alone', len(g.moved) == n)
g = marked(world()); trace(g, 0, 4, (300, 250, -100)); g.ground = None; go(g)
for _ in range(125): g.frame()
check('no ground at all: back where he was', close(g.moved[-1][2][:2], (100.0, 200.0)) and close(g.moved[-1][2][2:], (10.0,)), g.moved[-1])
n = len(g.moved); g.frame(); g.frame()
check('and then left alone', len(g.moved) == n)

# ---------------------------------------------------------------- hidden packages
PICKUPS, MODEL_ID, BLIPS = 0x4361A0, 383, 0x9F95E
def near_call(at): return at + 5 + struct.unpack('<i', bytes(g.e.uc.mem_read(at + 1, 4)))[0]
g = world()
for site in (0x11B526, 0x8D3D0):
    check('the radar is drawn through the new call at %x' % site, g.e.r8(site) == 0xE8 and near_call(site) == S['exp_blips_stub'])
def packages(g, *list_):
    e = g.e
    e.uc.mem_write(PICKUPS, bytes(0x34 * 336)); e.uc.mem_write(0x2C2B18, struct.pack('<h', MODEL_ID))
    for i, (pos, kind, model, gone) in enumerate(list_):
        p = PICKUPS + 0x34 * (i * 7 + 3); setv(g, p, pos)
        e.w8(p + 0x2E, kind); e.w8(p + 0x2F, gone); e.uc.mem_write(p + 0x22, struct.pack('<h', model))
def P(x, y, z=10.0, kind=6, model=MODEL_ID, gone=0): return ((x, y, z), kind, model, gone)
def radar(g, map_=0):
    """one call of the radar's blips: the quads drawn after them"""
    e = g.e
    setv(g, 0x44246C, (100.0, 200.0)); g.wf(0x36ECE0, 100.0); g.wf(0x36EBD4, 1.0); g.wf(0x36EBD8, 0.0)
    e.w8(0x39637D, 1); e.w8(0x440EA1, map_); g.wf(0x39BC30, 0.0); g.wf(0x39BC34, 1.0)
    if map_: g.wf(0x440EAC, 1.0); g.wf(0x440EB0, 0.0); g.wf(0x440EB4, 0.0)
    drawn, order = [], []
    def quad(e):
        esp = e.reg(UC_X86_REG_ESP); assert e.r32(esp + 4) == 7 and e.r32(esp + 12) == 4
        a = e.r32(esp + 8)
        drawn.append((tuple((g.rf(a + 28 * i), g.rf(a + 28 * i + 4)) for i in range(4)), e.r32(a + 16)))
    e.fn[0x12EEA6] = quad
    e.fn[0x1CE490] = lambda e: order.append('state')
    e.fn[BLIPS] = lambda e: order.append('blips')
    e.call(S['exp_blips_stub'], max_ins=3000000)
    check('the radar\'s own blips are still drawn, first', order[:1] == ['blips'])
    return drawn
def centre(q):
    xs = [p[0] for p in q[0]]; ys = [p[1] for p in q[0]]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
def shape(q):
    pts = set((round(x, 2), round(y, 2)) for x, y in q[0])
    if len(pts) == 4: return 'square'
    ys = sorted(y for x, y in pts)
    return 'up' if ys[1] == ys[2] else 'down'

def packs_on(g):
    experimental(g)
    g.goto('Hidden packages on map')
    return g
g = packs_on(world()); packages(g, P(130, 200), P(130, 210)); g.frame()
check('off at first', 'OFF' in g.texts() and radar(g) == [])
check('the number left is shown', 'Packages still hidden: 2' in g.texts(), g.texts())
g.tap(A)
check('switched on', 'ON' in g.texts() and g.helps == [('Cheat activated', 1, 0, 0)], (g.texts(), g.helps))
for n, want in ((0, '0'), (9, '9'), (10, '10'), (100, '100')):
    packages(g)
    e = g.e
    for i in range(n):
        p = PICKUPS + 0x34 * i; e.w8(p + 0x2E, 6); e.w8(p + 0x2F, 0); e.uc.mem_write(p + 0x22, struct.pack('<h', MODEL_ID))
    g.frame()
    check('footer counts ' + want, 'Packages still hidden: ' + want in g.texts(), g.texts())
g.frame(L3, R3); g.frame()
packages(g, P(130, 200, 30.0), P(600, 200), P(60, 200, -5.0, gone=0))
d = radar(g)
check('the radar marks those in range only, outline then green', len(d) == 4 and [q[1] for q in d] == [0xE6000000, 0xFF60E870] * 2, d)
check('above him: points up; below: points down', shape(d[1]) == 'up' and shape(d[3]) == 'down', [shape(q) for q in d])
check('east of him is right of west of him', centre(d[1])[0] > centre(d[3])[0], (centre(d[1]), centre(d[3])))
packages(g, P(100, 230), P(100, 170)); d = radar(g)
check('north of him is above south of him', centre(d[1])[1] < centre(d[3])[1], (centre(d[1]), centre(d[3])))
packages(g, P(130, 200))
d = radar(g); check('level with him: a square', len(d) == 2 and shape(d[1]) == 'square')
here = centre(d[1])
packages(g, P(200, 200))
edge = centre(radar(g)[1])
packages(g, P(900, 200), P(2000, 200))
d = radar(g)
check('none in range: the way to the nearest, at the edge', len(d) == 2 and abs(centre(d[1])[0] - edge[0]) < 0.6 and abs(centre(d[1])[1] - edge[1]) < 0.6, (d and centre(d[1]), edge))
packages(g, P(130, 200, gone=1), P(130, 200, kind=2), P(130, 200, model=200))
check('collected ones and other pickups are not marked', radar(g) == [])
packages(g, P(130, 200), P(900, 900), P(-900, -900))
d = radar(g, map_=1)
check('the map shows every one', len(d) == 6, len(d))
g.e.w8(0x43F43D, 1); check('nothing in a cutscene', radar(g) == []); g.e.w8(0x43F43D, 0)
g.e.w8(CHON, 0); check('nothing with the cheat menu turned off', radar(g) == []); g.e.w8(CHON, 1)

print(n_ok, 'checks passed')
