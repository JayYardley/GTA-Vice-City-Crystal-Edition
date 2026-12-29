"""The load and save pages' date lines are drawn further left, and put back.  usage: test_daterows.py crystal.xbe"""
import sys, struct
from menu_harness import *
from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI
xbe = open(sys.argv[1], 'rb').read()
P = F = 0
def check(c, name):
    global P, F
    P += bool(c); F += not c
    if not c: print('FAIL', name)
def rf(e, a): return struct.unpack('<f', bytes(e.uc.mem_read(a, 4)))[0]
def wf(e, a, v): e.uc.mem_write(a, struct.pack('<f', v))
PAGE, OBJS, VEC = STACK + 0x50000, STACK + 0x60000, STACK + 0x58000
for label, vslot, stock, base, mode in (('load', 0x2B26B4, 0x184FF4, 0x140, 8), ('save', 0x2B2640, 0x182E93, 0x70, 0)):
    e = boot(xbe)
    for k in range(0x800): e.w32(PAGE + 4 * k, 0)
    e.w32(PAGE + 0x4C, 1); e.w32(PAGE + 0x6B0, mode)
    stub = e.r32(vslot)
    check(stub != stock and stub >= 0x600000, label + ': the draw goes through the save list code')
    stock_at = stock
    want = {}
    for i in range(8):
        for part, x in ((0, 218.0), (0x10, 308.5)):                # name, date
            o = OBJS + (i * 2 + (part > 0)) * 0x110
            for k in range(68): e.w32(o + 4 * k, 0)
            wf(e, o + 0x40, x + i * 0.25); wf(e, o + 0x44, -100.0 - 30 * i)
            vec = VEC + (i * 2 + (part > 0)) * 16
            e.w32(vec, o)
            row = PAGE + base + i * 0x34 + part
            e.w32(row + 4, vec); e.w32(row + 8, vec + 4)
            want[o] = x + i * 0.25
    seen = {}
    def drawn(e):
        seen.update({o: (rf(e, o + 0x40), e.r32(o + 8)) for o in want})
        seen['ecx'] = e.reg(UC_X86_REG_ECX)
        esp = e.reg(UC_X86_REG_ESP); e.uc.reg_write(UC_X86_REG_EIP, e.r32(esp)); e.uc.reg_write(UC_X86_REG_ESP, esp + 4)
    for o in want: e.w32(o + 8, 0)
    e.uc.hook_add(UC_HOOK_CODE, lambda uc, a, s, _: drawn(e), begin=stock_at, end=stock_at)
    e.call(stub, ecx=PAGE, max_ins=200000)
    check(seen.get('ecx') == PAGE, label + ': the game draws the page as before')
    dates = [o for k, o in enumerate(sorted(want)) if k % 2]; names = [o for k, o in enumerate(sorted(want)) if not k % 2]
    check(all(abs(seen[o][0] - (want[o] - 80)) < 1e-3 and seen[o][1] & 2 for o in dates), label + ': all 8 date lines 80 units left while drawn')
    check(all(seen[o][0] == want[o] for o in names), label + ': names not moved')
    check(all(rf(e, o + 0x40) == want[o] and rf(e, o + 0x44) < 0 for o in want), label + ': everything back afterwards')
    for off, val in ((0x4C, 0), (0x6B0, 3)):
        if label == 'save' and off == 0x6B0: continue
        old = e.r32(PAGE + off); e.w32(PAGE + off, val); seen.clear()
        for o in want: e.w32(o + 8, 0)
        e.call(stub, ecx=PAGE, max_ins=200000)
        check(all(seen[o][0] == want[o] and not seen[o][1] & 2 for o in want), label + ': rows not on screen are not touched')
        e.w32(PAGE + off, old)
        for o in want: e.w32(o + 8, 0)
    seen.clear()
    for i in range(8): e.w32(PAGE + base + i * 0x34 + 0x14, 0)
    e.call(stub, ecx=PAGE, max_ins=200000)
    check(all(seen[o][0] == want[o] for o in want), label + ': a page with no rows yet is left alone')
print('%d passed, %d failed' % (P, F))
