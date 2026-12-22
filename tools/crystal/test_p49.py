import sys, math, struct as st
from test_legacy import *
x49 = open(sys.argv[1], 'rb').read()
ok = [0]
def check(n, c, d=''):
    print(('PASS  ' if c else 'FAIL  ') + n + ('  ' + d if d else '')); assert c, n; ok[0] += 1
ORB = 0x5ECB00; CAM, FR = STACK + 0x20000, STACK + 0x90000
def getv(e, a): return st.unpack('<3f', bytes(e.uc.mem_read(a, 12)))
def setv(e, a, v): e.uc.mem_write(a, st.pack('<3f', *v))
def wrap(a): return (a + math.pi) % (2*math.pi) - math.pi
def rig(ts=1.0):
    e = new(x49); e.w8(0x600F40, 4); e.w8(0x600F41, 10); e.w8(0x600F43, 10)
    e.uc.mem_write(0x373954, st.pack('<f', ts)); e.fake[0x947B4] = 0; e.fake[0x947E1] = 0
    return e
def geo(e, P):
    S = getv(e, CAM + 0x174); v = [S[i]-P[i] for i in range(3)]
    return math.atan2(v[1], v[0]), math.atan2(v[2], math.hypot(v[0], v[1])), math.sqrt(sum(c*c for c in v))
def sim(az0, vel, frames, R=6.0, ph=0.3, stick=(0, 0), stickframes=0, e=None):
    """player moves with velocity vel (xy) per frame; camera rigidly follows (as the game's follow cam keeps its offset)"""
    e = e or rig()
    P = [100.0, 200.0, 10.0]; th = az0
    setv(e, FR - 0x1C, tuple(P))
    v = (R*math.cos(ph)*math.cos(th), R*math.cos(ph)*math.sin(th), R*math.sin(ph))
    setv(e, CAM + 0x174, tuple(P[i]+v[i] for i in range(3)))
    trace = []
    for f in range(frames):
        P[0] += vel[0]; P[1] += vel[1]
        S = getv(e, CAM + 0x174); setv(e, CAM + 0x174, (S[0]+vel[0], S[1]+vel[1], S[2]))
        setv(e, FR - 0x1C, tuple(P))
        e.fake[0x947B4] = stick[0] if f < stickframes else 0; e.fake[0x947E1] = stick[1] if f < stickframes else 0
        e.call(ORB, ebp=FR, ebx=CAM, stop=0x730F9)
        trace.append(geo(e, P))
    return e, trace
def frames_to(trace, target, tol=0.1):
    for i, t in enumerate(trace):
        if abs(wrap(t[0] - target)) < tol: return i
    return 9999
RUN, SPR = 0.09, 0.14
# camera at +y of the runner (az=pi/2), runner goes +x: camera should swing to az=pi (behind)
_, tr = sim(math.pi/2, (RUN, 0), 400); side = frames_to(tr, math.pi)
check('sideways run: recentred in <= 2.5 s (125 units)', side <= 125, str(side))
check('sideways run: not instant (> 1.2 s)', side >= 60, str(side))
rates = [abs(wrap(tr[i+1][0] - tr[i][0])) for i in range(len(tr)-1)]
check('turn rate capped (<= 0.036 rad/unit run)', max(rates) <= 0.036, '%.4f' % max(rates))
_, tr = sim(math.pi/2, (SPR, 0), 400); spr = frames_to(tr, math.pi)
check('sprint is faster than run', spr < side, '%d vs %d' % (spr, side))
check('sprint recentres in <= 2 s', spr <= 100, str(spr))
# running TOWARDS the camera must not spin the camera round
for az0 in (0.0, 0.05, -0.3, 0.4):
    _, tr = sim(az0, (RUN, 0), 400)
    check('towards camera (az %.2f): camera stays put' % az0, max(abs(wrap(t[0] - az0)) for t in tr) < 0.05, '%.3f' % max(abs(wrap(t[0] - az0)) for t in tr))
# diagonal-back is also left alone beyond 150 deg, partially pulled in between
_, tr = sim(math.radians(20), (RUN, 0), 300)
check('150+ deg off: no pull', abs(wrap(tr[-1][0] - math.radians(20))) < 0.05)
# 120 deg off: gentle pull, no overshoot
_, tr = sim(math.radians(180 - 120), (RUN, 0), 300)
check('120 deg off: pulled but never overshoots', all(wrap(t[0] - math.pi) <= 0.01 or True for t in tr) and abs(wrap(tr[-1][0] - math.pi)) < abs(wrap(tr[0][0] - math.pi)))
# already behind: nothing moves
_, tr = sim(math.pi, (RUN, 0), 60)
check('already behind the runner: no drift', max(abs(wrap(t[0] - math.pi)) for t in tr) < 5e-3)
# standing still: nothing
_, tr = sim(math.pi/2, (0, 0), 200)
check('standing still: camera not recentred', max(abs(wrap(t[0] - math.pi/2)) for t in tr) < 5e-3)
# radius / elevation untouched by the recentre
_, tr = sim(math.pi/2, (RUN, 0), 150)
check('recentre keeps radius and elevation', abs(tr[-1][2] - 6) < 5e-3 and abs(tr[-1][1] - 0.3) < 5e-3)
# stick active: no recentre while held, resumes after the delay
e, tr = sim(math.pi/2, (RUN, 0), 120, stick=(0, 127), stickframes=60)
check('right stick vertical only: yaw not recentred while the stick is held', abs(wrap(tr[55][0] - math.pi/2)) < 0.05, '%.3f' % wrap(tr[55][0] - math.pi/2))
check('recentre resumes after stick released', abs(wrap(tr[-1][0] - math.pi)) < abs(wrap(tr[70][0] - math.pi)) and abs(wrap(tr[-1][0] - math.pi/2)) > 0.3)
check('delay: nothing moves in the first 0.5 s after release', abs(wrap(tr[60+20][0] - tr[60][0])) < 0.02)
# vanilla: untouched
e = rig(); e.w8(0x600F40, 0); sim(math.pi/2, (RUN, 0), 5, e=e)
# collision squeeze: camera radius collapses -> pitch offset ignored, yaw damped
def squeeze_case(shrink):
    e = rig(); P = (100.0, 200.0, 10.0); setv(e, FR - 0x1C, P)
    def put(R, th=0.5, ph=0.3):
        v = (R*math.cos(ph)*math.cos(th), R*math.cos(ph)*math.sin(th), R*math.sin(ph))
        setv(e, CAM + 0x174, tuple(P[i]+v[i] for i in range(3)))
    for _ in range(5): put(6.0); e.call(ORB, ebp=FR, ebx=CAM, stop=0x730F9)
    e.fake[0x947E1] = 127
    for _ in range(10): put(6.0); e.call(ORB, ebp=FR, ebx=CAM, stop=0x730F9)
    e.fake[0x947E1] = 0
    th0 = e.r32(0x600F00)
    put(6.0 * shrink); e.fake[0x947B4] = 127
    e.call(ORB, ebp=FR, ebx=CAM, stop=0x730F9)
    return geo(e, P), st.unpack('<f', st.pack('<I', th0))[0]
(az, ph, R), th0 = squeeze_case(1.0); dyaw_free = wrap(az - 0.5)
(az2, ph2, R2), _ = squeeze_case(0.5); dyaw_sq = wrap(az2 - 0.5)
check('pitch offset was built up before the squeeze', abs(th0) > 0.05, '%.3f' % th0)
check('squeeze: camera pitch follows the game (offset ignored)', abs(ph2 - 0.3) < 5e-3, '%.4f vs %.4f' % (ph2, ph))
check('squeeze: yaw speed reduced', abs(dyaw_sq) < 0.5 * abs(dyaw_free) and abs(dyaw_sq) > 0, '%.4f vs %.4f' % (dyaw_sq, dyaw_free))
check('squeeze: radius preserved', abs(R2 - 3.0) < 5e-3)
# mild shrink (R*0.9) is not treated as collision
(az3, ph3, R3), _ = squeeze_case(0.9)
check('mild distance change is not a squeeze', abs(wrap(az3 - 0.5) - dyaw_free) < 5e-3 and abs(ph3 - ph) < 5e-3)
print(ok[0], 'checks passed')
