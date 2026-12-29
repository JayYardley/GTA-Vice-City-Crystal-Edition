"""Calibration screen's mission title sample against the game's own title code.  Usage: test_p91.py P91.xbe"""
import sys, struct, capstone
from menu_harness import *
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESP, UC_X86_REG_EBP
xbe = open(sys.argv[1], 'rb').read()
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
def tgt(e, a): return int(next(cs.disasm(bytes(e.uc.mem_read(a, 5)), a)).op_str, 16)
def rf(e, a): return struct.unpack('<f', bytes(e.uc.mem_read(a, 4)))[0]
def wf(e, a, v): e.uc.mem_write(a, struct.pack('<f', v))
STR = STACK + 0x30000; FR = STACK + 0x60000; GAMEFR = STACK + 0x62000

def setup(W, H, wide, lang=0, off=(0, 0), margin=(0.0, 0.0), size=0, aspect=None):
    e = boot(xbe, W=W, H=H)
    e.w8(0x3D0050, wide); e.w32(0x2C07DC, lang); e.w8(0x3CFE64, 0)
    a = aspect or (16 / 9 if wide else 4 / 3)
    wf(e, 0x5D4438, a * H / W); wf(e, 0x52A8EC, a * H / W)
    e.w32(0x5D408C, 0); e.w32(0x5D4FF0, 1)                          # calibrating: the working copy holds the sizes
    e.uc.mem_write(0x5D4E30 + 0x14, struct.pack('<h', off[0])); e.uc.mem_write(0x5D4E30 + 0x16, struct.pack('<h', off[1]))
    e.w8(0x5D4C78 + 6, size << 4)
    wf(e, 0x5D4D44, 7.0); wf(e, 0x5D4D50, 9.0)                      # the other handles' margins must not be used
    wf(e, 0x5D4D48, margin[0]); wf(e, 0x5D4D54, margin[1])
    return e

def game_title(e):
    """run the game's own title code: scale, then position, through the calibration print hook"""
    got = {}
    def printed(e):
        esp = e.reg(UC_X86_REG_ESP)
        got.update(x=rf(e, esp + 4), y=rf(e, esp + 8), sx=rf(e, 0x5185EC), sy=rf(e, 0x5185F0), s=e.reg(UC_X86_REG_EAX))
    e.fn[0x113D9F] = printed
    e.call(0x11CCF7, ebx=0, ebp=GAMEFR, stop=0x11CDBC)
    e.call(0x11CF36, ebx=0, ebp=GAMEFR, stop=0x11CFC1)
    return got

def sample(e, off=(0, 0), text=b'The Party', ready=True):
    quads, fallback = [], []
    def draw_quads(e):
        esp = e.reg(UC_X86_REG_ESP)
        n, base = e.r32(esp + 4), e.reg(UC_X86_REG_ECX)
        assert e.reg(UC_X86_REG_EDX) == 0x51866C and e.reg(UC_X86_REG_EAX) == 0xC0DE and 1 <= n <= 10
        for i in range(n):
            x, y, w, h, col, ch = struct.unpack('<ffffII', bytes(e.uc.mem_read(base + i * 24, 24)))
            quads.append((x, y, w, h, col, ch))
        e.uc.reg_write(UC_X86_REG_EAX, 1 if ready else 0)
    e.fn[0x5E0C01] = draw_quads
    e.fn[0x5DBC31] = lambda e: fallback.append(1)
    e.uc.mem_write(STR, text + b'\0')
    wf(e, FR - 0x164, float(off[0])); wf(e, FR - 0x160, float(off[1]))
    stub = tgt(e, 0x5E4F5C)
    e.call(stub, args=(0, 0, 0, 1, STR, 0xC0DE, 0xFFFF96E1), ebp=FR, max_ins=100000)
    return quads, fallback

WIDTHS = None
for W, H, wide, lang, off, margin, size in (
        (640, 480, 0, 0, (0, 0), (0, 0), 0), (1280, 720, 1, 0, (0, 0), (0, 0), 0), (720, 480, 1, 0, (0, 0), (0, 0), 0),
        (640, 480, 1, 0, (0, 0), (0, 0), 0), (1280, 720, 1, 0, (-24, 13), (-6.0, -12.0), 0), (1280, 720, 1, 0, (10, -40), (0, 0), 3),
        (1280, 720, 1, 2, (0, 0), (0, 0), 0), (640, 480, 0, 0, (5, 5), (0, 0), 12)):
    e = setup(W, H, wide, lang, off, margin, size)
    g = game_title(e)
    q, fb = sample(e, off)
    text = [x for x in q if x[4] == 0xFFDCAC02]; shadow = [x for x in q if x[4] == 0xFF000000]
    widths = struct.unpack('<210h', bytes(e.uc.mem_read(0x2C48D8, 420)))
    sx, sy = g['sx'], g['sy']
    total = sum(widths[c - 32] for c in b'The Party') * sx
    last_end = text[-1][0] + widths[ord('y') - 32] * sx
    name = '%dx%d%s lang %d offset %s margin %s size %d' % (W, H, ' wide' if wide else '', lang, off, margin, size)
    check(name + ': same anchor and size as the game (x %.1f, y %.1f)' % (g['x'], g['y']),
          abs(last_end - g['x']) < 0.05 and all(abs(t[1] - g['y']) < 0.05 for t in text) and abs(text[0][0] - (g['x'] - total)) < 0.05
          and all(abs(t[2] - 32 * sx) < 0.05 and abs(t[3] - 20 * sy) < 0.05 for t in text), (g, text[0], text[-1], total, last_end))
    assert len(text) == 8 == len(shadow) and [t[5] for t in text] == [c - 32 for c in b'TheParty'] and not fb
    assert all(abs(s[0] - t[0] - 2) < 0.01 and abs(s[1] - t[1] - 2) < 0.01 for s, t in zip(shadow, text))
    assert q.index(shadow[-1]) < q.index(text[0])
check('eight glyphs from the cursive font, gold over a 2 px black shadow drawn first, nothing from the old lettering', True)

e = setup(1280, 720, 1)
q, fb = sample(e, ready=False)
check('if the font cannot be drawn the old sample is shown instead', fb == [1] and len(q) <= 10)
q, fb = sample(e, text=b'A Longer Title Here', ready=True)
check('longer text goes out in batches the game accepts', len(q) == 2 * 16 and not fb)

# the handle's marker moves to the same anchor
e = setup(1280, 720, 1, off=(-20, 8)); g = game_title(e)
seen = {}
def marked(e):
    esp = e.reg(UC_X86_REG_ESP)
    seen.update(ctx=e.r32(esp + 4), id=e.r32(esp + 8), x=rf(e, esp + 12), y=rf(e, esp + 16))
e.fn[0x5E3A2D] = marked
wf(e, FR - 0x164, -20.0); wf(e, FR - 0x160, 8.0)
e.call(tgt(e, 0x5E4712), args=(0xC0DE, 0xE, 0, 0), ebp=FR)
check('the marker sits on the title anchor', seen['ctx'] == 0xC0DE and seen['id'] == 0xE and abs(seen['x'] - g['x']) < 0.05 and abs(seen['y'] - g['y']) < 0.05, (seen, g))
check('the real title follows the handle of the sample', tgt(e, 0x11CFBC) == 0x5DBB6A)
print('ALL PASS', n_ok)
