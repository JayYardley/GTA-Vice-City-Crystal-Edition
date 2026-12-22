import os
import sys, math, struct as st
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2]]
exec(open('test_p49.py').read().split("RUN, SPR = 0.09, 0.14")[0])
FOLB, FOVB, PREV, VALID = 0x600F43, 0x600F42, 0x600F64, 0x600F68
RUN = 0.09
def step(k, delta, fixing=0, prev=1.0):
    """one frame where the game's own follow moved the camera by `delta` radians while standing still"""
    e = rig(); e.w8(FOLB, k); e.w8(CAM + 4, fixing)
    e.uc.mem_write(PREV, st.pack('<f', prev)); e.w32(VALID, 1)
    P = (100.0, 200.0, 10.0); setv(e, FR - 0x1C, P); th = prev + delta
    setv(e, CAM + 0x174, (P[0] + 6*math.cos(th), P[1] + 6*math.sin(th), P[2] + 1.0))
    e.uc.mem_write(0x600F6C, st.pack('<2f', P[0], P[1]))
    e.call(ORB, ebp=FR, ebx=CAM, stop=0x730F9)
    return wrap(geo(e, P)[0] - prev)
for k in (1, 4, 7, 10):
    for d in (0.03, -0.05):
        got = step(k, d); check('follow %d takes %d0%% of the game step %.2f' % (k, k, d), abs(got - d*k/10) < 2e-4, '%.4f' % got)
check('unset byte behaves as 6', abs(step(0, 0.05) - 0.03) < 2e-4)
check('L-trigger / game recentre is not slowed', abs(step(4, 0.05, fixing=1) - 0.05) < 2e-4)
check('follow across the +-pi seam', abs(step(4, 0.06, prev=math.pi - 0.02) - 0.024) < 2e-4)
# pull behind the runner scales with the same setting
def side(k):
    e = rig(); e.w8(FOLB, k); P = [100.0, 200.0, 10.0]; th = math.pi/2
    setv(e, FR - 0x1C, tuple(P)); setv(e, CAM + 0x174, (P[0], P[1] + 6, P[2] + 1))
    for f in range(600):
        P[0] += RUN; S = getv(e, CAM + 0x174); setv(e, CAM + 0x174, (S[0] + RUN, S[1], S[2])); setv(e, FR - 0x1C, tuple(P))
        e.call(ORB, ebp=FR, ebx=CAM, stop=0x730F9)
        if abs(wrap(geo(e, P)[0] - math.pi)) < 0.1: return f
    return 9999
t = {k: side(k) for k in (1, 4, 10)}; check('looser setting settles behind later: %s' % t, t[10] < t[4] < t[1])

# ---- FOV hook
import importlib, build_crystal as B
P38 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Crystal-P38-HUD.xbe'), 'rb').read(); B.build(P38); A = dict(B.build.map)
def fov(mode, set_, stock=70.0):
    e = new(x49); e.w8(FOVB, set_); e.w32(CAM + 0xC, mode); e.uc.mem_write(CAM + 0xB4, st.pack('<f', stock))
    e.call(0x730FC, ebx=CAM, stop=0x73102)
    assert e.reg(UC_X86_REG_ESI) == CAM + 0x174
    return st.unpack('<f', bytes(e.uc.mem_read(CAM + 0xB4, 4)))[0]
for m in (3, 4, 18, 22): check('mode %d widened to 90' % m, fov(m, 90) == 90.0)
check('stock setting leaves 70', fov(4, 70) == 70.0); check('unset byte leaves 70', fov(4, 0) == 70.0)
for m in (7, 8, 15): check('mode %d (scope / first person etc.) untouched' % m, fov(m, 90) == 70.0)
check('zoomed value untouched', fov(4, 90, 30.0) == 30.0)

# ---- menu text
def cstr(e, a): return bytes(e.uc.mem_read(a, 40)).split(b'\0')[0]
e = new(x49)
for rid, nm in ((16, b'Camera Follow'), (17, b'FOV')):
    p = A['S_FOL' if rid == 16 else 'S_FOV']; check('label text %d' % rid, cstr(e, p) == nm)
for v, s in ((4, b'4'), (10, b'10'), (70, b'70'), (90, b'90')):
    e.call(A['NUMSTR'], eax=v); check('number text %d' % v, cstr(e, e.reg(UC_X86_REG_EAX)) == s)
print('\n%d checks passed' % ok[0])
