"""The save screen's and dialog boxes' black backdrop, read by the game's own shape reader from the patched XBE.
usage: test_backdrop.py P107.xbe      (1.1: port/run11.py test_backdrop.py port/P107-rev1.xbe)"""
import sys, struct
from test_legacy import *
from unicorn.x86_const import *

xbe = open(sys.argv[1], 'rb').read()
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)

DATA = STACK + 0x10000
HEAD, PATH, VERTS, ALLOC = DATA, DATA + 0x100, DATA + 0x1000, KERN + 0x400

def rect(w, h):
    """five corners as the menu files hold them: x, y, edge x, edge y, distance round, flag"""
    at = (0.0, 2 * w, 2 * w + 2 * h, 4 * w + 2 * h, 4 * w + 4 * h)
    return b''.join(struct.pack('<5fI', sx * w, sy * h, sx, sy, d, 1)
                    for (sx, sy), d in zip(((1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1)), at))

def read(corners, n=None, flags=0):
    e = Emu(xbe)
    n = len(corners) // 24 if n is None else n
    e.w32(HEAD + 4, n); e.w32(HEAD + 8, flags); e.w32(HEAD + 12, 0)
    e.w32(0x5AC3F4, ALLOC)
    e.fn[ALLOC] = lambda e: e.uc.reg_write(UC_X86_REG_EAX, VERTS)
    e.fn[0x1AB590] = lambda e: e.w32(PATH + 0x14, 0)
    def stream(e):
        sp = e.reg(UC_X86_REG_ESP)
        dst, size = e.r32(sp + 8), e.r32(sp + 12)
        e.uc.mem_write(dst, corners[:size]); e.uc.reg_write(UC_X86_REG_EAX, size)
    e.fn[0x1CD540] = stream
    e.call(0x1AB890, args=(0x1234,), esi=PATH, edi=HEAD)
    assert e.reg(UC_X86_REG_EAX) == PATH, hex(e.reg(UC_X86_REG_EAX))
    assert e.r32(PATH) == VERTS
    return bytes(e.uc.mem_read(VERTS, len(corners)))

def corners(b): return [struct.unpack_from('<4f', b, 24 * i) for i in range(len(b) // 24)]

src = rect(320.2, 239.5)
assert struct.unpack_from('<2I', src) == (0x43A0199A, 0x436F8000)
out = corners(read(src))
# the shape is placed with its centre at (320.2, -239.5) on the 640 x 480 canvas
xs = [320.2 + c[0] for c in out]; ys = [-239.5 + c[1] for c in out]
check('the backdrop now passes every edge of the canvas', min(xs) < -16 and max(xs) > 656 and max(ys) > 16 and min(ys) < -496, (min(xs), max(xs), min(ys), max(ys)))
check('it stays a rectangle with the same corner order and edges',
      [(c[0] > 0, c[1] > 0, c[2], c[3]) for c in out] == [(c[0] > 0, c[1] > 0, c[2], c[3]) for c in corners(src)])
for w, h, name in ((320.2, 240.5, 'a rectangle of another height'), (200.0, 100.0, 'a smaller box'), (265.0, 239.5, 'a narrower box')):
    r = rect(w, h)
    check('%s is left alone' % name, read(r) == r)
tri = rect(320.2, 239.5)[:96]
check('a shape with another number of corners is left alone', read(tri) == tri)
check('an empty shape reads as before', read(b'', n=0) == b'')
print('%d checks passed' % n_ok)
