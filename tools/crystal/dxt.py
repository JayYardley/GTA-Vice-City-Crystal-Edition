import struct
import numpy as np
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
