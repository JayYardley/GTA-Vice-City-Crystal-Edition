"""Amethyst menu drawing: every page at every size, quads well formed, glint over time, renderer refusing quads."""
import sys
from menu_harness import *
xbe = open(sys.argv[1], 'rb').read()
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)
def area(p): return (p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[1][1] - p[0][1]) * (p[2][0] - p[0][0])
def quads_ok(ops, W, H):
    bad = []
    for o in ops:
        if o[0] != 'q': continue
        tl, bl, tr, br = o[1]
        for x, y, _ in o[1]:
            if not (-2 <= x <= W + 2 and -2 <= y <= H + 2): bad.append(('off screen', o))
        for t in ((tl, tr, bl), (bl, tr, br)):              # both triangles the console draws must face the same way
            if area(t) < -0.6: bad.append(('backwards', o, area(t)))
    return bad
ROWS = (9, 7, 5, 7, 19)                                            # settings rows + Mod Hub + Restart
for W, H in ((640, 480), (720, 480), (720, 576), (1280, 720), (1920, 1080)):
    e = boot(xbe, W=W, H=H)
    total = 0
    for tab in range(5):
        for sel in range(ROWS[tab]):
            e.w8(TAB, tab); e.w8(SEL, sel); e.w8(HUB, 0)
            ops = draw(e); bad = quads_ok(ops, W, H); total += len(ops)
            assert not bad, (W, H, tab, sel, bad[:3])
    for hub in (1, 2):
        for hs in (0, 1):
            e.w8(TAB, 0); e.w8(HUB, hub); e.w8(HSEL, hs)
            bad = quads_ok(draw(e), W, H); assert not bad, (W, H, hub, bad[:3])
    check('%dx%d: every page, row and Mod Hub screen draws well-formed shapes on screen' % (W, H), True)
# the glint: any time of the cycle stays on the row; absent outside the sweep
e = boot(xbe); e.w8(TAB, 0); e.w8(SEL, 0); e.w8(HUB, 0)
counts = []
for t in (0, 1, 100, 600, 1100, 1199, 1200, 2000, 3199, 3200, 0xFFFFFFF0):
    e.fake[0x19982D] = t
    ops = draw(e); assert not quads_ok(ops, 1280, 720), t
    counts.append(len(ops))
check('glint: drawn only during the sweep, on screen at every time', counts[3] > counts[6] == counts[7] == counts[8], counts)
# a renderer in the failed state takes no quads; the menu must still finish
import menu_harness as m
e = boot(xbe); e.w8(TAB, 1); e.w8(SEL, 0); e.w8(HUB, 0)
w32 = e.w32
def keep_failed(a, v): w32(a, 1 if a == m.CTX + 0x14 else v)
e.w32 = keep_failed
ops = draw(e)
check('renderer refusing quads: menu finishes, nothing is written', not [o for o in ops if o[0] in 'rq'] and any(o[0] == 't' for o in ops))
print('ALL PASS', n_ok)
