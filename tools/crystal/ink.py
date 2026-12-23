exec(open('/tmp/w/test_ammo.py').read().replace("if __name__ == '__main__':","if 0:"))
sys.path.insert(0, '/tmp/w/cap'); import txd
from PIL import Image
import numpy as np, cv2
FONTS = txd.decode('/tmp/w/hud/fonts_patched.txd')
def ink(m):
    """draw the letters' alpha from the font texture with the quads the game produced -> ink bounding box"""
    style = struct.unpack('<h', m.u.mem_read(0x518668, 2))[0]
    a = np.array(FONTS['font2' if style == 0 else 'font1'][0])[..., 3].astype(np.float32)
    canvas = np.zeros((720, 1280), np.float32)
    for v in m.quads:
        if not v[0][4] & 0xFFFFFF: continue                  # the drop shadow
        src = np.float32([[p[5] * 512, p[6] * 512] for p in v[:3]]) - 0.5
        dst = np.float32([[p[0], p[1]] for p in v[:3]]) - 0.5
        M_ = cv2.getAffineTransform(src, dst)
        mask = np.zeros((512, 512), np.float32)
        u0, v0 = src.min(0).astype(int) + 1; u1, v1 = np.ceil(src.max(0)).astype(int)
        mask[max(v0, 0):v1, max(u0, 0):u1] = a[max(v0, 0):v1, max(u0, 0):u1]
        canvas = np.maximum(canvas, cv2.warpAffine(mask, M_, (1280, 720), flags=cv2.INTER_LINEAR))
    ys, xs = np.nonzero(canvas > 128)
    return style, xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
for label, cal, ini in (('defaults', None, None), ('your ini', '/tmp/w/cal.pkl', None)):
    for text in ('61-30', '17-17', '1-0', '999-999'):
        m = weapon(cal=cal, text=text)
        st, x0, x1, y0, y1 = ink(m)
        ix = [p[0] for p in m.icon]; iy = [p[1] for p in m.icon]
        print('%-9s %-8s font%d  letters x %d..%d (mid %.1f) y %d..%d | icon mid %.1f bottom %.1f | gap %.1f' % (label, text, 2 if st == 0 else 1, x0, x1, (x0+x1)/2, y0, y1, (min(ix)+max(ix))/2, max(iy), y0 - max(iy)))
