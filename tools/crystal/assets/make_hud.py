"""models/hud.txd at 2x, and models/fonts.txd with the wear on the money/time glyphs filled in.  Inputs: rebuilt stock files."""
import struct, os
import numpy as np, cv2
from txd import decode

def chunk(t, body, ver): return struct.pack('<III', t, len(body), ver) + body
def walk(d):
    o = 0
    while o + 12 <= len(d):
        t, s, v = struct.unpack_from('<III', d, o); yield t, d[o+12:o+12+s], v; o += 12 + s
def rewrite(path, fn):
    """fn(name, native struct bytes) -> new struct bytes"""
    (t, body, ver), = walk(open(path, 'rb').read())
    out = b''
    for ct, cb, cv in walk(body):
        if ct == 0x15:
            parts = list(walk(cb)); st = parts[0][1]
            name = st[8:40].split(b'\0')[0].decode()
            cb = chunk(1, fn(name, st), parts[0][2]) + b''.join(chunk(a, b, c) for a, b, c in parts[1:])
        out += chunk(ct, cb, cv)
    return chunk(t, out, ver)

# ---- DXT block writers (numpy, small textures) ----
def alpha_block(a):
    a = a.reshape(16).astype(int); a0, a1 = int(a.max()), int(a.min())
    if a0 == a1: return bytes((a0, a1)) + bytes(6)
    pal = np.array([a0, a1] + [((7 - i) * a0 + i * a1) / 7 for i in range(1, 7)])
    idx = np.abs(a[:, None] - pal[None]).argmin(1)
    return bytes((a0, a1)) + sum(int(v) << (3 * i) for i, v in enumerate(idx)).to_bytes(6, 'little')
def to565(c): return (int(round(c[0]*31/255)) << 11) | (int(round(c[1]*63/255)) << 5) | int(round(c[2]*31/255))
def from565(v): return np.array(((v >> 11) * 255 / 31, (v >> 5 & 63) * 255 / 63, (v & 31) * 255 / 31))
def colour_block(rgb, al):
    p = rgb.reshape(16, 3).astype(np.float64); w = al.reshape(16) / 255.0
    use = p[w > .03] if (w > .03).any() else p
    mean = use.mean(0)
    axis = np.linalg.eigh(np.cov((use - mean).T, bias=True) + np.eye(3) * 1e-9)[1][:, -1]
    proj = (use - mean) @ axis
    c0, c1 = to565(np.clip(mean + axis * proj.max(), 0, 255)), to565(np.clip(mean + axis * proj.min(), 0, 255))
    if c0 < c1: c0, c1 = c1, c0
    if c0 == c1: return struct.pack('<HHI', c0, c1, 0)
    a, b = from565(c0), from565(c1)
    pal = np.array((a, b, (2*a + b) / 3, (a + 2*b) / 3))
    idx = ((p[:, None] - pal[None]) ** 2).sum(2).argmin(1)
    return struct.pack('<HHI', c0, c1, sum(int(v) << (2 * i) for i, v in enumerate(idx)))
def dxt5(rgba):
    h, w = rgba.shape[:2]
    return b''.join(alpha_block(rgba[y:y+4, x:x+4, 3]) + colour_block(rgba[y:y+4, x:x+4, :3], rgba[y:y+4, x:x+4, 3])
                    for y in range(0, h, 4) for x in range(0, w, 4))

# ---- HUD sprites, twice the size ----
def up(a, k): return cv2.resize(a.astype(np.float32), None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
def bigger(rgba):
    f = rgba.astype(np.float32); w = f[..., 3:] / 255
    wu = np.clip(up(w[..., 0], 2), 0, 1)[..., None]
    rgb = np.where(wu > .02, up(f[..., :3] * w, 2) / np.maximum(wu, .02), up(f[..., :3], 2))
    rgb = rgb + .4 * (rgb - cv2.GaussianBlur(rgb, (0, 0), 1.0))
    a = np.clip(up(f[..., 3], 4), 0, 255) / 255
    a = np.clip((a - .5) * 1.6 + .5, 0, 1) * 255                        # firmer edge, still anti-aliased
    a = cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    return np.dstack([np.clip(rgb, 0, 255), np.clip(a + .5, 0, 255)]).astype(np.uint8)

os.makedirs('out/hud/models', exist_ok=True); os.makedirs('out/digits/models', exist_ok=True)
stock = {n: np.array(v[0]) for n, v in decode('hud.txd').items()}
def hud_tex(name, st):
    w, h = stock[name].shape[1], stock[name].shape[0]
    data = dxt5(bigger(stock[name]))
    head = bytearray(st[:92])
    struct.pack_into('<IIHH', head, 72, 0x500, 1, w * 2, h * 2)
    head[87] = 0x0F
    struct.pack_into('<I', head, 88, len(data))
    return bytes(head) + data
open('out/hud/models/hud.txd', 'wb').write(rewrite('hud.txd', hud_tex))

# ---- money/time digits redrawn as clean shapes: only the blocks that change are re-encoded ----
from redraw import redraw
font1 = np.array(decode('fonts.txd')['font1'][0])[..., 3]
flat = redraw(font1)
def font_tex(name, st):
    if name != 'font1': return st
    body = bytearray(st)
    for by in range(128):
        for bx in range(128):
            new = flat[by*4:by*4+4, bx*4:bx*4+4]
            if not np.array_equal(new, font1[by*4:by*4+4, bx*4:bx*4+4]):
                o = 92 + (by * 128 + bx) * 16; body[o:o+8] = alpha_block(new)
    return bytes(body)
open('out/digits/models/fonts.txd', 'wb').write(rewrite('fonts.txd', font_tex))
