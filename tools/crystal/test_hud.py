"""Runs the HUD restyle code of a built XBE in an emulator: the game's own sprite, rectangle and print code runs for real,
RenderWare and file calls are faked."""
import struct, sys, pickle
import numpy as np
from PIL import Image
exec(open('/tmp/w/test_radar.py').read().split("def symbols():")[0])
sys.path.insert(0, '/tmp/w'); sys.path.insert(0, '/tmp/w/cap')
import txd

def call_tgt(va):
    for _, v, vs, ro, rs in SECS:
        if v <= va < v + rs:
            o = ro + va - v; assert X[o] == 0xE8
            return va + 5 + struct.unpack_from('<i', X, o + 1)[0]
SYM = dict(font=call_tgt(0x11319B), xlu=call_tgt(0x118E99), rect=call_tgt(0x118FB4), cross=call_tgt(0x118A1A),
           arrow=call_tgt(0x9FA7E), help=call_tgt(0x11BFB5), box=call_tgt(0x113E48))
exec('class M:' + open('/tmp/w/test_radar.py').read().split('class M:')[1].split('# geometry measured')[0])

_, _, _, AT, _ = (None,) * 5
info = txd.decode('/tmp/w/cap/fonts.txd')['font1']
STOCK = open('/tmp/w/cap/fonts.txd', 'rb').read()[info[2]:info[2] + 512 * 512]
WANT = open('/tmp/w/hud/fonts_patched.txd', 'rb').read()[info[2]:info[2] + 512 * 512]
EXT = 0x60

def F32(v): return struct.unpack('<I', struct.pack('<f', v))[0]

class H(M):
    def __init__(s, pack=None, fmt=0x0F, size=512):
        M.__init__(s, pack)
        u = s.u
        s.w32(0x2C090C, 1280); s.w32(0x2C0908, 720)
        s.wf(0x52a8ec, 1.0)
        s.w32(0x5AB470, EXT)
        s.font_tex = s.alloc(16); s.font_ras = s.alloc(0x100); s.pixels = s.alloc(512 * 512)
        s.w32(s.font_tex, s.font_ras); s.w32(s.font_ras + 0xC, size); s.w32(s.font_ras + 0x10, size)
        u.mem_write(s.font_ras + EXT + 0x11, bytes([fmt])); u.mem_write(s.pixels, STOCK)
        s.locks = []; s.unlocks = 0; s.icon_calls = []; s.rect = (0, 0, 0, 0)
        for a, fn in ((0x1D0AC0, s.tex_read), (0x1D4BA0, s.lock), (0x1D4970, s.unlock), (0x10324C, s.xlu_stock),
                      (0x125169, s.rect_stock), (0x5E3CB3, s.zero), (0x1800A1, s.zero), (0x114110, s.zero), (0x114225, s.text_rect)):
            u.hook_add(UC_HOOK_CODE, lambda uc, addr, sz, f: f(), fn, begin=a, end=a)
    def tex_read(s): s.ret(s.font_tex)
    def lock(s): s.locks.append((s.arg(0), s.arg(1), s.arg(2))); s.ret(s.pixels)
    def unlock(s): s.unlocks += 1; s.ret(1)
    def xlu_stock(s):
        s.icon_calls.append((s.u.reg_read(UC_X86_REG_XMM1) & 0xFFFFFFFF, [s.arg(i) for i in range(10)])); s.ret(0)
    def rect_stock(s):
        s.icon_calls.append((s.reg(UC_X86_REG_EAX), s.reg(UC_X86_REG_ECX), s.arg(0)))
        sp = s.reg(UC_X86_REG_ESP); s.u.reg_write(UC_X86_REG_EIP, s.r32(sp)); s.u.reg_write(UC_X86_REG_ESP, sp + 8)
    def text_rect(s):
        a = s.reg(UC_X86_REG_EBX)
        for k, v in enumerate(s.rect): s.wf(a + 4 * k, v)
        s.ret(0)
    def go(s, addr, args=(), regs={}, pops=0, what=''):
        sp = STACK - 0x2000
        for a in reversed(args): sp -= 4; s.w32(sp, a)
        sp -= 4; s.w32(sp, RET)
        keep = {UC_X86_REG_EBX: 0x11111111, UC_X86_REG_ESI: 0x22222222, UC_X86_REG_EDI: 0x33333333, UC_X86_REG_EBP: STACK - 0x800}
        keep.update(regs); keep[UC_X86_REG_ESP] = sp
        for r, v in keep.items(): s.u.reg_write(r, v)
        for i in range(8): s.u.reg_write(UC_X86_REG_XMM0 + i, 0x1234000 + i)
        s.u.emu_start(addr, RET, count=60_000_000)
        check(s.reg(UC_X86_REG_EIP) == RET, what + ': returns')
        check(s.reg(UC_X86_REG_ESP) == sp + 4 + pops, what + ': stack balance %d' % (s.reg(UC_X86_REG_ESP) - sp - 4))
        for r in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP):
            if r in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EBP): check(s.reg(r) == keep[r], what + ': register kept')

def tex(name): return np.array(Image.open('/tmp/w/hud/tex_%s.png' % name))
def quads(m): return [(m.rasters.get(r), v, r) for r, v in m.draws]
def bbox(v): xs = [p[0] for p in v]; ys = [p[1] for p in v]; return min(xs), min(ys), max(xs), max(ys)
near = lambda a, b, e=0.05: all(abs(x - y) < e for x, y in zip(a, b))

PACKS = {'vanilla': None, 'pack without either': {'models\\generic.txd'}, 'pack with hud.txd': {'models\\hud.txd'},
         'pack with fonts.txd': {'models\\fonts.txd'}}
preview = {}
for name, pack in PACKS.items():
    own_hud = name != 'pack with hud.txd'; own_font = name != 'pack with fonts.txd'

    # ---- font
    m = H(pack)
    m.go(SYM['font'], (0x518670, 0x2AFE58, 0x2AFE60), pops=12, what=name + ' font')
    check(m.r32(0x518670) == m.font_tex, name + ': font sprite loaded by the game as before')
    got = bytes(m.u.mem_read(m.pixels, 512 * 512))
    if own_font:
        check(got == WANT, name + ': font blocks patched exactly')
        check(m.locks == [(m.font_ras, 0, 1)] and m.unlocks == 1, name + ': locked once for writing and unlocked')
    else:
        check(got == STOCK and not m.locks, name + ': pack font left alone')
    preview.setdefault('font', got)

    # ---- weapon icon, weapon path: 96 px icon centred at (1158.5, 77)
    m = H(pack)
    args = (F32(77), F32(0.5), F32(48), F32(48), 255, 255, 255, 255, F32(1.0), 255)
    m.u.reg_write(UC_X86_REG_XMM1, F32(1158.5))
    sp_args = args
    def run_xlu():
        sp = STACK - 0x2000
        for a in reversed(sp_args): sp -= 4; m.w32(sp, a)
        sp -= 4; m.w32(sp, RET)
        for r, v in ((UC_X86_REG_ESP, sp), (UC_X86_REG_EBX, 1), (UC_X86_REG_ESI, 2), (UC_X86_REG_EDI, 3), (UC_X86_REG_EBP, 4)):
            m.u.reg_write(r, v)
        for i in range(8): m.u.reg_write(UC_X86_REG_XMM0 + i, 0x1234000 + i)
        m.u.reg_write(UC_X86_REG_XMM1, F32(1158.5))
        m.u.emu_start(SYM['xlu'], RET, count=60_000_000)
        check(m.reg(UC_X86_REG_ESP) == sp + 4, name + ' icon A: stack')
        check([m.reg(r) for r in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)] == [1, 2, 3, 4], name + ' icon A: registers')
    run_xlu()
    check(m.icon_calls == [(F32(1158.5), list(args))], name + ': the game icon is drawn with its own arguments')
    if own_hud:
        check(len(m.draws) == 1, name + ': one rim')
        ras, v, _ = quads(m)[0]
        check(np.array_equal(ras, tex('rim')), name + ': rim pixels')
        check(near(bbox(v), (1109.5, 28.0, 1209.5, 128.0)), name + ': rim placed %s' % (bbox(v),))
        preview['rim'] = (ras, v)
    else:
        check(not m.draws, name + ': no rim over the pack icon')

    # ---- weapon icon, fist path
    m = H(pack)
    rect = m.alloc(16); col = m.alloc(4)
    for k, v in enumerate((1110.5, 125.0, 1206.5, 29.0)): m.wf(rect + 4 * k, v)
    m.go(SYM['rect'], (0x519A58,), regs={UC_X86_REG_EAX: rect, UC_X86_REG_ECX: col}, pops=4, what=name + ' icon B')
    check(m.icon_calls == [(rect, col, 0x519A58)], name + ': fist drawn with its own arguments')
    check(len(m.draws) == (1 if own_hud else 0), name + ': fist rim')
    if own_hud: check(near(bbox(m.draws[0][1]), (1109.5, 28.0, 1209.5, 128.0)), name + ': fist rim placed')

    # ---- crosshair: our quad at a whole-pixel size; the game's own quad shrinks to nothing
    def sight(rc, colour=0xFFFFFFFF):
        m = H(pack)
        stock = m.stock_tex(); m.w32(0x519B58, stock)
        rect = m.alloc(16)
        for k, v in enumerate(rc): m.wf(rect + 4 * k, v)
        col = m.alloc(4); m.w32(col, colour)
        uvs = [F32(v) for v in (0, 0, 1, 0, 0, 1, 1)]
        m.go(SYM['cross'], [0x519B58] + uvs, regs={UC_X86_REG_EAX: rect, UC_X86_REG_ECX: col}, pops=32, what=name + ' crosshair')
        check(near([m.rf(rect + 4 * k) for k in range(4)], rc), name + ': game rect not modified')
        return m
    for rc, want, uv in (((592, 244, 688, 340), (603.5, 255.5, 675.5, 327.5), (0, 0, 72 / 128, 72 / 128)),
                         ((288, 144, 352, 208), (295.5, 151.5, 343.5, 199.5), (76 / 128, 0, 124 / 128, 48 / 128)),
                         ((540, 200, 740, 400), (565, 225, 715, 375), (0, 0, 72 / 128, 72 / 128))):
        m = sight(rc)
        if own_hud:
            seen = [(m.rasters.get(r), v) for r, v in m.draws if bbox(v)[2] - bbox(v)[0] > 0.01]
            check(len(seen) == 1, name + ': one visible sight')
            ras, v = seen[0]
            check(np.array_equal(ras, tex('cross')), name + ': crosshair pixels')
            check(near(bbox(v), want), name + ': crosshair placed %s' % (bbox(v),))
            us = [p[-2] for p in v]; vs = [p[-1] for p in v]
            check(near((min(us), min(vs), max(us), max(vs)), uv, 1e-4), name + ': crosshair texels %s' % ((min(us), min(vs), max(us), max(vs)),))
            check(all(p[4] == 0xFFFFFFFF for p in v), name + ': the game colour')
            if rc[0] == 592: preview['cross'] = (ras, v)
        else:
            check(len(m.draws) == 1 and m.draws[0][0] == m.stock_ras and near(bbox(m.draws[0][1]), rc), name + ': stock sight untouched')

    # ---- player arrow
    m = H(pack)
    stock = m.stock_tex(); m.w32(0x4423D0, stock)
    m.go(SYM['arrow'], (0x4423D0, F32(108), F32(603), F32(1.3), 255), what=name + ' arrow')
    check(len(m.draws) == 1, name + ': one arrow')
    ras, v, rid = quads(m)[0]
    if own_hud:
        check(np.array_equal(ras, tex('arrow')), name + ': arrow pixels')
        preview['arrow'] = (ras, v)
    else:
        check(rid == m.stock_ras, name + ': stock arrow')
    ref = H(pack); ref.w32(0x4423D0, ref.stock_tex())
    ref.go(0xA19B2, (0x4423D0, F32(108), F32(603), F32(1.3), 255), what='stock arrow')
    check(ref.draws[0][1] == v, name + ': arrow position and angle exactly as the game would')

    # ---- help box: print wrapper -> the game's PrintString -> the game's DrawRect
    def help_run(alpha, via_help=True):
        m = H(pack)
        m.rect = (70.0, 141.0, 470.0, 37.0)
        u = m.u
        u.mem_write(0x518603, b'\x01'); u.mem_write(0x518610, bytes((0, 0, 0, alpha)))
        text = m.alloc(4); m.w32(text, 0)
        if via_help:
            m.go(SYM['help'], (F32(80), F32(50)), regs={UC_X86_REG_EAX: text}, what=name + ' help')
        else:
            m.go(0x113D9F, (F32(80), F32(50)), regs={UC_X86_REG_EAX: text}, what=name + ' other text box')
        return m
    m = help_run(229)
    black = [d for d in m.draws if d[0] in (0, None)]
    ours_ = [(m.rasters[r], v) for r, v in m.draws if r in m.rasters]
    check(len(black) == 1 and near(bbox(black[0][1]), (70, 37, 470, 141)), name + ': the black box is the game\'s, unchanged')
    if own_hud:
        check(len(ours_) > 20, name + ': rim drawn in slices (%d)' % len(ours_))
        check(all(np.array_equal(r, tex('helpbox')) for r, _ in ours_), name + ': rim pixels')
        xs = [p[0] for _, v in ours_ for p in v]; ys = [p[1] for _, v in ours_ for p in v]
        check(near((min(xs), min(ys), max(xs), max(ys)), (64, 31, 478, 149)), name + ': rim extent %s' % ((min(xs), min(ys), max(xs), max(ys)),))
        check(m.states.get(6) == 1 and m.states.get(8) == 1 and m.states.get(1) == 0 and m.states.get(12) == 1, name + ': states handed back')
        check(max(p[4] >> 24 for _, v in ours_ for p in v) == 255, name + ': full strength at the game maximum')
        preview['help'] = (ours_, black[0][1])
        half = help_run(100)
        a = max(p[4] >> 24 for r, v in half.draws if r in half.rasters for p in v)
        check(a == 100 * 255 // 229, name + ': fades with the box (%d)' % a)
        check(not [1 for r, v in help_run(0).draws if r in half.rasters or r not in (0, None)], name + ': nothing when faded out')
    else:
        check(not ours_, name + ': pack help box left alone')
    other = help_run(229, via_help=False)
    check(len(other.draws) == 1, name + ': other text boxes get no rim')

pickle.dump(preview, open('/tmp/w/hud/preview.pkl', 'wb'))
print('%d passed, %d failed' % (P, F))
