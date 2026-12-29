import sys, struct
exec(open('/tmp/w/test_radar.py').read().split("# geometry measured")[0])
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
for pack in (None, {'models\\hud.txd'}):
    m = M(pack); base = RET + 0x100
    code, _ = Ks(KS_ARCH_X86, KS_MODE_32).asm('fldpi; fld1; stc; call 0x%X; setc byte ptr [0xB00808]; fstp dword ptr [0xB00800]; fstp dword ptr [0xB00804]; ret' % SYM['cal'], base)
    m.u.mem_write(base, bytes(code))
    m.call(base)                      # first call: asks the pack and builds the textures with two values on the FPU stack
    check(abs(m.rf(0xB00800) - 1) < 1e-6 and abs(m.rf(0xB00804) - math.pi) < 1e-6, 'calibration stub keeps the FPU stack')
    check(bytes(m.u.mem_read(0xB00808, 1)) == b'\x01', 'calibration stub keeps the flags')
print('%d passed, %d failed' % (P, F))
