import sys, struct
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

def draw(e):
    FN, DR = KERN + 0x800, STACK + 0x48000
    for k, v in enumerate((1, FN, FN + 1, FN + 2, FN + 3, FN + 4, FN + 5)): e.w32(DR + 4 * k, v)
    ops = []
    def arg(k): return e.r32(e.reg(UC_X86_REG_ESP) + 4 * k)
    def farg(k): return struct.unpack('<f', struct.pack('<I', arg(k)))[0]
    def ready(e): e.uc.reg_write(UC_X86_REG_EAX, 1)
    def nop(e): e.uc.reg_write(UC_X86_REG_EAX, 0)
    def rect(e): ops.append(('r', farg(2), farg(3), farg(4), farg(5), arg(6)))
    def text(e): ops.append(('t', farg(2), farg(3), farg(4), farg(5), arg(6), arg(7), cstr(e, arg(8))))
    for k, f in enumerate((ready, nop, rect, text, nop, nop)): e.fn[FN + k] = f
    eip = e.call(0x5D95ED, args=(ST, DR), max_ins=3000000)
    assert eip == KERN + 0x300, hex(eip)
    ret = e.reg(UC_X86_REG_EAX)
    assert ret == 1, ret
    return ops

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
    for o in ops:
        if o[0] == 'r':
            x0, y0, x1, y1 = (round(v) for v in o[1:5])
            if x1 > x0 and y1 > y0: img.alpha_composite(Image.new('RGBA', (x1 - x0, y1 - y0), col(o[5])), (x0, y0))
        else:
            _, x, y, sx, sy, argb, right, s = o
            px = 1.34 * sy; top = y - 1.165 * sy
            for ch in s:
                if ord(ch) not in g: x += 10 * px / 30; continue
                a, b, c, d = g[ord(ch)]
                gl = atlas.crop((a, b, c, d)).resize((max(1, round((c - a) * px / 30)), max(1, round((d - b) * px / 30))), Image.LANCZOS)
                lay = Image.new('RGBA', gl.size, col(argb)); lay.putalpha(gl.getchannel('A'))
                img.alpha_composite(lay, (max(0, round(x)), max(0, round(top))))
                x += (c - a) * px / 30
    return img.convert('RGB')

def default_ini(xbe, **kw):
    i = xbe.find(b'[Crystal]\r\n'); t = xbe[i:xbe.index(b'DeadzoneFix=1\r\n', i) + 15]
    for k, v in kw.items():
        a = t.index(b'\n' + k.encode() + b'=') + len(k) + 2
        b = t.index(b'\r', a); t = t[:a] + v.encode() + t[b:]
    return b'\0' * 0x1FAA + t
