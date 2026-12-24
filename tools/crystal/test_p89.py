"""A background per tab, and the slide-in when LT/RT change tab.  Usage: test_p89.py P89.xbe"""
import sys, struct
from menu_harness import *
xbe = open(sys.argv[1], 'rb').read()
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)
AFROM, ATIME = 0x600F57, 0x600F5C
def clock(e, t): e.fake[0x19982D] = t & 0xFFFFFFFF
def press(e, ev): e.call(0x5D8617, args=(ST, ev), stop=[0x5DAA0F], max_ins=3000000)
def game(W=1280, H=720):
    e = boot(xbe, W=W, H=H); e.w8(0x2C5258, 1); e.uc.mem_write(0x2E5AC, b'\xc2\x04\x00'); e.uc.mem_write(0x600F48, bytes(6)); return e
def frame(e, t): clock(e, t); return draw(e, anim=True)
texts = lambda ops: [o for o in ops if o[0] == 't']
def row_x(ops, word, y):                     # where a row's word is (by its line), and how solid
    for o in texts(ops):
        if o[7].lower() == word and abs(o[2] - y) < 2: return o[1], o[5] >> 24
    return None
def line_of(ops, word): return min(o[2] for o in texts(ops) if o[7].lower() == word)
back = lambda ops: [o for o in ops if o[0] == 'q'][:20]          # gradient grid (12) and the eight shards

e = game()
looks = []
for tab in range(5):
    e.w8(TAB, tab); e.w8(SEL, 0); clock(e, 600); looks.append(back(draw(e)))
check('five tabs, five different backgrounds', all(looks[i] != looks[j] for i in range(5) for j in range(i)))
e.w8(TAB, 0); clock(e, 600); a = back(draw(e)); clock(e, 3600); b = back(draw(e))
check('the shards drift while the menu sits', a != b)
corners = lambda q: [(round(x), round(y)) for o in q for x, y, c in o[1]]
for W, H in ((640, 480), (1280, 720), (1920, 1080)):
    g = game(W, H)
    for tab in range(5):
        g.w8(TAB, tab)
        for t in range(1, 60000, 1700):
            clock(g, t)
            for o in back(draw(g)):
                assert all(-2 <= x <= W + 2 and -2 <= y <= H + 2 for x, y, _ in o[1]), (W, H, tab, t, o)
check('the background never leaves the screen, at any moment of the drift', True)

# ---- changing tab ----
e = game(); clock(e, 50000); press(e, 7)
check('RT: next tab, the change is timed', e.r8(TAB) == 1 and e.r32(ATIME) & ~1 == 50000 and e.r8(AFROM) == 0, (e.r8(TAB), e.r32(ATIME), e.r8(AFROM)))
settled = frame(e, 60000)
yf = line_of(settled, 'frame'); final = row_x(settled, 'frame', yf)
xs = [row_x(frame(e, 50000 + t), 'frame', yf) for t in (0, 40, 80, 120, 160, 200, 400)]
seen = [p for p in xs if p]
check('RT: the rows come in from the right, fading up, and stop exactly in place',
      xs[0] is None and all(p[0] >= q[0] and p[1] <= q[1] for p, q in zip(seen, seen[1:])) and seen[0][0] > final[0] and seen[-1] == final, (xs, final))
check('by 400 ms the whole page is the settled page (snappy)', [o for o in texts(frame(e, 50400))] == texts(frame(e, 60000)) or
      [(o[7], round(o[1]), o[5]) for o in texts(frame(e, 50400))] == [(o[7], round(o[1]), o[5]) for o in texts(settled)])
first = back(frame(e, 50000)); e2 = game(); clock(e2, 50000); old_look = back(draw(e2))
check('the background starts as the old tab\'s and glides to the new one', corners(first) == corners(old_look) and
      [o[1][0][2] for o in first] == [o[1][0][2] for o in old_look] and corners(back(frame(e, 50150))) != corners(old_look))
for t in range(0, 420, 15):
    ops = frame(e, 50000 + t)
    for o in texts(ops):
        assert -0.5 <= o[1] <= 1280, (t, o)
clock(e, 70000); press(e, 8)
check('LT goes back, from the other side', e.r8(TAB) == 0 and e.r8(AFROM) == 0x81)
st8 = frame(e, 80000); yb = line_of(st8, 'brightness'); end = row_x(st8, 'brightness', yb); mid = row_x(frame(e, 70120), 'brightness', yb)
check('LT: the rows come in from the left', mid and mid[0] < end[0], (mid, end))
def inside(ops, W=1280, H=720): return all(-2 <= x <= W + 2 and -2 <= y <= H + 2 for o in ops if o[0] == 'q' for x, y, _ in o[1][:4]) 
e3 = game(); clock(e3, 1000)
for k in range(10):
    t0 = 100000 + 1000 * k; clock(e3, t0); press(e3, 7)
    for t in range(0, 420, 30): assert inside(back(frame(e3, t0 + t))), (k, t)
check('old shards pull back and new ones grow without ever leaving the screen', True)
# mashing the triggers: always lands on a sound page
t = 90000
for k in range(40):
    press(e, 7 if k % 3 else 8); clock(e, t); t += 37
    ops = frame(e, t)
    assert e.r8(TAB) < 5 and any(o[0] == 't' for o in ops)
check('fast trigger presses: every frame draws', True)
# opening the menu
e = game(); e.w32(ATIME, 0); e.w8(AFROM, 0x84); clock(e, 123456)
hook = None
import capstone
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
e.call(0x5D5E90, stop=0x5D8A72, max_ins=100000)
check('opening the menu plays the slide-in', e.r32(ATIME) & ~1 == 123456 and e.r8(AFROM) == 0, (e.r32(ATIME), e.r8(AFROM)))
e = game(); clock(e, 5); press(e, 7); check('a clock that reads 0 still counts', e.r32(ATIME) != 0)
print('ALL PASS', n_ok)
