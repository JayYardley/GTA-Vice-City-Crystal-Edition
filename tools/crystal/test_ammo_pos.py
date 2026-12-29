"""Where the ammo digits really land: the game's own icon draw, ammo code and font renderer, measured in ink."""
exec(open('/tmp/w/ink.py').read().split("for label")[0])
P = F = 0
for W, H in ((1280, 720), (640, 480)):
    for label, cal in (('defaults', None), ('his ini', '/tmp/w/cal.pkl')):
        if cal and H != 720: continue
        for text in ('61-30', '17-17', '1-0', '999-999', '9999-500'):
            m = weapon(cal=cal, text=text, W=W, H=H)
            st, x0, x1, y0, y1 = ink(m)
            ix = [p[0] for p in m.icon]; iy = [p[1] for p in m.icon]
            seen = max(iy) - (max(iy) - min(iy)) * 3 / 96          # the frame ends 3/96 above the icon's rect
            off, gap, k = (x0 + x1) / 2 - (min(ix) + max(ix)) / 2, y0 - seen, H / 720
            ok = abs(off) <= 1.5 and 1.0 * k <= gap <= 4.5 * k + .5
            P += ok; F += not ok
            print('%s %dx%d %-9s %-9s off centre %+.1f px, digits start %.1f px under the icon' % ('ok  ' if ok else 'FAIL', W, H, label, text, off, gap))
print('%d passed, %d failed' % (P, F))
