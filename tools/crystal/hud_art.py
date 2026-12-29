"""Art for the approved HUD restyle (option A of each element) -> hud_atlas.h.
Sprites: 256 palette entries (R,G,B,A), then runs of (count, index); count 0 ends it.
Font: the DXT5 blocks of stock font1 that change, each as u16 block number + 16 bytes."""
import math, sys, struct
import numpy as np, cairocffi as cairo, cv2
from PIL import Image
sys.path.insert(0, '/tmp/w/cap')
import txd, redraw
INK = (0.04, 0.02, 0.06)
SS = 4

def hexc(h): return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
def path(c, pts):
    c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.close_path()
def fill(c, pts, rgb): path(c, pts); c.set_source_rgb(*rgb); c.fill()
def stroke(c, pts, w, rgb=INK):
    path(c, pts); c.set_source_rgb(*rgb); c.set_line_width(w); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()

def render(tw, th, uw, uh, fn, clear=None):
    """draw fn in units (uw x uh) into a tw x th straight-alpha RGBA texture (area filtered on premultiplied colour)"""
    k = 8
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, tw * k, th * k); c = cairo.Context(s)
    c.scale(tw * k / uw, th * k / uh); fn(c); s.flush()
    p = np.frombuffer(s.get_data(), np.uint8).reshape(th * k, tw * k, 4).astype(np.float32)
    p = cv2.resize(p, (tw, th), interpolation=cv2.INTER_AREA)
    al = p[..., 3:4]
    rgb = p[..., 2::-1] * 255 / np.maximum(al, 0.5)
    rgb = np.where(al > 0.5, rgb, np.array(clear or INK) * 255)
    return np.dstack([rgb, al]).clip(0, 255).round().astype(np.uint8)

# ------------------------------------------------------------------ 2A / 3A: font glyphs (grey, the game tints them)
def grey(v): return (v / 255,) * 3
def gem(c, pts, centre, shades):
    n = len(pts)
    path(c, pts); c.set_source_rgb(*grey(shades[0])); c.fill()
    for i in range(n):
        tri = [pts[i], pts[(i + 1) % n], centre]
        fill(c, tri, grey(shades[i % len(shades)]))
    for p in pts:                                             # facet edges
        c.move_to(*p); c.line_to(*centre)
    c.set_source_rgb(*grey(110)); c.set_line_width(.45); c.stroke()
    stroke(c, pts, 1.8, (0, 0, 0))

def heart(c):
    cx, cy, s = 14.5, 19.5 + 2, 25.0
    pts = [(cx, cy - .22 * s), (cx + .24 * s, cy - .46 * s), (cx + .5 * s, cy - .24 * s), (cx + .46 * s, cy + .06 * s),
           (cx, cy + .48 * s), (cx - .46 * s, cy + .06 * s), (cx - .5 * s, cy - .24 * s), (cx - .24 * s, cy - .46 * s)]
    gem(c, pts, (cx - .04 * s, cy - .08 * s), (255, 232, 196, 150, 176, 214, 240, 255))

def shield(c):
    cx, cy, s = 13.0, 19.0 + 2, 25.0
    pts = [(cx, cy - .48 * s), (cx + .44 * s, cy - .34 * s), (cx + .40 * s, cy + .10 * s), (cx, cy + .50 * s),
           (cx - .40 * s, cy + .10 * s), (cx - .44 * s, cy - .34 * s)]
    gem(c, pts, (cx - .04 * s, cy - .06 * s), (232, 178, 128, 150, 208, 255))

def star(c):
    cx, cy, r = 14.5, 18.0 + 2, 15.0
    pts = [(cx + math.cos(math.radians(-90 + 30 * i)) * (r if i % 2 == 0 else r * .58),
            cy + math.sin(math.radians(-90 + 30 * i)) * (r if i % 2 == 0 else r * .58)) for i in range(12)]
    shades = (255, 224, 180, 140, 165, 238)
    path(c, pts); c.set_source_rgb(*grey(200)); c.fill()
    for i in range(0, 12, 2):
        tip, l, rr = pts[i], pts[i - 1], pts[(i + 1) % 12]
        fill(c, [(cx, cy), l, tip], grey(shades[i // 2])); fill(c, [(cx, cy), tip, rr], grey(shades[(i // 2 + 3) % 6]))
    stroke(c, pts, 1.8, (0, 0, 0))

GLYPHS = ((5, 11, heart), (1, 12, shield), (1, 14, star))         # '{', '<', '>'

def font_patch():
    im, info, at, _ = txd.decode('/tmp/w/cap/fonts.txd')['font1']
    assert (info['w'], info['h'], info['comp'], info['levels']) == (512, 512, 0x0F, 1)
    raw = open('/tmp/w/cap/fonts.txd', 'rb').read()[at:at + 512 * 512]
    old = np.array(im)
    new = old.copy()
    new[..., 3] = redraw.redraw(old[..., 3])                      # 1A: clean digits, money sign and letters of the time row
    for row, col, fn in GLYPHS:
        y0, x0 = row * 40 - 2, col * 32
        new[y0:y0 + 40, x0:x0 + 32] = render(32, 40, 32, 40, fn, clear=(0, 0, 0))
    sys.path.insert(0, '/tmp/w')
    from dxt import alpha_block, colour_block
    out, result = bytearray(), bytearray(raw)
    for by in range(128):
        for bx in range(128):
            y, x = by * 4, bx * 4
            o, n = old[y:y+4, x:x+4], new[y:y+4, x:x+4]
            if (o == n).all(): continue
            k = (by * 128 + bx) * 16
            al = alpha_block(n[..., 3]) if (o[..., 3] != n[..., 3]).any() else raw[k:k+8]
            col = colour_block(n[..., :3], n[..., 3]) if (o[..., :3] != n[..., :3]).any() else raw[k+8:k+16]
            out += struct.pack('<H', by * 128 + bx) + al + col
            result[k:k+16] = al + col
    return bytes(out), bytes(result), at

# ------------------------------------------------------------------ 4A: weapon box, texture = 100x100 screen px at 720p
def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def rim(c):
    x, y, w, h, r, band = 3.5, 2.3, 92.5, 91.7, 26, 11     # covers the frame painted into the stock icons
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    rrect(c, x + 2, y + 2, w, h, r); rrect(c, x + band + 2, y + band + 2, w - 2 * band, h - 2 * band, r - band)
    c.set_source_rgba(0, 0, 0, .8); c.fill()
    g = cairo.LinearGradient(x, y, x + w, y + h)
    for p, hx in ((0, 'ffb3e0'), (.28, 'ff5cb8'), (.55, 'e0248f'), (.8, 'ff4fb0'), (1, 'b5126e')): g.add_color_stop_rgb(p, *hexc(hx))
    rrect(c, x, y, w, h, r); rrect(c, x + band, y + band, w - 2 * band, h - 2 * band, r - band); c.set_source(g); c.fill()
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(1, 1, 1, .95); c.set_line_width(band * .26)
    c.new_sub_path(); c.arc(x + r, y + r, r - band * .4, math.radians(188), math.radians(262)); c.stroke()
    c.move_to(x + r + 4, y + band * .4); c.line_to(x + w * .55, y + band * .4); c.stroke()
    for xx, yy, ww, hh, rr in ((x, y, w, h, r), (x + band, y + band, w - 2 * band, h - 2 * band, r - band)):
        rrect(c, xx, yy, ww, hh, rr); c.set_source_rgb(*INK); c.set_line_width(1.7); c.stroke()

# ------------------------------------------------------------------ 5A: crosshair, texture = 72x72 screen px at 720p
def cross(c):
    cx = cy = 36
    for w, rgb in ((5, INK), (2.4, hexc('ff5cb8'))):
        c.arc(cx, cy, 27, 0, 2 * math.pi); c.set_source_rgb(*rgb); c.set_line_width(w); c.stroke()
    for ang in (-90, 0, 90, 180):
        a = math.radians(ang); r0, r1, hw = 34, 17, 4.6
        ux, uy = math.cos(a), math.sin(a); Q = lambda r, t: (cx + ux * r - uy * t, cy + uy * r + ux * t)
        stroke(c, [Q(r0, 0), Q(r0 - 4, hw), Q((r0 + r1) / 2 - 2, hw * .8), Q(r1, 0), Q((r0 + r1) / 2 - 2, -hw * .8), Q(r0 - 4, -hw)], 3.4)
        fill(c, [Q(r0, 0), Q(r0 - 4, hw), Q((r0 + r1) / 2 - 2, hw * .8), Q(r1, 0)], (1, 1, 1))
        fill(c, [Q(r0, 0), Q(r0 - 4, -hw), Q((r0 + r1) / 2 - 2, -hw * .8), Q(r1, 0)], hexc('ff9bd4'))
    for r, rgb in ((2.6, INK), (1.4, (1, 1, 1))):
        c.arc(cx, cy, r, 0, 2 * math.pi); c.set_source_rgb(*rgb); c.fill()

def cross_atlas(c):
    """the sight drawn once per screen size, so it is never scaled on screen: 72x72 (720p) at 0,0 and 48x48 (480p) at 76,0"""
    c.save(); cross(c); c.restore()
    c.save(); c.translate(76, 0); c.scale(48 / 72, 48 / 72); cross(c); c.restore()

# ------------------------------------------------------------------ 6A: you-are-here arrow, texture = the game's 17x17 quad
def arrow(c):
    c.translate(8.5, 8.5); c.scale(-.56, .56); c.translate(0, 2)   # the game shows this texture mirrored
    tip, l, r, mid, tail = (0, -15), (-9, 7), (9, 7), (0, 1), (0, 11)
    stroke(c, [tip, r, tail, l], 4.4)
    fill(c, [tip, l, mid], (1, 1, 1)); fill(c, [tip, mid, r], hexc('3ee6b4'))
    fill(c, [l, tail, mid], hexc('b4ffe6')); fill(c, [mid, tail, r], hexc('189c80'))

# ------------------------------------------------------------------ 7A: help box, two 32x32 px tiles at 2x
def help_tiles(c):
    x, y, w, h, r, band = 2, 2, 28, 28, 13, 6
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    rrect(c, x, y, w, h, r); rrect(c, x + band, y + band, w - 2 * band, h - 2 * band, r - band); c.set_source_rgb(1, 1, 1); c.fill()
    for xx, yy, ww, hh, rr in ((x, y, w, h, r), (x + band, y + band, w - 2 * band, h - 2 * band, r - band)):
        rrect(c, xx, yy, ww, hh, rr); c.set_source_rgb(*INK); c.set_line_width(1.7); c.stroke()
    c.translate(32, 0)                                          # gloss tile
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(1, 1, 1, .95); c.set_line_width(band * .26)
    c.new_sub_path(); c.arc(x + r, y + r, r - band * .4, math.radians(188), math.radians(262)); c.stroke()
    c.move_to(x + r + 4, y + band * .4); c.line_to(40, y + band * .4); c.stroke()

def pack(img):
    px = img.reshape(-1, 4)
    uniq, inv, cnt = np.unique(px, axis=0, return_inverse=True, return_counts=True)
    if len(uniq) > 256:
        data = np.repeat(uniq, np.minimum(cnt, 40), axis=0).astype(np.float32)
        cv2.setRNGSeed(1)
        _, _, pal = cv2.kmeans(data, 256, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, .5), 1, cv2.KMEANS_PP_CENTERS)
        pal = pal.round().clip(0, 255).astype(np.uint8)
        lut = np.array([((pal.astype(np.int32) - u.astype(np.int32)) ** 2).sum(1).argmin() for u in uniq])
    else:
        pal = np.zeros((256, 4), np.uint8); pal[:len(uniq)] = uniq; lut = np.arange(len(uniq))
    idx = lut[inv.ravel()]
    out = bytearray(pal.tobytes()); i = 0
    while i < len(idx):
        j = i
        while j < len(idx) and j - i < 255 and idx[j] == idx[i]: j += 1
        out += bytes((j - i, int(idx[i]))); i = j
    out.append(0)
    return bytes(out), pal[idx].reshape(img.shape)

SPRITES = (('rim', 128, 128, 100, 100, rim), ('cross', 128, 128, 128, 128, cross_atlas),
           ('arrow', 64, 64, 17, 17, arrow), ('helpbox', 128, 64, 64, 32, help_tiles))

if __name__ == '__main__':
    blocks, patched, at = font_patch()
    f = open('/tmp/w/hud_atlas.h', 'w')
    f.write('/* generated by hud_art.py */\n#define FONT_BLOCKS %d\n' % (len(blocks) // 18))
    f.write('static const unsigned char font_art[] = {%s};\n' % ','.join(map(str, blocks)))
    sizes = ['font %d bytes (%d blocks)' % (len(blocks), len(blocks) // 18)]
    for name, tw, th, uw, uh, fn in SPRITES:
        img = render(tw, th, uw, uh, fn)
        data, q = pack(img)
        f.write('#define %s_W %d\n#define %s_H %d\n' % (name.upper(), tw, name.upper(), th))
        f.write('static const unsigned char %s_art[] = {%s};\n' % (name, ','.join(map(str, data))))
        Image.fromarray(q, 'RGBA').save('/tmp/w/hud/tex_%s.png' % name)
        sizes.append('%s %d (err %.2f)' % (name, len(data), np.abs(q.astype(int) - img.astype(int)).mean()))
    b = bytearray(open('/tmp/w/cap/fonts.txd', 'rb').read()); b[at:at + len(patched)] = patched
    open('/tmp/w/hud/fonts_patched.txd', 'wb').write(b)
    print(', '.join(sizes))
