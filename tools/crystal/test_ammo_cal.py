"""The calibration screen's sample ammo count, drawn by the screen's own code: centred and just under its sample frame."""
exec(open('/tmp/w/cal_run.py').read().split("\nif __name__")[0])
import numpy as np
sys.path.insert(0, '/tmp/w/cap'); import txd
alpha = np.array(txd.decode('/tmp/w/hud/fonts_patched.txd')['font1'][0])[..., 3]
P = F = 0
for W, H in ((1280, 720), (640, 480)):
    for cal in ((None, '/tmp/w/cal.pkl') if H == 720 else (None,)):
        m, log = run(W, H, cal)
        k = [i for i, l in enumerate(log) if l[0] == 0x5e0f6b][0]
        quads = [l[4][:4] for l in log[k + 1:] if l[0] == 0x5dbc43][:5]
        uvs = m.uvs[-1]
        assert len(uvs) == 5 and len(quads) == 5, (len(uvs), len(quads))
        x0 = y0 = 1e9; x1 = -1e9
        for (x, y, w, h), q in zip(quads, uvs):
            u0, v0 = q[0][0] * 512, q[0][1] * 512; u1, v1 = q[3][0] * 512, q[3][1] * 512
            cell = alpha[int(v0):int(v1) + 1, int(u0):int(u1) + 1] > 128
            ys, xs = np.nonzero(cell)
            x0 = min(x0, x + xs.min() / cell.shape[1] * w); x1 = max(x1, x + (xs.max() + 1) / cell.shape[1] * w)
            y0 = min(y0, y + ys.min() / cell.shape[0] * h)
        right = log[k][4][0]
        left = quads[0][0]
        # the sample icon's rect; its frame (ours, or the one painted into a pack's icon) ends 3/96 above the bottom
        ix, iy, iw, ih = struct.unpack('<4f', m.u.mem_read(frame[-1] - 0x114, 16))
        fx0, fx1, bottom = ix, ix + iw, iy + ih * 93 / 96
        off, gap = (x0 + x1) / 2 - (fx0 + fx1) / 2, y0 - bottom
        ok = abs(off) <= 2 and 0 <= gap <= 5
        P += ok; F += not ok
        print('%s %dx%d %-9s frame %.1f..%.1f bottom %.1f | ink %.1f..%.1f top %.1f | off centre %+.1f, gap %.1f' % ('ok  ' if ok else 'FAIL', W, H, 'his ini' if cal else 'defaults', fx0, fx1, bottom, x0, x1, y0, off, gap))
print('%d passed, %d failed' % (P, F))
