"""The game's Display page: rows say Crystal Config, only the top one can be used.  Usage: test_p90.py P90.xbe"""
import sys, struct, capstone
from menu_harness import *
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ESP
xbe = open(sys.argv[1], 'rb').read()
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
def tgt(e, a): return int(next(cs.disasm(bytes(e.uc.mem_read(a, 5)), a)).op_str, 16)
HEAP = 0x30000000; MAIN = HEAP; SCENE = HEAP + 0x100; LIST = HEAP + 0x300; BASE = HEAP + 0x1000
def scene(e, count=0x158):
    e.uc.mem_write(BASE, bytes(0x158 * 0x110))
    e.w32(0x5A4B68, 0x2B2690); e.w32(0x5A4B6C, MAIN); e.w32(MAIN + 0x24, SCENE)
    e.w32(SCENE, 1); e.w32(SCENE + 0xB4, count); e.w32(SCENE + 0xB0, LIST)
    e.w32(LIST, BASE); e.w32(LIST + 4, count); e.w32(LIST + 0xC, 0x110)
    groups = {}
    for i, (g, n) in enumerate(((298, 4), (299, 4), (305, 4), (306, 6))):
        o = BASE + g * 0x110; l = HEAP + 0x400 + i * 0x40; k = HEAP + 0x20000 + i * 0x1000
        e.w32(o, 1); e.w32(o + 0xB4, n); e.w32(o + 0xB0, l); e.w32(o + 8, 4)
        e.w32(l, k); e.w32(l + 4, n); e.w32(l + 0xC, 0x110); groups[g] = [k + j * 0x110 for j in range(n)]
    return groups
def game():
    e = boot(xbe); e.uc.mem_map(HEAP, 0x40000)
    e.w8(0x5A4BB4, 1); e.w32(0x5A5218, 6); e.w32(0x5A521C, 6); e.w32(0x5D4230, 0)
    return e
def u16(e, a):
    s = ''
    while True:
        c = struct.unpack('<H', bytes(e.uc.mem_read(a, 2)))[0]
        if not c: return s
        s += chr(c); a += 2
STR = HEAP + 0x30000
# ---- what the text routine is handed ----
e = game(); groups = scene(e); e.uc.mem_write(STR, 'Brightness\0'.encode('utf-16le'))
entry = tgt(e, 0x5D50A2); seen = []
e.fn[0x1A75A0] = lambda e: seen.append((u16(e, e.r32(e.reg(UC_X86_REG_ESP) + 8)), e.r32(e.reg(UC_X86_REG_ESP) + 4), e.reg(UC_X86_REG_EBX)))
def text(obj):
    seen.clear(); e.call(entry, args=(0x1111, STR, 3, 4, 5), ebx=obj, max_ins=20000); return seen[0] if seen else None
want = ['CrYSTAl CONFIG', 'SCrEEN, HUD & GrAPHICS', 'WOrlD & CAmErA', 'CONTrOlS & mOD HUB', 'PrESS A TO OPEN']
for first in (300, 307):
    got = [text(BASE + (first + i) * 0x110) for i in range(5)]
    check('rows %d-%d read %s' % (first, first + 4, ' / '.join(want)), [g[0] for g in got] == want and all(g[1] == 0x1111 for g in got) and
          [g[2] for g in got] == [BASE + (first + i) * 0x110 for i in range(5)], got)
check('every On/Off and radar value is left undrawn', all(text(o) is None for g in groups.values() for o in g))
check('other text is untouched', text(BASE + 296 * 0x110) == ('Brightness', 0x1111, BASE + 296 * 0x110) and text(0x1234560)[0] == 'Brightness'
      and text(BASE + 312 * 0x110)[0] == 'Brightness')
scene(e, 0x157)
check('a menu that is not the stock one is left alone', text(BASE + 300 * 0x110)[0] == 'Brightness')
e.w32(0x5A4B6C, 0); check('no menu at all: left alone, no fault', text(BASE + 300 * 0x110)[0] == 'Brightness')

# ---- the scene draw ----
draw_at = tgt(e, 0x5D5033); BAR = 297 * 0x110
def mat(e, i): return [struct.unpack('<f', bytes(e.uc.mem_read(BASE + i * 0x110 + 0x10 + 4 * k, 4)))[0] for k in (0, 12, 13)]
def setmat(e, i, xs, x, y):
    for k, v in ((0, xs), (12, x), (13, y)): e.uc.mem_write(BASE + i * 0x110 + 0x10 + 4 * k, struct.pack('<f', v))
e = game(); during = {}
def inner(e):
    during.update(bar=e.r32(BASE + BAR + 8), hl=[mat(e, 7), mat(e, 8)])
    e.uc.reg_write(UC_X86_REG_EAX, 0xABCD)
e.fn[0x1AF920] = inner
def run(row_mat, count=0x158, state=6):
    scene(e, count); e.w32(BASE + BAR + 8, 0x14); e.w32(0x5A5218, state)
    for i in (7, 8): setmat(e, i, *row_mat); e.w32(BASE + i * 0x110 + 8, 4)
    during.clear(); e.call(draw_at, args=(0x777,), max_ins=20000)
    return e.reg(UC_X86_REG_EAX)
near = lambda a, b: all(abs(x - y) < 0.01 for x, y in zip(a, b))
r = run((0.99998, 196.6, -159.2))
check('the brightness bar is left out while the page draws, then put back', during['bar'] == 0x10 and e.r32(BASE + BAR + 8) == 0x14 and r == 0xABCD, (during, r))
check('top row: the highlight is drawn as wide as the others, then put back', all(near(m, (3.0, 318.45, -159.2)) for m in during['hl']) and
      all(near(mat(e, i), (0.99998, 196.6, -159.2)) for i in (7, 8)), during['hl'])
for other in ((2.99995, 318.45, -205.25), (0.75, 528.6, -396.75), (1.0, 140.0, -40.0)):
    run(other); assert all(near(m, other) for m in during['hl']), other
check('the highlight is not touched anywhere else', True)
run((1.0, 196.6, -159.2), state=3); check('... nor on another page', all(near(m, (1.0, 196.6, -159.2)) for m in during['hl']))
run((1.0, 196.6, -159.2), count=0x99); check('not the stock menu: nothing changed', during['bar'] == 0x14 and near(during['hl'][0], (1.0, 196.6, -159.2)))

# ---- buttons ----
pad_at = tgt(e, 0x5D512B)
e = game(); scene(e)
def pad(i, row, value=0x80, qualified=1, popup=0, state=6):
    for a in (0x5D4070, 0x5D4078, 0x5D407C, 0x5D405C): e.w32(a, 0)
    e.w32(0x5D4080, qualified); e.w32(0x5D4410, row); e.w32(0x5D4230, popup); e.w32(0x5A5218, state); e.w32(0x5A521C, state)
    e.call(pad_at, args=(i, value), max_ins=20000)
    return e.reg(UC_X86_REG_EAX), e.r32(0x5D4070)
NAMES = 'up down left right A B X LT RT'.split()
got = {NAMES[i]: pad(i, 0x28) for i in range(9)}
check('top row: up, down, left, right and A never reach the game', [got[n][0] for n in NAMES[:5]] == [1] * 5, got)
check('top row: B and the rest still do', [got[n][0] for n in NAMES[5:]] == [0] * 4, got)
check('A on the top row is noted, to open Crystal Config', got['A'][1] == 4, got)
check('below the top row only Up gets through', pad(0, 0x2A)[0] == 0 and [pad(i, 0x2A)[0] for i in (1, 2, 3, 4)] == [1] * 4)

check('if Crystal Config cannot open, the buttons stay the game\'s (the page cannot stick)', [pad(i, 0x28, qualified=0)[0] for i in range(9)] == [0] * 9)
check('other pages get every button', [pad(i, 0x28, qualified=0, state=3)[0] for i in range(9)] == [0] * 9)
scene(e, 0x99); check('not the stock menu: up and down are the game\'s', [pad(i, 0x28, qualified=0)[0] for i in (0, 1)] == [0, 0])
scene(e)
check('with Crystal Config open everything is kept from the game', [pad(i, 0x28, popup=1)[0] for i in range(9)] == [1] * 9)

# ---- the press opens it ----
def post(row, button=4):
    e = game(); scene(e); e.w32(0x5D4080, 1); e.w32(0x5D4070, button); e.w32(0x5D4074, 0x10); e.w32(0x5D4410, row)
    e.w32(0x5D4418, 0x2D0); e.w32(0x5D4414, 0x500); e.w32(0x5D441C, 0x3C); e.w32(0x5D408C, 0)
    hit = []
    e.fn[0x5D56C2] = lambda e: e.uc.reg_write(UC_X86_REG_EAX, 1)
    for a, tag in ((0x5D851A, 'open'), (0x5D8F4B, 'open'), (0x5D515D, 'hud')):
        e.fn[a] = lambda e, tag=tag: (hit.append(tag), e.uc.reg_write(UC_X86_REG_EAX, 0))
    e.fn[0x5D52EB] = lambda e: (hit.append('abort %d' % e.reg(UC_X86_REG_EAX)),)
    e.call(0x5D5D47, max_ins=40000)
    return hit
check('A on the top row (menu keyframe 40) opens Crystal Config', 'open' in post(0x28), post(0x28))
check('A on a row below opens nothing', 'open' not in post(0x29))
check('A on the old fifth row no longer does', 'open' not in post(0x2C), post(0x2C))
check('the old HUD row no longer switches the HUD', post(0x2B) == [], post(0x2B))
print('ALL PASS', n_ok)
