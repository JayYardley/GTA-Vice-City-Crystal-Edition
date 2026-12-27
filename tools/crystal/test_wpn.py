"""Weapon icons over the box (wpn.c), in the emulator: test_wpn.py <crystal.xbe>
The fist is the real stock texture; guns and items are stand-ins drawn over the stock frame, as no weapon txd is held."""
import sys, io, struct
import numpy as np, cv2
from PIL import Image
# hook targets are read from the 1.0 build: the added code sits at the same addresses in the other one (run11.py)
src = open('/tmp/w/test_hud.py').read().split("preview = {}")[0].split("PACKS = {")[0]
src = src.replace("def call_tgt(va):", "def call_tgt(va):\n    one = sys.argv[1].replace('port/', '').replace('-rev1', '')\n"
                  "    X = open('/tmp/w/' + one.split('/')[-1], 'rb').read()\n"
                  "    n_, so_ = struct.unpack_from('<I', X, 0x11C)[0], struct.unpack_from('<I', X, 0x120)[0] - 0x10000\n"
                  "    SECS = [struct.unpack_from('<IIIII', X, so_ + i * 56) for i in range(n_)]")
exec(src)
S = dict(ras=call_tgt(0x118DB5), xlu=call_tgt(0x118E99), rect=call_tgt(0x118FB4))

info = txd.decode('/tmp/w/cap/hud.txd')['fist']
FIST_RAW = open('/tmp/w/cap/hud.txd', 'rb').read()[info[2]:info[2] + 4096]
FIST = np.array(info[0])
ref = np.load('/tmp/w/shots/ref.npy').astype(float)                      # the frame alone, premultiplied
frame = ref.copy(); frame[..., :3] = np.where(ref[..., 3:4] > 0, ref[..., :3] * 255 / np.maximum(ref[..., 3:4], 1), 0)
frame = np.clip(frame, 0, 255).astype(np.uint8)

def gun(under):
    """a stand-in pistol in the icons' cyan-to-magenta style, poking past the frame's left, top and right"""
    shape = np.zeros((64, 64), np.uint8)
    cv2.fillPoly(shape, [np.array([(1, 14), (58, 5), (63, 13), (34, 26), (30, 56), (16, 58), (19, 30), (6, 28)])], 255)
    edge = cv2.dilate(shape, np.ones((3, 3), np.uint8))
    t = np.linspace(0, 1, 64)[:, None]
    col = (1 - t) * np.array([30, 235, 230]) + t * np.array([215, 45, 200])
    out = under.copy()
    out[edge > 0] = (0, 0, 0, 255)
    out[shape > 0] = np.dstack([np.repeat(col[:, None, :], 64, 1), np.full((64, 64), 255)]).astype(np.uint8)[shape > 0]
    return out, shape > 0

def dds(img, fmt):
    b = io.BytesIO(); Image.fromarray(img).save(b, 'DDS', pixel_format=fmt); raw = b.getvalue()[128:]
    b.seek(0); return raw, np.array(Image.open(io.BytesIO(b.getvalue())).convert('RGBA'))

def twiddle(a):
    out = np.zeros_like(a.reshape(-1, 4))
    for y in range(64):
        for x in range(64):
            at = sum((x >> i & 1) << (2 * i) | (y >> i & 1) << (2 * i + 1) for i in range(6))
            out[at] = a[y, x]
    return out.tobytes()

class W(H):
    def __init__(s, pack=None):
        H.__init__(s, pack)
        s.data = {}; s.order = []; s.pix = {}
    def img_alloc(s):
        a = s.arg(0); w, h = s.imgs[a]; stride = w * 4 + 16          # padded rows; one buffer a size, as they are freed at once
        if (w, h) not in s.pix: s.pix[w, h] = s.alloc(stride * h)
        s.w32(a + 0x10, stride); s.w32(a + 0x14, s.pix[w, h]); s.ret(a)
    def lock(s):
        s.locks.append((s.arg(0), s.arg(1), s.arg(2))); s.ret(s.data.get(s.arg(0), s.pixels))
    def xlu_stock(s):
        s.order.append(('icon', s.states.get(1))); H.xlu_stock(s)
    def rect_stock(s):
        spr = s.arg(0); s.order.append(('icon', s.r32(s.r32(spr)) if s.r32(spr) else 0)); H.rect_stock(s)
    def draw(s):
        s.order.append(('quad', s.states.get(1))); M.draw(s)
    def raster(s, raw, fmt, depth=32, size=64):
        r = s.alloc(0x100); p = s.alloc(len(raw)); s.u.mem_write(p, raw); s.data[r] = p
        s.w32(r + 0xC, size); s.w32(r + 0x10, size); s.w32(r + 0x14, depth); s.u.mem_write(r + EXT + 0x11, bytes([fmt]))
        return r
    def weapon(s, ras):
        """one HUD frame's weapon icon: the game selects the raster, then draws"""
        s.order.clear(); s.draws.clear()
        s.go(S['ras'], (1, ras), what='raster select')
        args = (F32(77), F32(0.5), F32(48), F32(48), 255, 255, 255, 255, F32(1.0), 255)
        sp = STACK - 0x2000
        for a in reversed(args): sp -= 4; s.w32(sp, a)
        sp -= 4; s.w32(sp, RET)
        for r, v in ((UC_X86_REG_ESP, sp), (UC_X86_REG_EBX, 1), (UC_X86_REG_ESI, 2), (UC_X86_REG_EDI, 3), (UC_X86_REG_EBP, 4)):
            s.u.reg_write(r, v)
        for i in range(8): s.u.reg_write(UC_X86_REG_XMM0 + i, 0x1234000 + i)
        s.u.reg_write(UC_X86_REG_XMM1, F32(1158.5))
        s.u.emu_start(S['xlu'], RET, count=60_000_000)
        check(s.reg(UC_X86_REG_EIP) == RET and s.reg(UC_X86_REG_ESP) == sp + 4, 'icon: returns, stack')
        check([s.reg(r) for r in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)] == [1, 2, 3, 4], 'icon: registers')
        return list(s.order)
    def fist(s, ras):
        s.order.clear(); s.draws.clear()
        tex_ = s.alloc(8); s.w32(tex_, ras); spr = s.alloc(8); s.w32(spr, tex_)
        rect = s.alloc(16); col = s.alloc(4)
        for k, v in enumerate((1110.5, 125.0, 1206.5, 29.0)): s.wf(rect + 4 * k, v)
        s.go(S['rect'], (spr,), regs={UC_X86_REG_EAX: rect, UC_X86_REG_ECX: col}, pops=4, what='fist')
        return list(s.order)

rim = tex('rim')
def made(m, ras): return m.rasters.get(ras)
def over(m, order, name):
    """the box first, then a copy of the icon over it; returns the copy"""
    ok = len(order) == 2 and order[0][0] == 'quad' and order[1][0] == 'icon'
    check(ok and np.array_equal(made(m, order[0][1]), rim), name + ': box drawn first, icon over it %s' % [k for k, _ in order])
    return made(m, order[1][1]) if ok else None
def cleaned(copy, original, art, name):
    a = copy.astype(int); o = original.astype(int)
    body = cv2.erode(art.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    check(((np.abs(a - o).max(2) <= 6)[body]).mean() > 0.99, name + ': gun pixels kept %.3f' % (np.abs(a - o).max(2)[body] <= 6).mean())
    near_art = cv2.dilate(art.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    clear = (ref[..., 3] >= 128) & ~near_art
    left = int((a[..., 3][clear] > 40).sum())
    check(left <= 8, name + ': frame gone away from the gun (%d px left of %d)' % (left, clear.sum()))
    stray = int(((a[..., 3] > 128) & ~(cv2.dilate(art.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (a[..., :3].sum(2) > 150)).sum())
    check(stray <= 12, name + ': pale frame crumbs beside the gun: %d px' % stray)

shown = {}
# ---- the game's own icons: the redrawn art, decoded and kept a few at a time
sys.path.insert(0, '/tmp/w/img'); import lz4.block
import importlib.util
spec = importlib.util.spec_from_file_location('pack', '/tmp/w/img/pack.py'); pack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pack)
BLOB = open('/tmp/w/hd_art.bin', 'rb').read()
ART = {}
for i in range(struct.unpack_from('<I', BLOB)[0]):
    h, at, size = struct.unpack_from('<III', BLOB, 4 + 12 * i)
    pal = np.frombuffer(BLOB, np.uint8, 1024, at).reshape(256, 4)
    idx = np.frombuffer(lz4.block.decompress(BLOB[at + 1024:at + 1024 + size], uncompressed_size=16384), np.uint8)
    ART[h] = pal[idx].reshape(128, 128, 4)
SRC = pack.sources()                                       # the game's own textures
check(len(SRC) == len(ART) == 34, 'art for every icon the game has: %d, %d' % (len(SRC), len(ART)))
check(SRC['fist'][1] == FIST_RAW, 'fist: the same data as the game holds')

m = W(); slots = set(); ras_of = {}
for name, (fmt, data) in sorted(SRC.items()):
    r = m.raster(data, fmt); ras_of[name] = r
    c = over(m, m.weapon(r), name)
    if c is not None:
        check(c.shape == (128, 128, 4) and np.array_equal(c, ART[pack.locked_hash(data, fmt)]), name + ': its redrawn art')
        slots.add(m.order[1][1])
    check(m.locks[-1][0] == r, name + ': looked at its texture')
check(len(slots) == 3, 'only three textures ever made for them: %d' % len(slots))
made_n = len(m.rasters)
a1 = m.weapon(ras_of['uzi']); h1 = a1[1][1]; before = m.rasters[h1].copy()
a2 = m.weapon(ras_of['uzi'])
check(a2[1][1] == h1 and len(m.rasters) == made_n, 'the same weapon again: nothing remade')
m.weapon(ras_of['m4']); a3 = m.weapon(ras_of['uzi'])
check(a3[1][1] == h1 and np.array_equal(m.rasters[h1], before), 'back to it after one other: still held')
# the texture drawn last is never the one rewritten
last = None
for name in ('colt45', 'bat', 'sniper', 'uzi', 'camera', 'fist', 'colt45', 'M60'):
    o = m.weapon(ras_of[name]); cur = o[1][1]
    check(cur != last and np.array_equal(m.rasters[cur], ART[pack.locked_hash(SRC[name][1], SRC[name][0])]), 'switch to %s' % name)
    last = cur
m = W(); r = m.raster(FIST_RAW, 0x0F)
c = over(m, m.fist(r), 'fist on its own path')
if c is not None:
    check(np.array_equal(c, ART[pack.locked_hash(FIST_RAW, 0x0F)]), 'fist: redrawn art')
    shown['fist'] = (FIST, c)
n = len(m.rasters); m.fist(r); check(len(m.rasters) == n, 'fist: made once')
# one changed texel in a pack's icon: not the game's, so no redrawn art
fmt, data = SRC['m4']; other = bytearray(data); other[0] ^= 1
m = W(); c = over(m, m.weapon(m.raster(bytes(other), fmt)), 'a pack m4')
if c is not None: check(c.shape == (64, 64, 4), 'a pack icon keeps its own picture')

whole, art = gun(frame)
for fmt, code in (('DXT5', 0x0F), ('DXT3', 0x0E), ('DXT1', 0x0C)):
    src = whole.copy()
    if fmt == 'DXT1': src[..., 3] = np.where(src[..., 3] >= 128, 255, 0)
    raw, back = dds(src, fmt)
    m = W(); r = m.raster(raw, code)
    c = over(m, m.weapon(r), fmt)
    if c is None: continue
    cleaned(c, back, art, fmt)
    shown[fmt] = (back, c)
    n = len(m.rasters); m.weapon(r); check(len(m.rasters) == n, fmt + ': copy made once')
    r2 = m.raster(raw, code); m.weapon(r2); check(len(m.rasters) == n, fmt + ': same icon reloaded reuses its copy')
for name, raw in (('32-bit', whole[..., [2, 1, 0, 3]].tobytes()), ('32-bit swizzled', twiddle(whole[..., [2, 1, 0, 3]]))):
    m = W(); r = m.raster(raw, 0)
    c = over(m, m.weapon(r), name)
    if c is not None: cleaned(c, whole, art, name)

# a pack icon with no painted frame goes over the box; one with its own solid backdrop keeps the old order
bare, _ = gun(np.zeros((64, 64, 4), np.uint8))
m = W(); raw, back = dds(bare, 'DXT5'); c = over(m, m.weapon(m.raster(raw, 0x0F)), 'pack icon without a frame')
if c is not None: check(np.abs(c.astype(int) - back.astype(int))[back[..., 3] > 200].max() <= 6, 'pack icon: unchanged')
for name, r_of in (('solid backdrop', lambda m: m.raster(dds(np.full((64, 64, 4), (20, 90, 40, 255), np.uint8), 'DXT5')[0], 0x0F)),
                   ('128x128 icon', lambda m: m.raster(bytes(16384), 0x0F, size=128)),
                   ('unknown layout', lambda m: m.raster(bytes(4096), 0x0B, depth=8))):
    m = W(); r = r_of(m); o = m.weapon(r)
    check([k for k, _ in o] == ['icon', 'quad'] and o[0][1] == r, name + ': game icon, box over it as before')
m = W({'models\\hud.txd'}); r = m.raster(FIST_RAW, 0x0F); o = m.weapon(r)
check([k for k, _ in o] == ['icon'] and o[0][1] == r and not m.locks, 'pack with hud.txd: untouched')
o = m.fist(r); check([k for k, _ in o] == ['icon'] and not m.locks, 'pack with hud.txd: fist untouched')

# the calibration screen's sample: box, then the fist over it
m = W(); r = m.raster(FIST_RAW, 0x0F)
tex_ = m.alloc(8); m.w32(tex_, r); m.w32(0x519A58, tex_)
ebp = STACK - 0x800
for k, v in enumerate((1110.0, 29.0, 96.0, 96.0)): m.wf(ebp - 0x114 + 4 * k, v)
m.order.clear(); m.draws.clear()
m.go(call_tgt(0x5E49D8), regs={UC_X86_REG_EBP: ebp}, what='calibration sample')
check([k for k, _ in m.order] == ['quad', 'quad'] and np.array_equal(made(m, m.order[0][1]), rim), 'calibration: box, then the fist')
if len(m.draws) == 2:
    check(m.order[1][1] != r and m.rasters.get(m.order[1][1]) is not None and m.rasters[m.order[1][1]].shape == (128, 128, 4), 'calibration: the redrawn fist')
    check(near(bbox(m.draws[1][1]), (1110.0, 29.0, 1206.0, 125.0)), 'calibration: over the sample icon')

print('%d passed, %d failed' % (P, F))
