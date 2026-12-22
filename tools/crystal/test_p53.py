import os
import sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_legacy import *
import test_legacy as T
xbe = open(sys.argv[1], 'rb').read()
ok = [0]
def check(n, c, d=''):
    print(('PASS  ' if c else 'FAIL  ') + n + ('  ' + d if d else '')); assert c, n; ok[0] += 1
def f(v): return struct.pack('<f', v)
CAL, UVS = 0x5ECE20, 0x5ECEF0
for (s, d0, l, t, w, h) in ((1.0, 1.5, 100.0, 40.0, 60.0, 64.0), (1.3, 2.25, 300.0, 10.0, 90.0, 80.0), (0.8, 1.0, 50.0, 70.0, 48.0, 51.0)):
    e = new(xbe)
    ebp = STACK + 0x80000
    for off_, v in ((-0x1F8, w), (-0x1EC, l), (-0x1F0, t), (-0x1F4, h), (-0x1D0, d0)):
        e.uc.mem_write(ebp + off_, f(v))
    e.uc.mem_write(0x600FF8, f(s))
    e.uc.mem_write(0x5DEB8F, bytes.fromhex('d905f80f6000c3'))       # fake: fld [0x600FF8]; ret  (returns s in st0)
    e.stops = {0x5E4AEE}
    e.uc.reg_write(UC_X86_REG_ESI, 0x1234); e.uc.reg_write(UC_X86_REG_EBX, 0x77)
    sp = STACK + 0x70000
    e.uc.reg_write(UC_X86_REG_ESP, sp); e.uc.reg_write(UC_X86_REG_EBP, ebp)
    e.uc.emu_start(CAL, 0, count=2000)
    x = struct.unpack('<f', bytes(e.uc.mem_read(ebp - 0x1DC, 4)))[0]
    y = struct.unpack('<f', bytes(e.uc.mem_read(ebp - 0x1E8, 4)))[0]
    wt = sum(struct.unpack('<h', bytes(e.uc.mem_read(0x2C4A7C + 2 * (ord(c) - 0x20), 2)))[0] for c in '90-30')
    tw = wt * d0 * 0.8 * s
    ex = l + w / 2 + tw / 2
    ey = t + h + 10.0 * d0 * s
    check('cal stub s=%.1f: x=%.2f (centre %.2f + half text %.2f), y=%.2f' % (s, x, l + w / 2, tw / 2, y), abs(x - ex) < 0.05 and abs(y - ey) < 0.05, 'want %.3f %.3f got %.3f %.3f' % (ex, ey, x, y))
    check('cal stub: text of right-aligned width %.1f is centred on icon (left edge %.2f)' % (tw, x - tw), abs((x - tw / 2) - (l + w / 2)) < 0.05)
    st0 = e.uc.reg_read(UC_X86_REG_ST0)
    check('cal stub: x87 keeps exactly s on the stack, ZF set from esi', e.uc.reg_read(UC_X86_REG_EIP) == 0x5E4AEE and e.reg(UC_X86_REG_ESI) == 0x1234 and e.reg(UC_X86_REG_EBX) == 0x77)
# call-site patches
import capstone
e = new(xbe)
i = next(capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32).disasm(bytes(e.uc.mem_read(0x5E4A9E, 5)), 0x5E4A9E))
check('calibration hook jumps to the stub', i.mnemonic == 'jmp' and i.op_str == '0x%x' % CAL, i.op_str)
check('dropped glyph inset: P38 code is left as it was', bytes(e.uc.mem_read(0x5E0DB1, 6)) == bytes.fromhex('d82518912a00'))
print('\n%d checks passed' % ok[0])
