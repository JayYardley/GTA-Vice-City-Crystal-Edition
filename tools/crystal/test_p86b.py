"""Post FX tab: the three Trails switches, what they save, and the stock Trails switch.
Usage: test_p86b.py P86.xbe"""
import sys, re
from sim_restart import *
xbe = open(sys.argv[1], 'rb').read()
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)
def fresh(): c = Console(xbe, 1280, 720, packs=('Rad Mod',)); c.boot(); return c
def vals(c):
    s = c.state(); return (s['trails'], s['lighting'], s['colour'], s['blur'])
def ini(c):
    f = bytes(c.e.fileb)
    return tuple(int(re.search(rb'\n' + k + rb'=(\d)\r', f).group(1)) for k in (b'Trails', b'TrailsLighting', b'TrailsColour', b'TrailsBlur'))
def put(c, row, on):
    c.goto(1, 3 + row); c.press(3 if on else 2)          # radio "On" is the right button (P92)
def reboot(c): c.press(5); c.resume(); c.powercycle(); c.open()
def stock_toggle(c): c.e.call(0x185542, max_ins=10**6, edx=0x5A4B68); c.open()

c = fresh(); c.open()
check('first run: Trails on with motion blur off, and written that way', vals(c) == (1, 1, 1, 0) and ini(c) == (1, 1, 1, 0), (vals(c), ini(c)))
words = ' '.join(o[7] for o in c.draw(1, 0) if o[0] == 't')
check('the Graphics tab lists frame rate, anti-aliasing and the three switches', all(w in words.lower() for w in ('screen', 'graphics', 'world', 'camera', 'controls', 'frame rate', 'anti-aliasing', 'rich lighting', 'colour boost', 'motion blur')), words)
words = ' '.join(o[7] for o in c.draw(2, 0) if o[0] == 't')
check('the World page has no Trails row', 'ped density' in words.lower() and 'trails' not in words.lower(), words)
c.draw(0, 0)

put(c, 2, 0); check('Motion Blur off: only that changes', vals(c) == (1, 1, 1, 0) and ini(c) == (1, 1, 1, 0), (vals(c), ini(c)))
reboot(c); check('and it is still off after a power cycle', vals(c) == (1, 1, 1, 0), vals(c))
put(c, 0, 0); put(c, 1, 0)
check('all three off: the game flag is off, the last part is remembered', vals(c) == (0, 0, 0, 0) and ini(c) == (0, 0, 1, 0), (vals(c), ini(c)))
reboot(c); check('stays off after a power cycle', vals(c) == (0, 0, 0, 0), vals(c))
stock_toggle(c); check('the stock Trails switch turns the remembered choice back on', vals(c) == (1, 0, 1, 0), vals(c))
stock_toggle(c); check('and off again', vals(c) == (0, 0, 0, 0))
put(c, 2, 1); check('from everything off, turning one part on gives just that part', vals(c) == (1, 0, 0, 1) and ini(c) == (1, 0, 0, 1), (vals(c), ini(c)))

# an ini written by the previous build has none of the new keys
c = fresh(); f = bytes(c.e.fileb)
old = re.sub(rb'; Trails part:[^\n]*\nTrails\w+=[01]\r\n', b'', f)
assert old != f and b'TrailsBlur' not in old
c.ini = old; c.boot(); c.open()
check('older ini: every part on, file not touched', vals(c) == (1, 1, 1, 1) and bytes(c.e.fileb) == old, vals(c))
put(c, 2, 0); reboot(c)
check('older ini: the keys arrive with the first change and hold', vals(c) == (1, 1, 1, 0) and ini(c) == (1, 1, 1, 0), (vals(c), ini(c)))
# hand edits
c = fresh(); c.ini = bytes(c.e.fileb).replace(b'TrailsColour=1', b'TrailsColour=0'); c.boot(); c.open()
check('a value typed into the file is used', vals(c) == (1, 1, 0, 0), vals(c))
# a failed save changes nothing
e = M.boot(xbe, M.default_ini(xbe)); e.uc.mem_write(0x2E5AC, b'\xc2\x04\x00'); e.w8(0x2C5258, 1); e.ini = None
def state(): return (e.r8(0x2C5258), e.r8(0x5A4BF1), e.r8(0x600F40) & 16, e.r8(0x600F54), e.r8(0x600F55), e.r8(0x600F56))
e.w8(0x600F40, e.r8(0x600F40) | 16); e.w8(0x5A4BF1, 1); before = state()
e.w8(M.TAB, 1); e.w8(M.SEL, 4); e.call(0x5D8617, args=(ST, 2), stop=[0x5DAA0F], max_ins=2000000)
check('failed save: nothing changes and it says so', state() == before and e.r8(M.FAIL_) == 1, (before, state(), e.r8(M.FAIL_)))
print('ALL PASS', n_ok)
