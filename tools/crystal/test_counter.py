"""The frame rate and memory counter.  usage: test_counter.py xbe   (run from the folder with cheat_sym.json)"""
import sys, struct
exec(open('test_cheats.py').read().split('# ---------------------------------------------------------------- opening and closing')[0])
MODE, OX, OY, SZ = 0x609FF4, 0x609FF5, 0x609FF6, 0x609FF7
STUB = KERN + 0x340
def make(mode, W=640, H=480, squeeze=1.0, free=3200, x=0, y=0, size=100):
    g = G(W=W, H=H, squeeze=squeeze, on=0)
    g.e.w32(0x28E060, STUB); g.e.uc.mem_write(STUB, b'\xc2\x04\x00')
    def stats(e):
        e.uc.mem_write(e.r32(e.reg(UC_X86_REG_ESP) + 4), struct.pack('<9I', 36, 16384, free, 0, 0, 0, 0, 0, 0))
        g.retn(e, 4)
    g.e.fn[STUB] = stats
    g.e.w32(0x39BE98, 15 * 1048576 + 300000); g.e.w32(0x2C56E8, 18 * 1048576)
    for ptr, n, used in ((0x3CFCBC, 140, 37), (0x3CFCC0, 110, 21)):
        pool = DATA + (0x9000 if ptr == 0x3CFCBC else 0x9200); flags = pool + 0x40
        g.e.w32(ptr, pool); g.e.w32(pool, 0); g.e.w32(pool + 4, flags); g.e.w32(pool + 8, n)
        g.e.uc.mem_write(flags, bytes([1] * used + [0x81] * (n - used)))
    for a, v in ((MODE, mode), (OX, x), (OY, y), (SZ, size)): g.e.w8(a, v & 255)
    g.e.w32(0x2C0908, H)
    return g
def run(g, frames=70, ms=16):
    for _ in range(frames): g.frame(ms=ms)
    return g.texts()
g = make(0); check('off: nothing drawn', not run(g))
g = make(1); t = run(g)
check('basic: frame rate and free memory', 'FPS' in t and 'MB FREE' in t and '63' in t and '12.5' in t and 'PERFORMANCE' not in t, t)
g = make(2); t = run(g)
check('advanced: the rows', all(w in t for w in ('PERFORMANCE', 'FPS', 'Frame', 'Worst', 'RAM free', 'Streaming', 'People', 'Vehicles')), t)
check('advanced: the figures', '37' in t and '21' in t and '64 MB' in t and '18 MB' in t, t)
t = run(make(1), ms=40)
check('a slower game reads lower', '25' in t, t)
g = make(2); run(g); keep = bytes(g.e.uc.mem_read(0x5185E8, 88)); g.draw()
check('text settings put back', bytes(g.e.uc.mem_read(0x5185E8, 88)) == keep)
g = make(2); run(g); g.e.w8(0x373924, 1); g.draw()
check('not drawn while paused', not g.ops)
for W, H, sq in ((640, 480, 1.0), (640, 480, 4 / 3), (1280, 720, 1.0)):
    for x, y, size in ((0, 0, 100), (50, 95, 160), (-50, -5, 160), (50, -5, 60)):
        g = make(2, W, H, sq, x=x, y=y, size=size); run(g)
        rs = [o for o in g.ops if o[0] == 'r']
        check('on screen %dx%d sq %.2f at %d,%d x%d' % (W, H, sq, x, y, size),
              rs and all(o[1] >= -0.5 and o[2] >= -0.5 and o[3] <= W + 0.5 and o[4] <= H + 0.5 for o in rs),
              (min(o[1] for o in rs), min(o[2] for o in rs), max(o[3] for o in rs), max(o[4] for o in rs)) if rs else None)
# the calibration screen: a sample there, marked as row 20, and none in game at the same time
g = make(1); ST = DATA + 0x100; g.e.uc.mem_write(ST, b'\0' * 0x100); g.e.w32(ST, 2); g.e.w32(S['gone'], 0)
for i in range(32): g.e.w32(0x5E9F20 + 4 * i, 0x5E0000 + i)
marks = []
g.e.fn[0x5E3A2D] = lambda e: marks.append(e.r32(e.reg(UC_X86_REG_ESP) + 8))
g.ops = []; g.e.call(S['cheat_cal_draw'], args=(ST, 0x1234), max_ins=3000000)
check('calibration: the sample, marked as row 20', 'MB FREE' in g.texts() and marks == [20], (g.texts(), marks))
g.draw(); check('... and not the in-game one over it', not g.ops, g.texts())
g.e.w32(S['gone'], 1 << 20); g.ops = []; g.e.call(S['cheat_cal_draw'], args=(ST, 0x1234), max_ins=3000000)
check('hidden on the calibration screen', not g.ops)
g.now += 2000; t = run(g)
check('but still shown in game', 'MB FREE' in t, t)
# settings text
buf = DATA + 0x300; at = DATA + 0x380
g = make(0)
def line(s): g.e.uc.mem_write(buf, s.encode()); g.e.call(0x62C705, args=(buf, buf + len(s)))
g.e.call(0x62C70A)
check('defaults: off, top middle, full size', [g.e.r8(a) for a in (MODE, OX, OY, SZ)] == [0, 0, 0, 100])
for s in ('Counter=2', 'CounterX=-20', 'CounterY=+40', 'CounterSize=130'): line(s + '\r')
check('the four keys load', [g.e.r8(a) for a in (MODE, OX, OY, SZ)] == [2, 236, 40, 130], [g.e.r8(a) for a in (MODE, OX, OY, SZ)])
for s in ('Counter=7', 'CounterX=900', 'CounterY=banana', 'CounterSize=5'): line(s + '\r')
check('bad values leave that line alone', [g.e.r8(a) for a in (MODE, OX, OY, SZ)] == [2, 236, 40, 130])
g.e.uc.mem_write(at, struct.pack('<4H', 0, 2, 6, 10)); g.e.uc.mem_write(buf, b'?' * 16); g.e.call(0x62C700, args=(buf, at))
check('and are written back in the same form', bytes(g.e.uc.mem_read(buf, 13)) == b'2?-20?+40?130', bytes(g.e.uc.mem_read(buf, 13)))
print('%d checks passed' % n_ok)
