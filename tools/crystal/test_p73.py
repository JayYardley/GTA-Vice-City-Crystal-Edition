import sys
from sim_restart import Console, M
xbe = open(sys.argv[1] if len(sys.argv) > 1 else 'P73.xbe', 'rb').read()
D = 'D:\\modpacks'
n = [0, 0]
def check(name, ok, info=''):
    n[0 if ok else 1] += 1
    if not ok: print('FAIL', name, info)
HUB, HSEL, FAIL = M.HUB, M.HSEL, M.FAIL_
def start(packs=(), size=(1280, 720)):
    c = Console(xbe, *size, packs=packs); e = c.boot(); return c, e
def made(e): return D in e.other

for size in ((1280, 720), (640, 480)):
    c, e = start(size=size)
    check('start-up never touches D:\\modpacks as a folder', not made(e) and D not in e.log, e.log)
    check('start-up creates nothing on D:', not any(k.upper().startswith('D:') for k in e.other), list(e.other))
    c.goto(0, 7); c.press(4)
    check('A on Mod Hub with no folder asks first, No selected', e.r8(HUB) == 2 and e.r8(HSEL) == 0 and not made(e), (e.r8(HUB), e.r8(HSEL)))
    ops = M.draw(e)
    words = ' '.join(o[7] for o in ops if o[0] == 't').lower()
    for w in ('if running from an iso, please create the', 'folder yourself manually.', 'no, go back', 'yes, create it', 'default.xbe'):
        check('prompt shows ' + w, w in words, words)
    for o in ops:
        if o[0] == 'r': check('box inside the screen', -1 <= o[1] and o[3] <= size[0] + 1 and o[4] <= size[1] + 1, o)
    for o in ops:
        if o[0] == 't':
            w = sum(M.cs and 0 for _ in ())
    M.render(ops, *size).save('p74-prompt-%dp.png' % size[1])
    c.press(4); check('A A (mashing) goes back and creates nothing', e.r8(HUB) == 0 and not made(e) and e.r32(M.ST) == 1)
    c.press(4); r = c.press(5); check('B on the prompt goes back, menu stays open', e.r8(HUB) == 0 and r == 0 and e.r32(M.ST) == 1 and not made(e))
    c.press(4); c.press(7); c.press(8); check('LT/RT ignored on the prompt', e.r8(HUB) == 2 and e.r8(M.TAB) == 0)
    for down, up in ((1, 0), (3, 2)):
        c.press(down); c.press(down); a = e.r8(HSEL); c.press(up); b = e.r8(HSEL)
        check('selection stops at the ends', (a, b) == (1, 0), (a, b))
    c.press(5); c.press(4); check('asking again starts on No', e.r8(HUB) == 2 and e.r8(HSEL) == 0)
    c.press(1); c.press(4)
    check('Yes creates the folder and opens the list', made(e) and e.r8(HUB) == 1 and e.r8(HSEL) == 0, (made(e), e.r8(HUB)))
    c.press(5); c.press(4); check('no question once the folder exists', e.r8(HUB) == 1)

c, e = start(); e.other[D] = bytearray()                 # folder made by hand, still empty
c.goto(0, 7); c.press(4); check('empty folder made by hand: no question', e.r8(HUB) == 1)
c, e = start(packs=('Rad Mod',))
c.goto(0, 7); c.press(4); check('with packs found: list opens, nothing asked or created', e.r8(HUB) == 1 and not made(e))
c, e = start(); e.fn[0x5E030A] = lambda e: e.uc.reg_write(M.UC_X86_REG_EAX, 0)
c.goto(0, 7); c.press(4); c.press(1); c.press(4)
check('create failing is reported and stays put', e.r8(HUB) == 2 and e.r8(FAIL) == 1 and not made(e))
words = ' '.join(o[7] for o in M.draw(e) if o[0] == 't').lower()
check('failure text shown', 'could not create the folder.' in words, words)
c.press(0); c.press(4); check('can still leave after a failure', e.r8(HUB) == 0 and e.r8(FAIL) == 0)
print('%d passed, %d failed' % tuple(n))
