# P79: anti-aliasing toggle, crosshair drawn texel for pixel
import sys, struct
from sim_restart import *
xbe = open(sys.argv[1], 'rb').read(); ok = [0]
def check(n, c, d=''):
    assert c, (n, d); ok[0] += 1
FRAME = STACK + 0x90000
def mode(c):                                   # what the start-up stub left in the display's multisample field
    return c.e.r32(FRAME - 0x38)
for size, base in (((1280, 720), 0x11), ((640, 480), 0x1021)):
    c = Console(xbe, *size, packs=()); 
    real = Fast.__init__
    c.boot(); e = c.e
    check('%s: default is off' % (size,), c.state()['aa'] == 0 and b'\r\nAntiAliasing=0\r\n' in bytes(e.fileb))
    e.w32(FRAME - 0x38, base); e.call(target(e, 0x5DA8EE), ebp=FRAME, stop=0x175208, max_ins=2 * 10**7)
    check('off: the stock display mode is left alone', mode(c) == base, hex(mode(c)))
    c.open(); c.goto(2, 1); c.press(3)
    check('menu turns it on and writes the ini at once', c.state()['aa'] == 1 and b'\r\nAntiAliasing=1\r\n' in bytes(e.fileb))
    c.powercycle(); e = c.e
    check('still on after a restart', c.state()['aa'] == 1)
    e.w32(FRAME - 0x38, base); e.call(target(e, 0x5DA8EE), ebp=FRAME, stop=0x175208, max_ins=2 * 10**7)
    check('on: 2x multisample', mode(c) == 0x1021, hex(mode(c)))
    c.open(); c.goto(2, 1); c.press(2); c.powercycle()
    check('and off again', c.state()['aa'] == 0)
    # a hand edit is honoured
    c.s = None
    c.ini = bytes(c.e.fileb).replace(b'\r\nAntiAliasing=0\r\n', b'\r\nAntiAliasing=1\r\n'); c.boot()
    check('hand edit of the ini is honoured', c.state()['aa'] == 1)
    c.ini = bytes(c.e.fileb).replace(b'\r\nAntiAliasing=1\r\n', b'\r\nAntiAliasing=7\r\n'); c.boot()
    check('a bad value means off', c.state()['aa'] == 0)
print('ALL PASS', ok[0])
