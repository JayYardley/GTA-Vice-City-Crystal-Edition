# Changing view distance with White must not be mistaken for the camera being squeezed by a wall.
import sys
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test_p49.py')).read().split("RUN, SPR = 0.09, 0.14")[0])
DIST = {3.0: 8.0, 2.0: 5.0, 1.0: 2.6}
def session(changes, frames=200, wall=None, probe_from=5, stick=(127, 127)):
    """changes: zoom level before and after. returns (pitch moved, yaw moved) over 20 frames of held stick starting at probe_from"""
    e = rig(); P = (100.0, 200.0, 10.0); setv(e, FR - 0x1C, P)
    def put(R, th, ph=0.3):
        setv(e, CAM + 0x174, (P[0] + R*math.cos(ph)*math.cos(th), P[1] + R*math.cos(ph)*math.sin(th), P[2] + R*math.sin(ph)))
    old, new_ = changes
    e.uc.mem_write(0x43f530, st.pack('<f', old)); R, th = DIST[old], 0.5
    for _ in range(30): put(R, th); e.call(ORB, ebp=FR, ebx=CAM, stop=0x730F9); th = geo(e, P)[0]
    e.uc.mem_write(0x43f530, st.pack('<f', new_))
    out = []
    for f in range(frames):
        R += (DIST[new_] - R) * 0.1                       # the game eases to the new distance
        rr = R * (wall if wall and f >= probe_from - 3 else 1.0)
        held = probe_from <= f < probe_from + 20
        e.fake[0x947B4] = stick[0] if held else 0; e.fake[0x947E1] = stick[1] if held else 0
        put(rr, th); e.call(ORB, ebp=FR, ebx=CAM, stop=0x730F9)
        g = geo(e, P); out.append((wrap(g[0] - th), g[1] - 0.3)); th = g[0]
    yaw = sum(o[0] for o in out[probe_from:probe_from+20]); pit = out[probe_from+19][1]
    return abs(pit), abs(yaw)
steady = session((2.0, 2.0))
check('baseline: stick moves pitch and yaw', steady[0] > 0.05 and steady[1] > 0.05, str(steady))
for old, new_ in ((3.0, 2.0), (2.0, 1.0), (1.0, 3.0), (3.0, 1.0)):
    for start in (2, 60, 140, 300):
        got = session((old, new_), frames=start + 30, probe_from=start)
        check('%d -> %d, stick %.1f s later: up/down works, full speed' % (old, new_, start/50), got[0] > 0.8*steady[0] and got[1] > 0.8*steady[1], '%.3f %.3f' % got)
w = session((2.0, 2.0), frames=240, wall=0.5, probe_from=200)
check('a real wall squeeze is still detected', w[0] < 0.02 and w[1] < 0.5*steady[1], '%.3f %.3f' % w)
w = session((3.0, 2.0), frames=240, wall=0.5, probe_from=200)
check('wall squeeze works again after a view change', w[0] < 0.02 and w[1] < 0.5*steady[1], '%.3f %.3f' % w)
print('ALL PASS', ok[0])
