"""Regrouped tabs, Deadzone Fix on Controls, and scrolling when a tab has more rows than fit.
Usage: test_p88.py P88.xbe"""
import sys, struct
from menu_harness import *
xbe = open(sys.argv[1], 'rb').read()
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)
def labels(ops, W):                       # the menu draws word by word: join the words of each line's label column
    lines = {}
    for o in ops:
        if o[0] == 't' and o[1] < W * 0.34: lines.setdefault(round(o[2] / 4), []).append((o[1], o[7]))
    return [' '.join(t for _, t in sorted(v)).lower().rstrip(' *') for _, v in sorted(lines.items())]
def at(e, tab, sel): e.w8(TAB, tab); e.w8(SEL, sel); e.w8(HUB, 0); return draw(e)
WANT = (('screen calibration', 'resolution', 'brightness', 'hud', 'radar', 'subtitles', 'cutscene bars'),
        ('frame rate', 'anti-aliasing', 'rich lighting', 'colour boost', 'motion blur'),
        ('render distance', 'ped density', 'traffic density'),
        ('camera mode', 'shoulder camera', 'camera speed', 'camera follow', 'fov'))
for W, H in ((640, 480), (720, 576), (1280, 720), (1920, 1080)):
    e = boot(xbe, W=W, H=H)
    for tab, want in enumerate(WANT):
        got = [l for l in labels(at(e, tab, 0), W) if any(l.startswith(w) for w in want)]
        got = got[:len(want)]
        assert all(g.startswith(w) for g, w in zip(got, want)) and len(got) == len(want), (W, H, tab, got)
    check('%dx%d: every tab lists its settings in order, all on screen at once' % (W, H), True)
e = boot(xbe)
w = labels(at(e, 4, 0), 1280)
check('Controls: Deadzone Fix first, then the list selector and the actions',
      w.index('deadzone fix') < w.index('controls for') < w.index('fire / attack'), w)
words = lambda ops: ' '.join(o[7] for o in ops if o[0] == 't').lower()
check('its footer and help follow the row', 'change list' not in words(at(e, 4, 0)) and 'full diagonal' in words(at(e, 4, 0))
      and 'change list' in words(at(e, 4, 1)), words(at(e, 4, 0)))
# give Screen 8 rows (one more than fit) by rewriting the tab table in memory
import capstone
table = bytes((0, 1, 2, 4, 3, 5, 6, 255, 0))                   # I_CAL, I_RES, I_BRT, I_HUD, I_RADAR, I_SUB, I_CUT
i = xbe.index(table); assert xbe.count(table) == 1
va = 0x628000 + (i - xbe.index(bytes(boot(xbe).uc.mem_read(0x628000, 64))))
for W, H in ((640, 480), (1280, 720)):
    e = boot(xbe, W=W, H=H)
    assert bytes(e.uc.mem_read(va, 9)) == table
    e.uc.mem_write(va, bytes((0, 1, 2, 4, 3, 5, 6, 12, 255)))  # ... plus one more row (Frame Rate)
    def rows(sel): return labels(at(e, 0, sel), W)
    top, end = rows(0), rows(7)
    bar = lambda sel: [o for o in at(e, 0, sel) if o[0] == 'r' and o[3] - o[1] < W * 0.02 and o[4] - o[2] > H * 0.1]
    assert 'screen calibration' in top and not any(l.startswith('frame rate') for l in top), top
    assert any(l.startswith('frame rate') for l in end) and 'screen calibration' not in end, end
    assert 'mod hub' in top and 'mod hub' in end
    assert len(bar(0)) == 2 and len(bar(7)) == 2 and bar(7)[1][2] > bar(0)[1][2], (bar(0), bar(7))
    assert any(l.startswith('frame rate') for l in rows(8)), 'on Mod Hub the end stays in view'
    ys = [o[2] for o in at(e, 0, 7) if o[0] == 't' and o[1] < W * 0.2]
    check('%dx%d: an extra row scrolls, with a scroll bar, and Mod Hub stays put' % (W, H), max(ys) <= H)
render(at(boot(xbe), 0, 0), 1280, 720)
print('ALL PASS', n_ok)
