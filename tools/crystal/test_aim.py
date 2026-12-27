"""First-person aim: the game's own aim-camera code runs from its pad read to the angle update; only the pad is fed."""
import sys, struct
from menu_harness import *
from unicorn.x86_const import *

xbe = open(sys.argv[1], 'rb').read()
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)

PAD, LX, LY, RX, RY = 0x441058, 0x441070, 0x441072, 0x441074, 0x441076
CAM, TMP, FR = STACK + 0x20000, STACK + 0x21000, STACK + 0x90000
FLG, SENS, SMOOTH, ACCEL = 0x600F40, 0x600FD0, 0x600FD1, 0x600FD2
# name: (start = the push of the pad before the read, end = past the angle update, camera register, mode)
CAMS = {'rifle (M4, Ruger, M60)': (0x76BBF, 0x76D13, 'edi', 34), 'helicopter gun': (0x76BBF, 0x76D13, 'edi', 45),
        'rocket launcher': (0x777BB, 0x778AB, 'ebx', 8), 'sniper': (0x77E21, 0x77EF2, 'ebx', 7)}

def rig(modern=True, sens=10, smooth=0, accel=0, invert=0, ini=None):
    e = boot(xbe, ini)
    e.w8(FLG, (e.uc.mem_read(FLG, 1)[0] & ~4) | (4 if modern else 0))
    if ini is None: e.w8(SENS, sens); e.w8(SMOOTH, smooth); e.w8(ACCEL, accel)
    e.w32(0x52A4B8 + 22 * 4, 0); e.w32(0x52A4B8 + 23 * 4, 1)          # the preset: aim on the left stick
    e.uc.mem_write(0x373954, struct.pack('<f', 1.0))
    e.w8(0x5A522C, 1)                                       # the front end object exists
    e.w8(0x5A4B68 + 0x88, invert)                           # its invert-look option
    return e

def pad(e, lx=0, ly=0, rx=0, ry=0): e.uc.mem_write(LX, struct.pack('<4h', lx, ly, rx, ry))

def next_frame(e):                                       # the hook at the end of the game's pad update
    hook = tgt(e, 0x93B96)
    e.call(hook, ebx=PAD, stop=0x93EA6)

def tgt(e, at): return (at + 5 + struct.unpack('<i', bytes(e.uc.mem_read(at + 1, 4)))[0]) & 0xFFFFFFFF

def turn(e, which='sniper', frame=True):
    """one frame of that camera: (how far it turned across, up/down)"""
    start, end, reg, mode = CAMS[which]
    if frame: next_frame(e)
    e.uc.mem_write(CAM, bytes(0x400)); e.uc.mem_write(TMP, bytes(64))
    e.w32(CAM + 0xC, mode); e.uc.mem_write(CAM + 0xB4, struct.pack('<f', 70.0)); e.w8(FR + 0x73, 1)
    e.w32(FR + 0x6C, 0)
    kw = dict(edi=CAM) if reg == 'edi' else dict(ebx=CAM)
    if which in ('rifle (M4, Ruger, M60)', 'helicopter gun'): kw['ebx'] = PAD
    else: kw['esi'] = PAD
    ip = e.call(start, ebp=FR, stop=end, eax=TMP, ecx=TMP + 16, **kw)
    assert ip == end, (which, hex(ip))
    a, b = struct.unpack('<f', bytes(e.uc.mem_read(CAM + 0xBC, 4)))[0], struct.unpack('<f', bytes(e.uc.mem_read(CAM + 0xAC, 4)))[0]
    return a, b

near = lambda a, b, tol=0.03: abs(a - b) <= tol * max(abs(a), abs(b), 1e-6)

v, m = rig(modern=False), rig()
for name in CAMS:
    for label, left, right in (('right', dict(lx=127), dict(rx=127)), ('left', dict(lx=-127), dict(rx=-127)),
                               ('down', dict(ly=127), dict(ry=127)), ('up', dict(ly=-127), dict(ry=-127))):
        pad(v, **left); want = turn(v, name)
        pad(m, **right); got = turn(m, name)
        check('%s: full right stick %s turns as the left stick did' % (name, label),
              any(abs(c) > 1e-4 for c in want) and near(got[0], want[0]) and near(got[1], want[1]), (got, want))
    pad(m, lx=127, ly=127); check('%s: Modern ignores the left stick' % name, turn(m, name) == (0.0, 0.0))
    pad(v, rx=127, ry=127); check('%s: Vanilla ignores the right stick' % name, turn(v, name) == (0.0, 0.0))

vi, mi = rig(modern=False, invert=1), rig(invert=1)
pad(vi, ly=127); pad(mi, ry=127); pad(v, ly=127)
a, b, c = turn(vi), turn(mi), turn(v)
check('the invert option flips up/down, the same for both', near(b[1], a[1]) and near(a[1], -c[1]), (a, b, c))

pad(m, rx=127); full = turn(m)[0]
pad(m, rx=15, ry=-12); check('a resting stick with a little drift does nothing', turn(m) == (0.0, 0.0))
pad(m, rx=74); half = turn(m)[0]
check('half stick is a fine-aim quarter speed', near(half / full, 0.254, 0.1), half / full)
pad(m, rx=90, ry=90); d = turn(m)
check('a diagonal turns both ways at once', abs(d[0]) > 0.3 * abs(full) and abs(d[1]) > 0, d)

for sens, want in ((3, 0.3), (15, 1.5), (27, 2.7)):
    s = rig(sens=sens); pad(s, rx=127)
    check('sensitivity %d%% scales the turn %.1f times' % (sens * 10, want), near(turn(s)[0] / full, want), turn(s)[0] / full)

s = rig(smooth=5); pad(s, rx=127)
run = [turn(s)[0] / full for _ in range(40)]
check('smoothing eases in', 0.1 < run[0] < 0.4 and all(x <= y + 1e-6 for x, y in zip(run, run[1:])), run[:5])
check('... and reaches full speed within a quarter of a second or so', run[14] > 0.95, run[14])
pad(s); out = [turn(s)[0] / full for _ in range(12)]
check('... and stops quickly on release', out[0] < 0.7 and out[7] < 0.02, out[:8])
pad(s, rx=127); [turn(s) for _ in range(20)]
for _ in range(20): next_frame(s)                        # aim lowered for a while
pad(s); check('a new aim starts from rest', turn(s) == (0.0, 0.0))

s = rig(accel=10); pad(s, rx=127)
run = [turn(s)[0] / full for _ in range(40)]
check('acceleration winds up to twice the speed when held fully', run[0] < 1.05 and near(run[35], 2.0), (run[0], run[35]))
pad(s, rx=74); eased = turn(s)[0]; [turn(s) for _ in range(10)]
check('... and lets go when the stick eases off', near(turn(s)[0] / half, 1.0), turn(s)[0] / half)
s = rig(accel=10); pad(s, rx=74); run = [turn(s)[0] / half for _ in range(40)]
check('... and never builds below a full push', all(near(x, 1.0) for x in run), run[-3:])
s = rig(accel=5); pad(s, rx=127); run = [turn(s)[0] / full for _ in range(40)]
check('acceleration 5 tops out at one and a half', near(run[-1], 1.5), run[-1])
s = rig(sens=27, accel=10); pad(s, rx=127, ry=127); run = [turn(s) for _ in range(40)]
check('the largest settings stay in range and keep their direction', run[-1][0] * full > 0 and abs(run[-1][0]) < 8 * abs(full), run[-1])

# ---------------------------------------------------------------- sniper zoom: the game's own zoom code
ZIN, ZOUT, TARGET = 16, 18, 0x52F288          # the preset here: zoom in on one button, out on another
def zoom(e, ly=0, btn=None, off=0, fov=50.0):
    e.w32(0x52A4B8 + 20 * 4, ZIN); e.w32(0x52A4B8 + 21 * 4, ZOUT)
    e.uc.mem_write(PAD + 0x18, bytes(0x30)); e.uc.mem_write(LY, struct.pack('<h', ly))
    if btn is not None: e.uc.mem_write(PAD + 0x18 + 2 * btn, struct.pack('<h', 255))
    e.uc.mem_write(PAD + 0x7C, struct.pack('<h', off))
    e.uc.mem_write(CAM, bytes(0x400)); e.uc.mem_write(CAM + 0xB4, struct.pack('<f', fov)); e.uc.mem_write(TARGET, struct.pack('<f', fov))
    assert e.call(0x77FAB, ebp=FR, stop=0x780BB, ebx=CAM) == 0x780BB
    return struct.unpack('<f', bytes(e.uc.mem_read(CAM + 0xB4, 4)))[0]
into, out = zoom(v, btn=ZIN), zoom(v, btn=ZOUT)
check('Vanilla: the zoom buttons zoom', into < 50.0 < out, (into, out))
check('Vanilla: the stick does not zoom', zoom(v, ly=-127) == 50.0 and zoom(v, ly=127) == 50.0)
check('Modern: the zoom buttons no longer zoom', zoom(m, btn=ZIN) == 50.0 and zoom(m, btn=ZOUT) == 50.0)
check('Modern: nothing pushed, no zoom', zoom(m) == 50.0)
check('Modern: stick forward zooms in as the button did', zoom(m, ly=-127) == into, (zoom(m, ly=-127), into))
check('Modern: stick back zooms out as the button did', zoom(m, ly=127) == out, (zoom(m, ly=127), out))
check('... from half way, not before', (zoom(m, ly=-64), zoom(m, ly=-63), zoom(m, ly=63), zoom(m, ly=64)) == (into, 50.0, 50.0, out))
check('... and not while controls are off', zoom(m, ly=-127, off=1) == 50.0)
r = rig(ini=bytes(0x1F70) + b'SniperZoomIn=Y\r\nSniperZoomOut=B\r\n')       # left over from 1.05
check('Modern: an old remap of zoom is ignored', zoom(r, btn=17) == 50.0 and zoom(r, btn=19) == 50.0 and zoom(r, ly=-127) == into)
def rows(e):
    out = []
    e.call(0x620E00 + 5 * 1, args=(0,)); n = e.reg(UC_X86_REG_EAX)                  # on-foot rows
    for i in range(n):
        e.call(0x620E00 + 5 * 2, args=(0, i)); e.call(0x620E00 + 5 * 3, args=(e.reg(UC_X86_REG_EAX),))
        out.append(cstr(e, e.reg(UC_X86_REG_EAX)))
    return out
check('Controls tab, Modern: no sniper zoom rows', len(rows(m)) == 14 and not any('zoom' in x.lower() for x in rows(m)), rows(m))
check('Controls tab, Vanilla: both sniper zoom rows', len(rows(v)) == 16 and [x for x in rows(v) if 'zoom' in x.lower()] == ['Sniper zoom in', 'Sniper zoom out'], rows(v))
r = rig(modern=False, ini=bytes(0x1F70) + b'[Crystal]\r\nModernCamera=0\r\nSniperZoomIn=Y\r\nSniperZoomOut=B\r\n')
check('Vanilla: a button chosen for zoom works', zoom(r, btn=17) == into and zoom(r, btn=19) == out, (zoom(r, btn=17), zoom(r, btn=19)))
check('... in place of A and X, and the stick still does not zoom', zoom(r, btn=ZIN) == 50.0 and zoom(r, ly=-127) == 50.0)

# ---------------------------------------------------------------- the ini
def settings(text):
    e = boot(xbe, bytes(0x1F70) + text)
    return tuple(e.uc.mem_read(SENS, 3))
check('no keys: 40%, smoothing 5, acceleration 3', settings(b'') == (4, 5, 3), settings(b''))
r = settings(b'AimSensitivity=150\r\nAimSmoothing=00\r\nAimAcceleration=10\r\n')
check('the three keys are read', r == (15, 0, 10), r)
r = settings(b'AimSensitivity=999\r\nAimSmoothing=11\r\nAimAcceleration=x\r\n')
check('bad values are ignored', r == (4, 5, 3), r)
r = settings(b'AimSensitivity=20\r\nAimSmoothing=7\r\n')
check('below the range ignored, one digit accepted', r == (4, 7, 3), r)
print('ALL PASS', n_ok)
