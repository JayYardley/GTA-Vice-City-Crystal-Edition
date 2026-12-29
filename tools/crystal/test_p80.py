"""Cutscene bars + subtitle backing: runs the game's own bar, subtitle and print code and reads what gets drawn."""
import struct, sys, pickle
exec(open('/tmp/w/test_ammo.py').read().replace("if __name__ == '__main__':", "if 0:"))
RECTS = []
bad = 0
def check(c, what):
    global bad
    if not c: bad += 1; print('FAIL', what)
    else: print('ok  ', what)

def machine(W, H, mode, aspect):
    m = A(W, H); u = m.u
    state(m, '/tmp/w/cal.pkl')
    u.mem_write(0x5D4C7F, bytes([mode]))
    m.w32(0x5D40A0 + 7 * 0x28, W); m.w32(0x5D40A4 + 7 * 0x28, H); m.wf(0x5D40A8 + 7 * 0x28, aspect)
    ret0 = m.alloc(16); sp0 = STACK - 0x3000; m.w32(sp0, ret0)
    m.run(0x5E37E2, ret0, {UC_X86_REG_ESP: sp0, UC_X86_REG_EBP: STACK - 0x1000})
    assert abs(m.rf(0x5D4438) - aspect * H / W) < 0.01, 'squeeze %f' % m.rf(0x5D4438)
    rec = m.r32(0x5D4FF0) and 0x5D4C78 or m.r32(0x5DA980 + 7 * 4)
    m.sizebyte = rec + 5
    u.mem_write(0x43F43D, b'\x01')
    m.rects = []
    def rect(*a):
        r = [m.rf(m.reg(UC_X86_REG_EAX) + 4 * i) for i in range(4)]
        col = bytes(u.mem_read(m.reg(UC_X86_REG_ECX), 4))
        m.rects.append((r, col)); m.ret(0)
    u.hook_add(UC_HOOK_CODE, rect, begin=0x1259D5, end=0x1259D5)
    obj = m.alloc(0x100); u.mem_write(obj + 0x74, b'\x01')
    u.hook_add(UC_HOOK_CODE, lambda *a: m.ret(obj), begin=0x183702, end=0x183702)
    cam = m.alloc(0x200); m.wf(cam + 0x150, 30.0)
    m.run(0x7F3A3, 0x7F3A3 + 0, {}) if False else None
    sp = STACK - 0x3000; ret = m.alloc(16); m.w32(sp, ret)
    m.run(0x7F3A3, ret, {UC_X86_REG_EDI: cam, UC_X86_REG_ESP: sp, UC_X86_REG_EBP: STACK - 0x1000})
    m.bars = m.rects; m.rects = []
    return m

def subtitle(m, text, cutscene=True):
    u = m.u
    u.mem_write(0x3977A8, text.encode('utf-16le') + b'\0\0')
    ebp = STACK - 0x2000; sp = ebp - 0x600
    m.quads = []; m.rects = []
    regs = {UC_X86_REG_EBP: ebp, UC_X86_REG_ESP: sp, UC_X86_REG_EBX: 0, UC_X86_REG_ESI: 0x529000, UC_X86_REG_EDI: 0x529000}
    u.mem_write(0x43F43D, b'\x01' if cutscene else b'\x00')
    u.mem_write(0x52F339, b'\x00')
    m.run(0x11B800, 0x11B9D8 if cutscene else 0x11BAFA, regs)
    m.call(0x113705)
    ys = [p[1] for v in m.quads for p in v if v[0][4] & 0xFFFFFF]
    xs = [p[0] for v in m.quads for p in v if v[0][4] & 0xFFFFFF]
    box = [(r, c) for r, c in m.rects if c[3] == 0xA0]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None, box

TEXTS = {'one line': "Tommy, over here!",
         'two lines': "Look, I don't care what Lance told you. Get the money, get in the helicopter and shoot anything that moves, alright?",
         'long': "Look, I don't care what Lance told you. Get the money, get in the helicopter and shoot anything that moves, alright? "
                 "And after that we go back to the mansion, count every last dollar twice and then you explain yourself to Sonny, understood?"}
ASPECTS = (('5:4', 5 / 4), ('4:3', 4 / 3), ('3:2', 3 / 2), ('16:10', 16 / 10), ('16:9', 16 / 9), ('21:9', 21 / 9), ('32:9', 32 / 9))
def look(m, t, cutscene=True):
    txt, box = subtitle(m, t, cutscene)
    r = box[0][0]
    bx1, bx2 = sorted((r[0], r[2])); by1, by2 = sorted((r[1], r[3]))
    lines = len({round(min(p[1] for p in v)) for v in m.quads})
    return txt, len(box), bx1, bx2, by1, by2, lines
def covered(txt, bx1, bx2, by1, by2, H):
    return bx1 <= txt[0] + 1 and bx2 >= txt[2] - 20 * H / 720 and by1 <= txt[1] + 1 and by2 >= txt[3] - 1
for W, H in ((1280, 720), (640, 480)):
    for label, aspect in ASPECTS:
        ratio = 1.0 if aspect <= 1.3334 else (0.8889 / aspect + 0.25 if aspect > 1.7778 else 1.3333 / aspect)
        m = machine(W, H, 1, aspect)
        (a, _), (b, _) = m.bars
        top = max(a[1], a[3]); bot = H - min(b[1], b[3])
        check(abs(top - bot) < 0.01 and abs(top + bot - H * 0.283333 * ratio) < 1.0, '%dx%d %s: equal bars %.0f/%.0f, total follows the aspect' % (W, H, label, top, bot))
        for name, t in TEXTS.items():
            txt, n, bx1, bx2, by1, by2, lines = look(m, t)
            block = lines * 18 * m.rf(0x5185f0)
            inside = txt[1] >= H - bot - 1 and by2 <= H + 1
            print('      %-5s %-9s %d line(s), text y %.0f..%.0f, bar starts %.0f%s' % (label, name, lines, txt[1], txt[3], H - bot, '' if inside else '  (rises above the bar)'))
            check(n == 1 and covered(txt, bx1, bx2, by1, by2, H) and txt[3] <= H + 1 and abs((bx1 + bx2) / 2 - W / 2) < 1, '%s %s: boxed, centred, on screen' % (label, name))
            if block <= bot - 4: check(inside, '%s %s: fits, so it is in the bar' % (label, name))
        g = look(m, TEXTS['two lines'], cutscene=False)
        check(g[1] == 1 and covered(g[0], g[2], g[3], g[4], g[5], H), '%s gameplay: boxed' % label)
    # bars off: the same place as with adaptive bars, at every aspect.  Original: in the middle of the stock bar.
    for label, aspect in ASPECTS:
        for name, text in TEXTS.items():
            on = look(machine(W, H, 1, aspect), text)
            m = machine(W, H, 2, aspect)
            off = look(m, text)
            check(not m.bars and abs(on[0][1] - off[0][1]) < 1.5, '%s %s: bars off does not move the subtitles (y %.0f / %.0f)' % (label, name, on[0][1], off[0][1]))
    m = machine(W, H, 0, 16 / 9)
    (a, _), (b, _) = m.bars
    check(abs(max(a[1], a[3]) - (0.15 * H - H * 22 / 480)) < 1, 'original mode: stock bars untouched')
    bot = H - min(b[1], b[3])
    txt = look(m, TEXTS['one line'])[0]
    check(abs((txt[1] + txt[3]) / 2 - (H - bot / 2)) < 4, 'original mode: centred in the stock bar')
    # the calibration screen's subtitle size
    for idx, k in ((7, 1.35), (8, 0.6)):
        m = machine(W, H, 1, 16 / 9)
        m.u.mem_write(m.sizebyte, bytes([m.u.mem_read(m.sizebyte, 1)[0] & 0xF0 | idx]))
        bot = H - min(m.bars[1][0][1], m.bars[1][0][3])
        txt, n, bx1, bx2, by1, by2, lines = look(m, "Tommy, over here!")
        mid = (txt[1] + txt[3]) / 2
        print('      size %.2f: text y %.0f..%.0f, bar %.0f..%d' % (k, txt[1], txt[3], H - bot, H))
        check(abs(mid - (H - bot / 2)) < 4 and covered(txt, bx1, bx2, by1, by2, H), 'size %.2f: centred in the bar' % k)
        check(abs(m.rf(0x5185f0) - H / 480 * 1.2) < 0.01, 'size %.2f: font size put back' % k)
check(m.u.mem_read(0x518603, 1)[0] == 0 and m.u.mem_read(0x518604, 1)[0] == 0, 'text background switched back off')
# helicopter rotor steps: the same per second at 30 and 60 FPS, identical to stock at 30
m = A(1280, 720); u = m.u
veh = m.alloc(0x600)
for fps, ts in ((30, 50 / 30), (60, 50 / 60)):
    for name, a, b, want, start in (('spin up', 0x13A6D0, 0x13A6F2, 0.001, 0.1), ('spin up RC', 0x13A6E2, 0x13A6F2, 0.003, 0.1),
                                    ('scripted spin up', 0x444B4, 0x444C0, 0.001, 0.1)):
        m.wf(0x373954, ts); m.wf(veh + 0x4F4, start)
        u.reg_write(UC_X86_REG_XMM1, 1234)
        m.run(a, b, {UC_X86_REG_EBX: veh, UC_X86_REG_EAX: veh + 0x4F4, UC_X86_REG_ESP: STACK - 0x800})
        got = struct.unpack('<f', struct.pack('<I', u.reg_read(UC_X86_REG_XMM0) & 0xFFFFFFFF))[0] - start
        check(abs(got - want * ts / (50 / 30)) < 1e-7 and u.reg_read(UC_X86_REG_XMM1) == 1234, '%d FPS %s step %.6f' % (fps, name, got))
    m.wf(veh + 0x4F4, 0.2)
    m.run(0x13A601, 0x13A609, {UC_X86_REG_EBX: veh, UC_X86_REG_ESP: STACK - 0x800})
    got = struct.unpack('<f', struct.pack('<I', u.reg_read(UC_X86_REG_XMM0) & 0xFFFFFFFF))[0]
    check(abs(got - 0.0005 * ts / (50 / 30)) < 1e-7, '%d FPS wind down step %.6f' % (fps, got))
print('bad', bad)
