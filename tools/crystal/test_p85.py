"""128MB support and the restored menu names."""
import sys, struct
from test_legacy import *
xbe = open(sys.argv[1], 'rb').read()
stock = open('/tmp/w/repo/source/Rev0/34903733.xbe', 'rb').read()
p38 = open('/mnt/user-data/uploads/Crystal-P38-HUD.xbe', 'rb').read()
n_ok = 0
def check(name, cond, detail=''):
    global n_ok
    assert cond, (name, detail); n_ok += 1; print('PASS', name)
check('header: the 64MB limit flag is off, the drive flags stay', struct.unpack_from('<I', xbe, 0x124)[0] == 3)
check('stock and the base build had it on', struct.unpack_from('<I', stock, 0x124)[0] == 7 == struct.unpack_from('<I', p38, 0x124)[0])
KQ = KERN + 0x900
def run(pages, status=0, regs_check=True):
    e = new(xbe)
    e.w32(0x28E060, KQ); e.w32(0x2C56E8, 0x1200000); e.w32(0x2C56EC, 0)
    seen = []
    def query(e):
        sp = e.reg(UC_X86_REG_ESP); p = e.r32(sp + 4)
        seen.append(e.r32(p))
        if status >= 0:
            for i, v in enumerate((0x24, pages, pages // 3, 0, 0, 0, 0, 0, 0)): e.w32(p + 4 * i, v)
        e.uc.reg_write(UC_X86_REG_EAX, status & 0xFFFFFFFF)
        e.w32(sp + 4, e.r32(sp)); e.uc.reg_write(UC_X86_REG_ESP, sp + 4)      # stdcall: drop the argument
    e.fn[KQ] = query
    regs = (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_EAX)
    vals = (0x11, 0x22, 0x33, 0x44, 12, 0x66, 0x77)
    sp0 = STACK + 0x70000
    for r, v in zip(regs, vals): e.uc.reg_write(r, v)
    e.uc.reg_write(UC_X86_REG_ESP, sp0); e.stops = {0x125EEB}
    e.uc.emu_start(0x125EE5, 0, count=200)
    assert e.reg(UC_X86_REG_EIP) == 0x125EEB, hex(e.reg(UC_X86_REG_EIP))
    assert tuple(e.reg(r) for r in regs) == vals and e.reg(UC_X86_REG_ESP) == sp0, 'registers changed'
    assert seen == [0x24], seen
    return e.r32(0x2C56E8), e.r32(0x2C56EC)
check('64MB (16384 pages): the game keeps 18MB and 12 car models', run(16384) == (18 << 20, 12), run(16384))
check('128MB (32768 pages): 48MB and 18 car models', run(32768) == (48 << 20, 18))
check('128MB machine reporting a little less (31000 pages) still counts', run(31000) == (48 << 20, 18))
check('query fails: stock numbers', run(32768, status=-1) == (18 << 20, 12))
# the car list behind the second number holds 20
o = 0x125E17 - 0x10000
check('the loaded-car list has 20 slots', xbe[o:o + 3] == bytes.fromhex('6a1459') and 18 < 20)
check('menu names are the originals again', b'Advanced settings' not in xbe and b'Advanced Settings' not in xbe and 'ADVANCED'.encode('utf-16le') not in xbe and b'B: Crystal Config\0' in xbe)
o = 0x1A8E4B - 0x10000
check('the title text call is back to how P38 had it (no retitling)', xbe[o:o + 5] == p38[o:o + 5])
print('ALL PASS', n_ok)
