import sys, struct
import numpy as np
from test_legacy import *
from PIL import Image
ATT = '/mnt/user-data/attachments/16e57ab0-780c-5f60-b864-254c914e2d55/'
TAB, SEL, HUB, HSEL, FAIL_, PICKED = (0x600F48 + i for i in range(6))
ST = STACK + 0x40000
import capstone
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def boot(xbe, ini=None, W=1280, H=720, **game):
    e = new(xbe, ini)
    hook = int(next(cs.disasm(bytes(e.uc.mem_read(0x5DA8EE, 5)), 0x5DA8EE)).op_str, 16)
    e.call(hook, ebp=STACK + 0x90000, stop=0x175208)
    g = dict(bright=7, subs=1, hud=1, cut=1, can720=1, sd=0)
    g.update(game)
    e.w32(0x2C090C, W); e.w32(0x2C0908, H)
    e.w32(0x5A4BE0, g['bright'] << 5); e.w8(0x5A4BDC, g['subs']); e.w8(0x440E7A, g['hud'])
    e.w8(0x5D4C7F, g['cut']); e.w8(0x5D401F, 2 if g['can720'] else 0); e.w8(0x5D4017, g['sd'])
    for k in range(62): e.w32(ST + 4 * k, 0)
    e.w32(ST, 1); e.w32(ST + 0x10, 1); e.w32(ST + 0x14, 0)
    return e

def cstr(e, a): return bytes(e.uc.mem_read(a, 80)).split(b'\0')[0].decode('latin1')

QUADS, CTX = 0x5D44E0, STACK + 0x49000     # the popup's quad batch and a renderer context

class Word(tuple):
    """a 't' op put back together from the menu's one-call-per-glyph drawing; xs keeps each glyph's x"""

def words(ops, adv):
    out = []
    for o in ops:
        if o[0] != 't' or len(o[7]) != 1: out.append(o); continue
        _, x, y, sx, sy, argb, right, s = o
        p = out[-1] if out else None
        if isinstance(p, Word) and p[2:7] == o[2:7]:
            want = p.xs[-1] + adv(p[7][-1]) * 1.34 * sx / 30
            if abs(x - want) < 0.05:
                w = Word(p[:7] + (p[7] + s,)); w.xs = p.xs + [x]; out[-1] = w; continue
        w = Word(o); w.xs = [x]; out.append(w)
    return out

ADV = (11,5,11,14,10,13,12,5,6,6,14,9,5,6,5,11,11,5,11,11,12,11,11,11,11,11,5,5,7,6,7,11,10,11,11,11,11,11,11,11,11,5,11,11,10,
       22,11,11,11,17,17,11,12,11,12,19,11,11,11,6,11,6,10,17,10,11,11,11,11,11,11,11,11,5,11,11,8,17,11,11,11,17,11,11,12,11,
       12,19,11,11,11,6,2,6,12)
TRACK = 2                       # the menu's own extra space after each glyph (crystal_menu.c)
GLYPH = 1.28 / 1.34             # the console draws a glyph at this much of the menu's text size

def draw(e, anim=False):
    """run the menu through the game's real fill routine; returns rects ('r'), other quads ('q') and text ('t')"""
    FN, DR = KERN + 0x800, STACK + 0x48000
    for k, v in enumerate((CTX, FN, FN + 1, 0x5D65E5, FN + 3, FN + 4, FN + 5)): e.w32(DR + 4 * k, v)
    for k in range(16): e.w32(CTX + 4 * k, 0)
    H = e.r32(0x2C0908)
    e.w32(CTX + 0x20, struct.unpack('<I', struct.pack('<f', H))[0])
    if not anim: e.w32(0x600F5C, 0)         # a settled frame, unless the tab-change animation is wanted
    ops = []
    def arg(k): return e.r32(e.reg(UC_X86_REG_ESP) + 4 * k)
    def farg(k): return struct.unpack('<f', struct.pack('<I', arg(k)))[0]
    def flush(e=e):
        n = e.r32(CTX + 0xC)
        assert n <= 12, n
        for i in range(n):
            raw = bytes(e.uc.mem_read(QUADS + i * 0x90, 0x90))
            p = []
            for j in range(4):
                x, y = struct.unpack_from('<2f', raw, j * 0x24)
                p.append((x, H - y, struct.unpack_from('<I', raw, j * 0x24 + 0x18)[0]))
            tl, bl, tr, br = p
            if (tl[0] == bl[0] and tr[0] == br[0] and tl[1] == tr[1] and bl[1] == br[1]
                    and len({v[2] for v in p}) == 1 and tr[0] > tl[0] and bl[1] > tl[1]):
                if tl[2] >> 24: ops.append(('r', tl[0], tl[1], br[0], br[1], tl[2]))
            else:
                ops.append(('q', p))
        e.w32(CTX + 0xC, 0)
    def ready(e): e.uc.reg_write(UC_X86_REG_EAX, 1)
    def end(e): flush(); e.uc.reg_write(UC_X86_REG_EAX, 0)
    def text(e):
        flush()
        ops.append(('t', farg(2), farg(3), farg(4), farg(5), arg(6), arg(7), cstr(e, arg(8))))
    for k, f in ((0, ready), (1, end), (3, text), (4, end), (5, end)): e.fn[FN + k] = f
    e.fn[0x5D6033] = lambda e: flush()                  # batch full
    if 0x19982D not in e.fn: e.fake.setdefault(0x19982D, 600)      # milliseconds: the glint is part way across
    eip = e.call(0x5D95ED, args=(ST, DR), max_ins=6000000)
    assert eip == KERN + 0x300, hex(eip)
    ret = e.reg(UC_X86_REG_EAX)
    assert ret == 1, ret
    return words(ops, lambda ch: ADV[ord(ch) - 32] + TRACK)

_atlas = None
def glyphs():
    global _atlas
    if not _atlas:
        a = Image.open(ATT + 'e267d7ee-RWFont.dds').convert('RGBA'); g = {}
        for ln in open(ATT + '158da768-RwFont.met').read().split('\n'):
            p = ln.split()
            if len(p) == 5: g[int(p[0])] = tuple(map(int, p[1:]))
        _atlas = (a, g)
    return _atlas

def render(ops, W, H):
    atlas, g = glyphs()
    img = Image.new('RGBA', (W, H), (16, 23, 38, 255))
    def col(c): return ((c >> 16) & 255, (c >> 8) & 255, c & 255, c >> 24)
    px_ = None
    def tri(px_, p):
        (ax, ay, _), (bx, by, _), (cx, cy, _) = p
        d = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if d <= 1e-4: return                                  # wrong way round (or empty): the console may cull it
        x0, x1 = max(int(min(ax, bx, cx)), 0), min(int(max(ax, bx, cx)) + 2, W)
        y0, y1 = max(int(min(ay, by, cy)), 0), min(int(max(ay, by, cy)) + 2, H)
        if x1 <= x0 or y1 <= y0: return
        xs, ys = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / d
        l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / d
        l3 = 1 - l1 - l2
        m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        if not m.any(): return
        cs_ = np.array([[(v[2] >> 16) & 255, (v[2] >> 8) & 255, v[2] & 255, v[2] >> 24] for v in p], np.float32)
        c = l1[..., None] * cs_[0] + l2[..., None] * cs_[1] + l3[..., None] * cs_[2]
        al = c[..., 3:] / 255 * m[..., None]
        reg = px_[y0:y1, x0:x1]
        reg += (c[..., :3] - reg) * al
    for o in ops:
        if o[0] in 'rq':
            if px_ is None: px_ = np.array(img.convert('RGB'), np.float32)
            if o[0] == 'r':
                x0, y0, x1, y1, c = o[1:6]
                q = [(x0, y0, c), (x0, y1, c), (x1, y0, c), (x1, y1, c)]
            else: q = o[1]
            tri(px_, (q[0], q[2], q[1])); tri(px_, (q[1], q[2], q[3]))
        else:
            if px_ is not None: img = Image.fromarray(px_.clip(0, 255).astype(np.uint8)).convert('RGBA'); px_ = None
            _, x, y, sx, sy, argb, right, s = o
            px = 1.34 * sy; top = y - 1.165 * sy
            for k, ch in enumerate(s):
                if isinstance(o, Word): x = o.xs[k]
                if ord(ch) not in g: x += 10 * px / 30; continue
                a, b, c, d = g[ord(ch)]
                gl = atlas.crop((a, b, c, d)).resize((max(1, round((c - a) * px * GLYPH / 30)),
                                                      max(1, round((d - b) * px * GLYPH / 30))), Image.LANCZOS)
                lay = Image.new('RGBA', gl.size, col(argb)); lay.putalpha(gl.getchannel('A').point(lambda v, a=argb >> 24: v * a // 255))
                img.alpha_composite(lay, (max(0, round(x)), max(0, round(top))))
                x += (c - a) * px * GLYPH / 30     # (per-glyph builds set x from the op instead)
    if px_ is not None: img = Image.fromarray(px_.clip(0, 255).astype(np.uint8))
    return img.convert('RGB')

def default_ini(xbe, **kw):
    i = xbe.find(b'[Crystal]\r\n'); t = xbe[i:xbe.index(b'DeadzoneFix=1\r\n', i) + 15]
    for k, v in kw.items():
        a = t.index(b'\n' + k.encode() + b'=') + len(k) + 2
        b = t.index(b'\r', a); t = t[:a] + v.encode() + t[b:]
    return b'\0' * 0x1FAA + t
