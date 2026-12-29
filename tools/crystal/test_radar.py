"""Runs the radar code of a built XBE in an emulator. RW and file calls are faked; the HUD's own ring code runs for real."""
import struct, sys, math, subprocess
import numpy as np, cv2
from PIL import Image
from unicorn import *
from unicorn.x86_const import *
sys.path.insert(0, '/tmp/w')
XBE = sys.argv[1]
X = open(XBE, 'rb').read()
n = struct.unpack_from('<I', X, 0x11C)[0]; so = struct.unpack_from('<I', X, 0x120)[0] - 0x10000
SECS = [struct.unpack_from('<IIIII', X, so + i * 56) for i in range(n)]   # flags, va, vsize, raw, rsize
NM = subprocess.check_output  # unused
import build_crystal as B
res2 = None
STACK, HEAP, RET = 0x00A00000, 0x01000000, 0x00B00000
P = F = 0
def check(c, msg):
    global P, F
    if c: P += 1
    else: F += 1; print('FAIL', msg)

def symbols():
    """addresses of the stubs, read from the patched call sites"""
    def call_tgt(va):
        for _, v, vs, ro, rs in SECS:
            if v <= va < v + rs:
                o = ro + va - v; assert X[o] == 0xE8
                return va + 5 + struct.unpack_from('<i', X, o + 1)[0]
    return dict(disc=call_tgt(0x11B3C1), disc2=call_tgt(0x11B514), north=call_tgt(0x9FADE), cal=call_tgt(0x5E3C67))
SYM = symbols()

class M:
    def __init__(s, pack=None):
        u = s.u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(0x10000, 0x700000); u.mem_write(0x10000, X[:0x1000])
        for _, v, vs, ro, rs in SECS:
            u.mem_write(v, X[ro:ro + min(rs, vs)])
        u.mem_map(STACK - 0x100000, 0x200000); u.mem_map(HEAP, 0x400000); u.mem_map(RET, 0x1000)
        s.heap = HEAP + 0x100; s.imgs = {}; s.rasters = {}; s.states = {}; s.draws = []; s.stock_north = []; s.exists_calls = []
        s.pack = pack                       # None = vanilla, else set of relative paths the active pack ships
        if pack is not None:
            s.w32(0x5ED000, len(pack) + 1); u.mem_write(0x5ED62D, b'D:\\modpacks\\test\\\0')
        for a, fn in ((0x1D1810, s.img_create), (0x1D1860, s.img_alloc), (0x1D4D10, s.find_fmt), (0x1D4B10, s.ras_create),
                      (0x1D4CE0, s.ras_set), (0x1D25C0, s.zero1), (0x1D4990, s.zero1), (0x1CE490, s.state), (0x12EEA6, s.draw),
                      (0x5E7A17, s.zero), (0x5DEAE1, s.exists), (0xA1AC2, s.north_stock)):
            u.hook_add(UC_HOOK_CODE, lambda uc, addr, size, f: f(), fn, begin=a, end=a)
    def r32(s, a): return struct.unpack('<I', s.u.mem_read(a, 4))[0]
    def w32(s, a, v): s.u.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF))
    def rf(s, a): return struct.unpack('<f', s.u.mem_read(a, 4))[0]
    def wf(s, a, v): s.u.mem_write(a, struct.pack('<f', v))
    def reg(s, r): return s.u.reg_read(r)
    def alloc(s, n): a = s.heap; s.heap += (n + 31) & ~15; return a
    def arg(s, k): return s.r32(s.reg(UC_X86_REG_ESP) + 4 + 4 * k)
    def ret(s, v=0):
        sp = s.reg(UC_X86_REG_ESP); s.u.reg_write(UC_X86_REG_EIP, s.r32(sp)); s.u.reg_write(UC_X86_REG_ESP, sp + 4)
        s.u.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF)
        s.u.reg_write(UC_X86_REG_ECX, 0xCCCCCCCC); s.u.reg_write(UC_X86_REG_EDX, 0xDDDDDDDD)
    def zero(s): s.ret(0)
    def zero1(s): s.ret(1)
    def img_create(s):
        w, h, d = s.arg(0), s.arg(1), s.arg(2); a = s.alloc(0x20); s.imgs[a] = (w, h); s.ret(a)
    def img_alloc(s):
        a = s.arg(0); w, h = s.imgs[a]; stride = w * 4 + 16          # padded rows: the loader must use the stride
        s.w32(a + 0x10, stride); s.w32(a + 0x14, s.alloc(stride * h)); s.ret(a)
    def find_fmt(s):
        a = s.arg(0); w, h = s.imgs[a]
        for k, v in zip(range(2, 6), (w, h, 32, 0x504)): s.w32(s.arg(k), v)
        s.ret(1)
    def ras_create(s):
        a = s.alloc(16); s.rasters[a] = None; s.ret(a)
    def ras_set(s):
        ras, img = s.arg(0), s.arg(1); w, h = s.imgs[img]; st = s.r32(img + 0x10); px = s.r32(img + 0x14)
        s.rasters[ras] = np.frombuffer(bytes(s.u.mem_read(px, st * h)), np.uint8).reshape(h, st)[:, :w * 4].reshape(h, w, 4).copy()
        s.ret(ras)
    def state(s): s.states[s.arg(0)] = s.arg(1); s.ret(1)
    def draw(s):
        v = [struct.unpack('<ffffIff', s.u.mem_read(s.arg(1) + i * 0x1C, 0x1C)) for i in range(s.arg(2))]
        s.draws.append((s.states.get(1), v)); s.ret(1)
    def exists(s):
        p = bytes(s.u.mem_read(s.reg(UC_X86_REG_EAX), 200)).split(b'\0')[0].decode('latin1'); s.exists_calls.append(p)
        rel = p.lower().replace('d:\\modpacks\\test\\', '').replace('\\\\', '\\')
        s.ret(1 if s.pack and rel in s.pack else 0)
    def north_stock(s):
        s.stock_north.append((s.rf(s.reg(UC_X86_REG_ESP) + 4), s.rf(s.reg(UC_X86_REG_ESP) + 8), s.arg(2), s.reg(UC_X86_REG_EDI) & 0xFFFF)); s.ret(0)

    def call(s, addr, args=(), regs={}):
        sp = STACK - 0x1000
        for a in reversed(args): sp -= 4; s.w32(sp, a)
        sp -= 4; s.w32(sp, RET)
        keep = {UC_X86_REG_EBX: 0x11111111, UC_X86_REG_ESI: 0x22222222, UC_X86_REG_EDI: 0x33333333, UC_X86_REG_EBP: 0x44444444}
        keep.update(regs); keep[UC_X86_REG_ESP] = sp
        for r, v in keep.items(): s.u.reg_write(r, v)
        s.u.emu_start(addr, RET, count=20_000_000)
        assert s.reg(UC_X86_REG_EIP) == RET, 'did not return from %X' % addr
        for r, v in keep.items():
            if r != UC_X86_REG_ESP and r not in (UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX):
                check(s.reg(r) == v, 'register changed by %X' % addr)
        check(s.reg(UC_X86_REG_ESP) == sp + 4, 'stack after %X' % addr)
        return s.reg(UC_X86_REG_EAX)

    def disc_pass(s, which, rect):
        """call a ring stub the way the HUD does: eax = 0x519B20, rect at [ebp+8]"""
        ebp = STACK - 0x400
        for k, v in enumerate(rect): s.wf(ebp + 8 + 4 * k, v)
        s.w32(0x519B20, s.stock_tex())
        s.call(SYM[which], regs={UC_X86_REG_EAX: 0x519B20, UC_X86_REG_EBP: ebp})
        return s.states.get(1)
    def stock_tex(s):
        if not hasattr(s, '_st'):
            s._st = s.alloc(8); s.stock_ras = s.alloc(8); s.w32(s._st, s.stock_ras)
        return s._st
    def north(s, x, y):
        a = [struct.unpack('<I', struct.pack('<f', v))[0] for v in (x, y)] + [255]
        s.call(SYM['north'], a, {UC_X86_REG_EDI: 3})

# geometry measured on the 720p screenshot: ring centre (109.75, 602.5), half size 87.6
CX, CY, R = 109.75, 602.5, 87.6
RECT = (CX - R, CY + R, CX + R, CY - R)          # x1, bottom, x2, top
SHADOW = (CX - R + 2, CY + R + 2, CX + R + 2, CY - R + 2)
def npos(deg): t = math.radians(deg); return CX + (R - 6) * math.sin(t), CY - (R - 6) * math.cos(t)

def frame(m, deg):
    m.draws = []; m.stock_north = []
    a = m.disc_pass('disc', SHADOW); b = m.disc_pass('disc2', RECT)
    x, y = npos(deg); m.north(x, y)
    return a, b

for name, pack, ours in (('vanilla', None, True), ('pack without hud.txd', {'models\\generic.txd', 'data\\handling.cfg'}, True),
                         ('pack with hud.txd', {'models\\hud.txd'}, False)):
    m = M(pack); a, b = frame(m, 0)
    check(a == b, name + ': both ring passes use the same raster')
    if ours:
        check(b != m.stock_ras and b in m.rasters, name + ': ring uses the embedded art')
        check(len(m.draws) == 4 and not m.stock_north, name + ': needle and badge drawn, no N')
        check(m.states.get(9) == 2, name + ': bilinear')
        disc = m.rasters[b]; north = m.rasters[m.draws[0][0]]
        check(disc.shape == (256, 256, 4) and north.shape == (32, 64, 4), name + ': texture sizes')
        check(np.array_equal(disc, np.array(Image.open('/tmp/w/radar/tex_disc.png'))), name + ': ring pixels match the art')
        check(np.array_equal(north, np.array(Image.open('/tmp/w/radar/tex_north.png'))), name + ': marker pixels match the art')
        for _, sh in m.draws[0::2]: check(all(v[4] == 0x73000000 for v in sh), name + ': soft shadow first')
        for _, wh in m.draws[1::2]: check(all(v[4] == 0xFFFFFFFF for v in wh), name + ': then the piece, untinted')
        bv = m.draws[3][1]
        check([(v[5], v[6]) for v in bv] == [(.5, 0), (1, 0), (1, 1), (.5, 1)], name + ': badge from the right half')
        cal = m.call(SYM['cal'], regs={})
        check(m.r32(m.r32(m.reg(UC_X86_REG_EDX))) == b, name + ': calibration sample uses the ring')
        before = len(m.imgs); frame(m, 90); check(len(m.imgs) == before, name + ': textures are built once')
        if pack is not None: check(any('hud.txd' in p.lower() for p in m.exists_calls), name + ': asked the pack for hud.txd')
        asked = len(m.exists_calls); frame(m, 45); check(len(m.exists_calls) == asked, name + ': asks only once')
    else:
        check(b == m.stock_ras, name + ': ring left to the game')
        check(not m.draws and len(m.stock_north) == 1, name + ': normal N')
        x, y = npos(0); s = m.stock_north[0]
        check(abs(s[0] - x) < 1e-3 and abs(s[1] - y) < 1e-3 and s[2] == 255 and s[3] == 3, name + ': N arguments untouched')
        m.call(SYM['cal']); check(m.reg(UC_X86_REG_EDX) == 0x519B20, name + ': calibration sample untouched')

m = M()
x, y = npos(0); m.north(x, y)
check(len(m.stock_north) == 1 and not m.draws, 'no ring drawn (blips-only radar): the N stays')
m = M(); frame(m, 0); m.draws = []; m.north(x, y)
check(len(m.stock_north) == 1 and not m.draws, 'ring not redrawn since the last N: the N stays')

# the needle points outwards at every bearing, also on a squashed radar
for sx, sy in ((1.0, 1.0), (1.0, 0.83)):
    for deg in range(0, 360, 15):
        m = M(); m.disc_pass('disc2', (CX - R * sx, CY + R * sy, CX + R * sx, CY - R * sy))
        t = math.radians(deg); m.north(CX + (R - 6) * sx * math.sin(t), CY - (R - 6) * sy * math.cos(t))
        v = m.draws[1][1]
        b = m.draws[3][1]
        check(b[0][1] == b[1][1] and b[0][0] == b[3][0] and b[1][0] > b[0][0] and b[3][1] > b[0][1], 'badge upright at %d' % deg)
        top = ((v[0][0] + v[1][0]) / 2, (v[0][1] + v[1][1]) / 2); low = ((v[2][0] + v[3][0]) / 2, (v[2][1] + v[3][1]) / 2)
        nr = lambda p: math.hypot((p[0] - CX) / (R * sx), (p[1] - CY) / (R * sy))
        ang = math.degrees(math.atan2((top[0] - CX) / sx, -(top[1] - CY) / sy)) % 360
        check(1.14 < nr(top) < 1.19 and 0.9 < nr(low) < 0.94 and min(abs(ang - deg), 360 - abs(ang - deg)) < 0.1, 'bearing %d (%.2f)' % (deg, sy))

# ---- preview built only from what the XBE drew ----
def blit(bg, tex, v):
    h, w = tex.shape[:2]
    src = np.float32([[v[i][5] * w, v[i][6] * h] for i in (0, 1, 3)]) - 0.5
    dst = np.float32([[v[i][0], v[i][1]] for i in (0, 1, 3)]) - 0.5
    A = cv2.getAffineTransform(src, dst)
    col = v[0][4]
    img = tex.copy(); img[..., :3] = img[..., :3] * ((col & 0xFF) / 255)
    lay = cv2.warpAffine(img, A, (bg.shape[1], bg.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    al = lay[..., 3:4].astype(np.float32) / 255
    return (bg * (1 - al) + lay[..., :3] * al).astype(np.uint8)

def quad(rect, col):
    x1, b, x2, t = rect
    return [(x1, t, 0, 0, col, 0, 0), (x2, t, 0, 0, col, 1, 0), (x2, b, 0, 0, col, 1, 1), (x1, b, 0, 0, col, 0, 1)]

def scene(deg):
    m = M(); r = frame(m, deg)[1]
    bg = np.full((720, 320, 3), (92, 110, 100), np.uint8)
    cv2.circle(bg, (int(CX), int(CY)), int(R - 4), (150, 150, 140), -1, cv2.LINE_AA)
    cv2.line(bg, (40, 640), (200, 540), (105, 105, 100), 14, cv2.LINE_AA)
    bg = blit(bg, m.rasters[r], quad(SHADOW, 0xFF000000)); bg = blit(bg, m.rasters[r], quad(RECT, 0xFFFFFFFF))
    for ras, v in m.draws: bg = blit(bg, m.rasters[ras], v)
    return bg[470:720, 0:250]

tiles = [scene(d) for d in (0, 70, 200, 290)]
Image.fromarray(np.hstack(tiles)).save('/tmp/w/radar/p75-preview.png')
print('%d passed, %d failed' % (P, F))
