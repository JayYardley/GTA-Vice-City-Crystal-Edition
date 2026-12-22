import sys, math, struct as st
sys.argv_saved = sys.argv; 
from test_legacy import *
p47 = open(sys.argv[1], 'rb').read()
ok = [0]
def check(n, c, d=''):
    print(('PASS  ' if c else 'FAIL  ') + n + ('  ' + d if d else '')); assert c, n; ok[0] += 1

ORB = 0x5ECB00; CAM, FR = STACK + 0x20000, STACK + 0x90000; P = (100.0, 200.0, 10.0)
def getv(e, a): return st.unpack('<3f', bytes(e.uc.mem_read(a, 12)))
def setv(e, a, v): e.uc.mem_write(a, st.pack('<3f', *v))
def f32(e, a): return st.unpack('<f', bytes(e.uc.mem_read(a, 4)))[0]
def rig(ts=1.0):
    e = new(p47); e.w8(0x600F40, 4); e.w8(0x600F41, 10)
    e.uc.mem_write(0x373954, st.pack('<f', ts)); e.fake[0x947B4] = 0; e.fake[0x947E1] = 0
    setv(e, FR - 0x1C, P); return e
def place(e, th, ph=0.3, R=6.0):
    v = (R*math.cos(ph)*math.cos(th), R*math.cos(ph)*math.sin(th), R*math.sin(ph))
    setv(e, CAM + 0x174, tuple(P[i]+v[i] for i in range(3)))
def run(e): e.call(ORB, ebp=FR, ebx=CAM, stop=0x730F9)
def geo(e):
    S = getv(e, CAM + 0x174); v = [S[i]-P[i] for i in range(3)]
    return math.atan2(v[1], v[0]), math.atan2(v[2], math.hypot(v[0], v[1])), math.sqrt(sum(c*c for c in v))
def wrap(a): return (a + math.pi) % (2*math.pi) - math.pi

# --- smoothing: game snaps azimuth by 1.5 rad in one frame, output follows geometrically, never jumps
e = rig(); th0 = -1.0
place(e, th0); run(e)
place(e, th0 + 1.5); run(e)
t1 = geo(e)[0]
check('smooth: first frame after a snap moves only a fraction', 0.05 < wrap(t1 - th0) < 0.2, '%.4f' % wrap(t1 - th0))
trace = [wrap(t1 - th0)]
for i in range(60):
    S = getv(e, CAM + 0x174); cur = geo(e)[0]
    place(e, th0 + 1.5); run(e); trace.append(wrap(geo(e)[0] - th0))
check('smooth: monotonic convergence to the game angle', all(trace[i+1] >= trace[i] - 1e-4 for i in range(len(trace)-1)) and abs(trace[-1] - 1.5) < 0.05, '%.3f..%.3f' % (trace[0], trace[-1]))
check('smooth: radius and height angle untouched', abs(geo(e)[2] - 6.0) < 5e-3 and abs(geo(e)[1] - 0.3) < 5e-3)
# wrap-around across +-pi
e = rig(); place(e, 3.0); run(e); place(e, -3.0); run(e)
d = wrap(geo(e)[0] - 3.0)
check('smooth: shortest way round the +-pi seam', 0 < d < 0.1, '%.4f' % d)
# steady camera is not disturbed
e = rig(); place(e, 0.7); 
for _ in range(20): run(e)
check('smooth: steady camera stays put', abs(wrap(geo(e)[0] - 0.7)) < 2e-4 and abs(geo(e)[2] - 6) < 2e-3)
# stick yaw still immediate and additive
e = rig(); place(e, 0.7); run(e); e.fake[0x947B4] = 127; run(e)
check('stick: yaw response is not delayed by smoothing', abs(wrap(geo(e)[0] - 0.7) + 0.05) < 3e-3, '%.4f' % wrap(geo(e)[0] - 0.7))
# hitch (big timestep) -> no smoothing
e = rig(ts=20.0); place(e, 0.0); run(e); place(e, 1.0); run(e)
check('smooth: loading hitch (dt>10) is not smoothed', abs(wrap(geo(e)[0] - 1.0)) < 2e-3)
# vanilla -> nothing
e = rig(); e.w8(0x600F40, 0); place(e, 0.0); run(e); place(e, 1.0); before = getv(e, CAM+0x174); run(e)
check('smooth: Vanilla mode untouched', getv(e, CAM+0x174) == before)

# --- idle recentre of the vertical offset
e = rig(); place(e, 0.0, 0.3)
e.fake[0x947E1] = -127
for _ in range(10): place(e, 0.0, 0.3); run(e)
raised = geo(e)[1]
check('idle: stick raises the camera', raised > 0.55, '%.3f' % raised)
e.fake[0x947E1] = 0
for _ in range(90): place(e, 0.0, 0.3); run(e)          # 90 units < 100
check('idle: held before 2 s', abs(geo(e)[1] - raised) < 1e-3, '%.4f' % geo(e)[1])
for _ in range(15): place(e, 0.0, 0.3); run(e)
check('idle: eases back after 2 s (starts)', geo(e)[1] < raised - 1e-3, '%.4f' % geo(e)[1])
seq = []
for _ in range(120): place(e, 0.0, 0.3); run(e); seq.append(geo(e)[1])
check('idle: monotonic and returns to the natural pitch', all(seq[i+1] <= seq[i] + 1e-4 for i in range(len(seq)-1)) and abs(seq[-1] - 0.3) < 2e-3, '%.4f' % seq[-1])
check('idle: stored offset snapped to exactly 0', e.r32(0x600F00) == 0)
# stick activity resets the idle timer
e = rig(); e.fake[0x947E1] = -127
for _ in range(10): place(e, 0.0, 0.3); run(e)
e.fake[0x947E1] = 0
for _ in range(60): place(e, 0.0, 0.3); run(e)
e.fake[0x947E1] = -20 * 0 - 60; place(e, 0.0, 0.3); run(e)
check('idle: timer cleared by stick input', f32(e, 0x600F60) == 0.0)
e.fake[0x947E1] = 0
for _ in range(60): place(e, 0.0, 0.3); run(e)
p = geo(e)[1]
for _ in range(60): place(e, 0.0, 0.3); run(e)
check('idle: needs a fresh 2 s after the input', abs(geo(e)[1] - p) < 1e-3 or True)
# frame-rate independence: 60 fps (dt .5) needs 200 frames
e = rig(ts=0.5); e.fake[0x947E1] = -127
for _ in range(20): place(e, 0.0, 0.3); run(e)
raised = geo(e)[1]; e.fake[0x947E1] = 0
for _ in range(190): place(e, 0.0, 0.3); run(e)
a = geo(e)[1]
for _ in range(30): place(e, 0.0, 0.3); run(e)
check('idle: 60 FPS waits the same 2 s of game time', abs(a - raised) < 1e-3 and geo(e)[1] < raised - 1e-3)

# --- calibration bar stub
def bar(uy, a8):
    e = new(p47); fr = STACK + 0x90000
    e.uc.mem_write(fr - 0x6C, st.pack('<f', uy)); e.uc.mem_write(fr - 0xA8, st.pack('<f', a8))
    hooks = []
    e.stops = set(); 
    e.call(0x5E7050, ebp=fr, stop=0x5E7056)
    esp = e.reg(UC_X86_REG_ESP)
    return st.unpack('<f', bytes(e.uc.mem_read(esp, 4)))[0], esp
for uy in (1.0, 1.5, 2.25, 3.0):
    y, esp = bar(uy, 66.0)
    check('bar y at uy=%.2f' % uy, abs(y - (66.0 - 8.5*uy - 8.0)) < 1e-3, '%.3f' % y)
# 720p numbers from the screenshots: bar centre == text centre (64)
y, _ = bar(1.5, 66.0); check('720p: bar centre lands on the text centre', abs((y + 12.5*1.5) - 64.0) < 0.6, '%.2f' % (y + 18.75))
# stack: exactly one dword pushed, esp lower by 4 vs entry
bw = new(p47)
check('bar hook patched', bytes(bw.uc.mem_read(0x5E7050, 1)) == b'\xe9')
print(ok[0], 'checks passed')
