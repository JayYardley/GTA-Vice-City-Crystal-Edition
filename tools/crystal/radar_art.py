"""Draws the two radar textures (same shapes as the approved mock-up) and writes them as radar_atlas.h.
Format per texture: 256 palette entries (R,G,B,A), then runs of (count, index); count 0 ends it."""
import math, sys, numpy as np, cairocffi as cairo, cv2
from PIL import Image
R, BAND, SS = 87.6, 10.5, 4
HALF = R * 64 / 63                                     # half the disc quad: the ring ends 1/64 in, like stock radardisc
INK = (0.04, 0.02, 0.06)

src = open('/tmp/w/radar/mock.py').read()
ns = {'math': math, 'cairo': cairo, 'R': R, 'BAND': BAND, 'INK': INK}
a, b = src.index('def hexc('), src.index('def texture(')
exec(src[a:b], ns)

def straight(surf, w, h):
    surf.flush()
    p = np.frombuffer(surf.get_data(), np.uint8).reshape(h, w, 4).astype(np.float32)
    al = p[..., 3:4]
    rgb = np.divide(p[..., 2::-1] * 255, al, out=np.zeros_like(p[..., :3]), where=al > 0)
    return np.dstack([rgb, al]).clip(0, 255).astype(np.uint8)

def down(img, w, h):
    """area filter on premultiplied colour; clear pixels take the ink colour so bilinear edges stay dark"""
    f = img.astype(np.float32); f[..., :3] *= f[..., 3:4] / 255
    f = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
    al = f[..., 3:4]
    rgb = np.where(al > 0.5, f[..., :3] * 255 / np.maximum(al, 0.5), np.array(INK) * 255)
    return np.dstack([rgb, al]).clip(0, 255).round().astype(np.uint8)

def disc_texture(n=256):
    big = n * SS; s = cairo.ImageSurface(cairo.FORMAT_ARGB32, big, big); c = cairo.Context(s)
    c.translate(big / 2, big / 2); c.scale(big / (2 * HALF), big / (2 * HALF))
    ns['ring'](c, 0)
    return down(straight(s, big, big), n, n)

# The north marker: a compass needle that turns with the radar, and on it a round badge whose N stays upright.  Sizes are
# pixels of the 87.6-pixel radar at 720p; each half of the texture is one of the two, drawn centred.
NEEDLE_R, NEEDLE_HALF, BADGE_R, BADGE_HALF = 92.85, 11.0, 78.35, 12.5   # centre from the radar's, and half size
NEEDLE = ('ffffff', '3ee6b4')                                   # the needle's two faces
RIM_N, FACE_N = (('ff9ad2', 'e0248f')), (('2a0b22', '12040f'))                  # the badge's ring and face, light to deep


def ink_shape(c, pts, fill):
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgb(*INK)
    c.set_line_width(2.6)
    c.stroke_preserve()
    c.set_source_rgb(*ns['hexc'](fill))
    c.fill()


def needle(c):                                                  # pointing up
    r = lambda radius: NEEDLE_R - radius
    for side, col in ((1, NEEDLE[0]), (-1, NEEDLE[1])):
        ink_shape(c, [(0, r(100.35)), (9 * side, r(85.35)), (0, r(90.35))], col)


def badge(c):
    def circle(r, top, bottom=None):
        c.new_sub_path()
        c.arc(0, 0, r, 0, 2 * math.pi)
        g = cairo.LinearGradient(-10.5, -10.5, 10.5, 10.5)
        g.add_color_stop_rgb(0, *ns['hexc'](top))
        g.add_color_stop_rgb(1, *ns['hexc'](bottom or top))
        c.set_source(g)
        c.fill()
    c.new_sub_path()
    c.arc(0, 0, 11.9, 0, 2 * math.pi)
    c.set_source_rgb(*INK)
    c.fill()
    circle(10.5, *RIM_N)
    circle(8.5, *FACE_N)
    h, w, s, lean = 11.5, 9.9, 3.2, .14                          # a heavy slanted N, as the game's lettering
    pts = [(0, h), (0, 0), (s * 1.1, 0), (w - s, h * .56), (w - s, 0), (w, 0), (w, h), (w - s * 1.1, h), (s, h * .44),
           (s, h)]
    for i, (x, y) in enumerate(pts):
        (c.line_to if i else c.move_to)(x - w / 2 + (h / 2 - y) * lean, y - h / 2)
    c.close_path()
    c.set_source_rgb(1, 1, 1)
    c.fill()


def north_texture(n=32):
    """needle in the left square, badge in the right; returns the texture and where the game's code puts the two"""
    cells = []
    for draw_, half in ((needle, NEEDLE_HALF), (badge, BADGE_HALF)):
        big = n * SS
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, big, big)
        c = cairo.Context(s)
        c.translate(big / 2, big / 2)
        c.scale(big / (2 * half), big / (2 * half))
        draw_(c)
        cells.append(down(straight(s, big, big), n, n))
    # in units of the disc's half size
    return np.hstack(cells), tuple(v / HALF for v in (NEEDLE_HALF, NEEDLE_R + NEEDLE_HALF, NEEDLE_R - NEEDLE_HALF,
                                                       BADGE_R, BADGE_HALF))


def pack(img):
    px = img.reshape(-1, 4).astype(np.float32)
    uniq, inv, cnt = np.unique(img.reshape(-1, 4), axis=0, return_inverse=True, return_counts=True)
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

disc = disc_texture(); north, geo = north_texture()
dp, dq = pack(disc); np_, nq = pack(north)
with open('radar_atlas.h', 'w') as f:
    f.write('/* generated by radar_art.py */\n#define DISC_W 256\n#define DISC_H 256\n#define NORTH_W 64\n#define NORTH_H 32\n')
    for n, v in zip(('NORTH_HALF_W', 'NORTH_R_OUT', 'NORTH_R_IN', 'BADGE_R', 'BADGE_HALF'), geo): f.write('#define %s %.6ff\n' % (n, v))
    for n, b in (('disc_art', dp), ('north_art', np_)):
        f.write('static const unsigned char %s[] = {%s};\n' % (n, ','.join(map(str, b))))
Image.fromarray(dq, 'RGBA').save('radar/tex_disc.png'); Image.fromarray(nq, 'RGBA').save('radar/tex_north.png')
err = lambda x, y: float(np.abs(x.astype(int) - y.astype(int)).mean())
print('disc %d bytes (err %.2f), north %d bytes (err %.2f), geometry %s' % (len(dp), err(disc, dq), len(np_), err(north, nq), [round(float(v), 3) for v in geo]))
