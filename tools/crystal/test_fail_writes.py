"""Every open of T:, U: and D: is refused: does the start-up path and the menu still run? (emulation)"""
import sys, struct
from sim_restart import Console, Fast, M, KERN
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EAX
xbe = open(sys.argv[1], 'rb').read()
orig = Fast._code; refused = []
def code(s, uc, addr, size, _):
    if addr == KERN + 0x100:
        esp = uc.reg_read(UC_X86_REG_ESP); ans = s.r32(s.r32(esp + 12) + 4)
        name = bytes(uc.mem_read(s.r32(ans + 4), struct.unpack('<H', bytes(uc.mem_read(ans, 2)))[0])).decode('latin1')
        refused.append(name); uc.reg_write(UC_X86_REG_EAX, 0xC0000022); s._ret(0x24); return
    orig(s, uc, addr, size, _)
Fast._code = code
c = Console(xbe, 1280, 720); e = c.boot()
print('booted and menu opened; refused:', sorted(set(refused)))
for tab in range(3):
    c.goto(tab, 0); c.press(3); M.draw(c.e)
c.goto(0, 7); c.press(4); c.press(1); c.press(4); M.draw(c.e)
print('settings changed and Mod Hub tried; no crash. save-failed flag:', c.e.r8(M.FAIL_), 'hub:', c.e.r8(M.HUB))
