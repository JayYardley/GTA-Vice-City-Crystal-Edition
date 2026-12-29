"""Runs the HUD's own ammo code (font setup -> our hook -> the game's PrintString) and records the glyph quads drawn."""
import struct, sys, pickle
import numpy as np
exec(open('/tmp/w/test_radar.py').read().split("def symbols():")[0])
exec('class M:' + open('/tmp/w/test_radar.py').read().split('class M:')[1].split('# geometry measured')[0])
SYM = {}
def F32(v): return struct.unpack('<I', struct.pack('<f', v))[0]

class A(M):
    def __init__(s, W=1280, H=720):
        M.__init__(s)
        u = s.u
        s.w32(0x2C090C, W); s.w32(0x2C0908, H); s.wf(0x52a8ec, 1.0)
        s.trace = []; s.chars = []
        u.hook_add(UC_HOOK_CODE, lambda *a: (s.chars.append((s.rf(s.reg(UC_X86_REG_ESP) + 4), s.rf(s.reg(UC_X86_REG_ESP) + 8), s.r32(s.reg(UC_X86_REG_ESP) + 0x14))), None), begin=0x113a17, end=0x113a17)
        u.mem_write(0x440E7A, b'\x01')
        s.quads = []
        u.hook_add(UC_HOOK_CODE, lambda *a: s.indexed(), begin=0x1ce510, end=0x1ce510)
        u.hook_add(UC_HOOK_MEM_UNMAPPED, lambda uc, t, a, sz, v, d: (print('unmapped %X at eip %X' % (a, uc.reg_read(UC_X86_REG_EIP))), False)[1])
    def indexed(s):
        base, n = s.arg(1), s.arg(2)
        v = [struct.unpack('<ffffIff', s.u.mem_read(base + i * 0x1C, 0x1C)) for i in range(n)]
        for i in range(0, n, 4): s.quads.append(v[i:i + 4])
        s.ret(1)
    def run(s, a, b, regs):
        for r, v in regs.items(): s.u.reg_write(r, v)
        s.u.emu_start(a, b, count=20_000_000)
        assert s.reg(UC_X86_REG_EIP) == b, 'stopped at %X' % s.reg(UC_X86_REG_EIP)

def state(m, cal):
    """the calibration tables as the game's own ini loader leaves them"""
    if cal:
        m.u.mem_write(0x5D4000, pickle.load(open(cal, 'rb')))
        m.w32(0x5D408C, 7); m.u.mem_write(0x3D0050, b'\x01')

def weapon(text='61-30', W=1280, H=720, cal='/tmp/w/cal.pkl'):
    """the HUD's weapon icon and ammo count, in the order the game runs them: nothing is handed to the ammo code"""
    m = A(W, H); u = m.u
    state(m, cal)
    ebp = STACK - 0x2000; sp = ebp - 0x600
    spr = m.alloc(8); ras = m.alloc(8); m.w32(spr, ras)
    m.wf(ebp + 0x70, 255.0)
    u.mem_write(ebp - 0x2f4, text.encode('utf-16le') + b'\0\0')
    regs = {UC_X86_REG_EBP: ebp, UC_X86_REG_ESP: sp, UC_X86_REG_EBX: 0, UC_X86_REG_ESI: 0x529000, UC_X86_REG_EDI: spr}
    m.draws = []
    m.run(0x118da9, 0x118e9e, regs)
    m.icon = [v for _, v in m.draws][0]
    m.run(0x118fb9, 0x11904e, regs)
    m.draws = []; m.quads = []
    regs[UC_X86_REG_EDI] = 0x529000
    m.run(0x1190ae, 0x119173, regs)
    m.call(0x113705)
    return m

def ammo(W=1280, H=720, icx=1158.5, icb=125.0, text='61-30', setup=None):
    m = A(W, H)
    u = m.u
    ebp = STACK - 0x2000; sp = ebp - 0x600
    for off in (0x1c, 0x34):                       # the calibration item records the HUD reads
        for k in range(4): m.wf(ebp + off + 4 * k, 0.0)
    m.wf(ebp + 0x70, 255.0)
    u.mem_write(ebp - 0x2f4, text.encode('utf-16le') + b'\0\0')
    if setup: setup(m, ebp)
    base = {UC_X86_REG_EBP: ebp, UC_X86_REG_ESP: sp, UC_X86_REG_EBX: 0, UC_X86_REG_ESI: 0x529000, UC_X86_REG_EDI: 0x529000}
    m.run(0x118fb9, 0x11904e, base)                # font style, scale, centring as the HUD sets them
    m.draws = []
    m.w32(0x600F78, F32(icx)); m.w32(0x600F7C, F32(icb)); m.w32(0x600F80, 1)
    m.run(0x1190ae, 0x119173, {UC_X86_REG_ESP: sp, UC_X86_REG_EBX: 0, UC_X86_REG_EBP: ebp, UC_X86_REG_ESI: 0x529000})
    m.call(0x113705)                               # CFont::DrawFonts: turns the buffered letters into quads
    return m

if __name__ == '__main__':
    for cal in (None, '/tmp/w/cal.pkl'):
        m = weapon(cal=cal)
        ix = [p[0] for p in m.icon]; iy = [p[1] for p in m.icon]
        tx = [p[0] for v in m.quads if v[0][4] for p in v]; ty = [p[1] for v in m.quads if v[0][4] for p in v]
        print('calibration' if cal else 'defaults', 'icon x %.1f..%.1f (mid %.1f) y %.1f..%.1f' % (min(ix), max(ix), (min(ix)+max(ix))/2, min(iy), max(iy)))
        print('   captured', m.rf(0x600F78), m.rf(0x600F7C), 'scale', m.rf(0x5185ec), m.rf(0x5185f0))
        print('   letters', [round(min(p[0] for p in v),1) for v in m.quads if v[0][4]], 'y', round(min(ty),1))
