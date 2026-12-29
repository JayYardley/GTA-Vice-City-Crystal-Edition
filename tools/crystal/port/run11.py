#!/usr/bin/env python3
"""Run a test written for the 1.0 build against the 1.1 build.   run11.py <test.py> <crystal-1.1.xbe>
The test keeps using 1.0 addresses; the emulator translates them both ways."""
import sys, struct, bisect, pickle, runpy
import unicorn
from unicorn.x86_const import *
test, xbe = sys.argv[1], sys.argv[2]
sys.argv = ['x', '/tmp/w/P92.xbe']; sys.path.insert(0, '/tmp/w/port')
import port
from port import x0, x1, code, data, FIXED, T0, T1
LO, HI0, HI1 = 0x12000, 0x5D4000, 0x5D4000

def build(fwd):
    cm = {a: c.most_common(1)[0][0] for a, c in code.items()}
    dm = {a: c.most_common(1)[0][0] for a, c in data.items()}
    dm.update({v: T1[o] for v, o in T0.items()})
    for k, v in FIXED.items():
        if k not in (0x1750DB, 0x17510E, 0x1750E7): (cm if k < 0x28DF00 else dm)[k] = v
    if not fwd:
        cm = {v: k for k, v in cm.items()}; dm = {v: k for k, v in dm.items()}
    m = dict(dm); m.update(cm)
    return m, sorted(m)
F, FK = build(True); B, BK = build(False)
def look(m, keys, a):
    if a < LO or a >= HI0: return a
    if a in m: return m[a]
    i = bisect.bisect_right(keys, a) - 1
    return m[keys[i]] + (a - keys[i]) if i >= 0 else a
def T(a): return look(F, FK, a)
def Ti(a): return look(B, BK, a)

REGS = {UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP}
from amap import XBE
_x = XBE(open(xbe, 'rb').read())
LOADS = {(q['va'], q['rs']) for q in _x.secs}
SMALL = {(q['va'], q['rs']) for q in _x.secs if q['rs'] <= 0x40}
Real = type(unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_32))
class Uc(Real):
    raw = False
    def __new__(cls, *a, **k): return object.__new__(cls)
    def mem_write(self, a, b):
        if self.raw: return Real.mem_write(self, a, b)
        if len(b) > 0x40 and (a, len(b)) in LOADS or (a, len(b)) in SMALL: return Real.mem_write(self, a, b)
        if len(b) == 4: b = struct.pack('<I', T(struct.unpack('<I', bytes(b))[0]))
        return Real.mem_write(self, T(a), bytes(b))
    def mem_read(self, a, n):
        if self.raw: return Real.mem_read(self, a, n)
        t = T(a); r = Real.mem_read(self, t, n)
        if n == 5 and LO <= a < HI0 and x0.sec(a) and x0.sec(a)['name'] == '.text' and r[0] in (0xE8, 0xE9):
            v = struct.unpack('<I', bytes(r[1:]))[0]
            return bytearray(r[:1]) + struct.pack('<I', (Ti((t + 5 + v) & 0xFFFFFFFF) - (a + 5)) & 0xFFFFFFFF)
        if n == 4:
            v = struct.unpack('<I', bytes(r))[0]
            if LO <= a < HI0 and x0.sec(a) and x0.sec(a)['name'] == '.text' and Real.mem_read(self, t - 1, 1)[0] in (0xE8, 0xE9):
                return bytearray(struct.pack('<I', (Ti((t + 4 + v) & 0xFFFFFFFF) - (a + 4)) & 0xFFFFFFFF))
            return bytearray(struct.pack('<I', Ti(v)))
        return r
    def reg_write(self, r, v):
        if not self.raw:
            if r == UC_X86_REG_EIP or r in REGS: v = T(v)
        return Real.reg_write(self, r, v)
    def reg_read(self, r, *a):
        v = Real.reg_read(self, r, *a)
        if not self.raw and (r == UC_X86_REG_EIP or r in REGS): v = Ti(v)
        return v
    def emu_start(self, begin, until, *a, **k): return Real.emu_start(self, T(begin), T(until), *a, **k)
    def hook_add(self, kind, cb, user_data=None, begin=1, end=0, *a, **k):
        if kind & (unicorn.UC_HOOK_CODE | unicorn.UC_HOOK_BLOCK):
            f = lambda uc, addr, size, ud, cb=cb: cb(self, Ti(addr), size, ud)
        elif kind & (unicorn.UC_HOOK_MEM_READ | unicorn.UC_HOOK_MEM_WRITE | unicorn.UC_HOOK_MEM_FETCH | unicorn.UC_HOOK_MEM_UNMAPPED | unicorn.UC_HOOK_MEM_INVALID | unicorn.UC_HOOK_MEM_READ_AFTER):
            f = lambda uc, acc, addr, size, val, ud, cb=cb: cb(self, acc, Ti(addr), size, val, ud)
        else:
            f = cb
        if begin <= end: begin, end = T(begin), T(end)
        return Real.hook_add(self, kind, f, user_data, begin, end, *a, **k)
unicorn.Uc = Uc

sys.path.insert(0, '/tmp/w')
import test_p39_fps as H
init = H.Emu.__init__
def init2(self, *a, **k):
    Uc.raw = True
    try: init(self, *a, **k)
    finally: Uc.raw = False
    self.w32(0x28DF68, H.KERN + 0x100); self.w32(0x28DF6C, H.KERN + 0x200)
H.Emu.__init__ = init2
H.Uc = Uc
sys.argv = [test, xbe]
runpy.run_path(test, run_name='__main__')
