# Running towards the camera: the direction is held while the camera swings behind.
import os, sys, math, struct as st
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test_p49.py')).read().split("RUN, SPR = 0.09, 0.14")[0])
PAD, CMN = 0x441070, 0x5EC749
def pad(e, x, y):
    e.uc.mem_write(PAD, st.pack('<hh', x, y)); e.call(CMN, eax=PAD)
    return st.unpack('<hh', bytes(e.uc.mem_read(PAD, 4)))
class World:
    def __init__(self, az=math.pi, follow=6, flags=4):
        e = self.e = rig(); e.w8(0x600F43, follow); e.w8(0x600F40, flags)
        self.P = [100.0, 200.0, 10.0]; self.az = az; self.head = 0.0; self.R, self.ph = 6.0, 0.3
        setv(e, FR - 0x1C, tuple(self.P)); self.place()
        for _ in range(3): self.step(0, 0)
    def place(self):
        c = self.R*math.cos(self.ph)
        setv(self.e, CAM + 0x174, (self.P[0] + c*math.cos(self.az), self.P[1] + c*math.sin(self.az), self.P[2] + self.R*math.sin(self.ph)))
    def step(self, x, y, right=(0, 0)):
        """x, y: raw left stick as stored by the pad code (y positive = pulled back)"""
        e = self.e; u, v = pad(e, x, y); v = -v
        if math.hypot(u, v) > 32:
            self.head = wrap(self.az + math.pi + math.atan2(-u, v)); vel = (RUN*math.cos(self.head), RUN*math.sin(self.head))
        else: vel = (0, 0)
        self.P[0] += vel[0]; self.P[1] += vel[1]
        S = getv(e, CAM + 0x174); setv(e, CAM + 0x174, (S[0] + vel[0], S[1] + vel[1], S[2])); setv(e, FR - 0x1C, tuple(self.P))
        e.fake[0x947B4], e.fake[0x947E1] = right
        e.call(ORB, ebp=FR, ebx=CAM, stop=0x730F9); self.az = geo(e, self.P)[0]
        return u, -v
    def run(self, x, y, n, **k):
        out = []
        for _ in range(n): r = self.step(x, y, **k); out.append((self.head, self.az, r))
        return out
RUN = 0.09
behind = lambda w: wrap(w.head + math.pi)
# camera at az=pi, so forward is +x (heading 0); pulling back runs towards the camera (heading pi)
for name, stick in (('straight back', (0, 127)), ('back-left 40 deg', (-82, 97)), ('back-right 40 deg', (82, 97)), ('thumb slightly off', (6, 120))):
    w = World(); tr = w.run(*stick, 500); h0 = tr[0][0]
    check(name + ': heading never changes', max(abs(wrap(t[0] - h0)) for t in tr) < 0.02, '%.3f' % max(abs(wrap(t[0] - h0)) for t in tr))
    check(name + ': camera ends up behind', abs(wrap(w.az - behind(w))) < 0.1, '%.3f' % wrap(w.az - behind(w)))
w = World(); tr = w.run(0, 127, 500)
check('no swing in the first 0.4 s', max(abs(wrap(t[1] - math.pi)) for t in tr[:20]) < 0.02)
rates = [abs(wrap(tr[i+1][1] - tr[i][1])) for i in range(len(tr)-1)]
check('swing is gradual', max(rates) < 0.036, '%.4f' % max(rates))
done = next(i for i, t in enumerate(tr) if abs(wrap(t[1] - wrap(t[0] + math.pi))) < 0.15)
check('swing takes 1.5 - 5 s', 75 <= done <= 250, '%.1f s' % (done/50))
# thumb wobble within 35 deg keeps the hold
w = World(); w.run(0, 127, 30); h0 = w.head
for i in range(400): w.step(int(50*math.sin(i/7)), 115)
check('wobble: still going the same general way', abs(wrap(w.head - h0)) < 0.45 and abs(wrap(w.az - behind(w))) < 0.5, '%.3f' % wrap(w.head - h0))
# after the swing: letting go returns to camera-relative control
w = World(); w.run(0, 127, 400); h0 = w.head; w.run(0, 0, 5)
w.step(0, -127); check('release, push forward: carries on the same way', abs(wrap(w.head - h0)) < 0.1)
w.run(0, 0, 5); w.step(0, 127); check('release, pull back: turns round', abs(wrap(w.head - h0 - math.pi)) < 0.1)
# after the swing: moving the stick noticeably is camera-relative again
w = World(); w.run(0, 127, 400); r = w.step(127, 0)
check('stick to the side after the swing: untouched', r == (127, 0), str(r))
w = World(); w.run(0, 127, 400); r = w.step(0, -127)
check('stick forward after the swing: untouched', r == (0, -127), str(r))
# never held for forward or sideways
for name, stick in (('forward', (0, -127)), ('left', (-127, 0)), ('right', (127, 0)), ('forward-left', (-90, -90))):
    w = World(); got = [w.step(*stick) for _ in range(200)]
    check(name + ': stick passes through unchanged', all(g == stick for g in got))
# looking around with the right stick keeps normal control
w = World(); got = [w.step(0, 127, right=(127, 0)) for _ in range(100)]
check('right stick in use: left stick unchanged', all(g == (0, 127) for g in got[1:]))
# vanilla camera: nothing happens, with or without the deadzone fix
for fl in (0, 8):
    w = World(flags=fl); e = w.e
    for _ in range(50): r = pad(e, 0, 127)
    check('vanilla camera (flags %d): stick unchanged' % fl, r == (0, 127), str(r))
# getting in a car (follow camera stops running) drops the hold within a few pad reads
w = World(); w.run(0, 127, 200)
got = [pad(w.e, 0, 127) for _ in range(10)]
check('camera stops updating: hold dropped', all(g == (0, 127) for g in got[5:]), str(got[:6]))
# another controller is left alone
w = World(); w.run(0, 127, 200); w.e.uc.mem_write(0x441200, st.pack('<hh', 0, 127)); w.e.call(CMN, eax=0x441200)
check('second pad untouched', st.unpack('<hh', bytes(w.e.uc.mem_read(0x441200, 4))) == (0, 127))
# locked on or firing: no hold, no swing
for name, off in (('left shoulder 1', 8), ('right shoulder 1', 0xC), ('circle', 0x22)):
    w = World(); w.e.uc.mem_write(PAD + off, st.pack('<h', 255)); got = [w.step(0, 127) for _ in range(150)]
    check(name + ' held: stick unchanged, camera does not come round', all(g == (0, 127) for g in got) and abs(wrap(w.az - math.pi)) < 0.05, '%.3f' % wrap(w.az - math.pi))
print('ALL PASS', ok[0])
