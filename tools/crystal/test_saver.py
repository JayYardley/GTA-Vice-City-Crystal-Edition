import os
import sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_p39_fps import Emu, STACK, KERN
from unicorn.x86_const import *
x = open(sys.argv[1],'rb').read()
class SEmu(Emu):
    def __init__(s, xbe, ini):
        s.fileb = bytearray(ini) if ini is not None else None
        super().__init__(xbe, ini)
        s.uc.mem_write(0x28DF70, struct.pack('<I', KERN + 0x400))
        s.created = False
    def _code(s, uc, addr, size, _):
        if addr == KERN + 0x100:
            esp = s.reg(UC_X86_REG_ESP); disp = s.r32(esp + 4 + 28); iosb = s.r32(esp + 4 + 12); info = 1
            if s.fileb is None:
                if disp != 3: uc.reg_write(UC_X86_REG_EAX, 0xC0000034); s._ret(0x24); return
                s.fileb = bytearray(); info = 2; s.created = True
            s.w32(s.r32(esp + 4), 0x1234); s.w32(iosb, 0); s.w32(iosb + 4, info)
            uc.reg_write(UC_X86_REG_EAX, 0); s._ret(0x24); return
        if addr == KERN + 0x400:   # NtReadFile(handle,evt,apc,ctx,iosb,buf,len,&off)
            esp = s.reg(UC_X86_REG_ESP); a = [s.r32(esp + 4 + 4 * i) for i in range(8)]
            off = s.r32(a[7]); n = a[6]; data = bytes(s.fileb[off:off + n])
            uc.mem_write(a[5], data); s.w32(a[4], 0); s.w32(a[4] + 4, len(data))
            uc.reg_write(UC_X86_REG_EAX, 0); s._ret(0x20); return
        if addr == 0x5E1426: pass  # run real saver
        if addr == 0x5DECDB:
            esp = s.reg(UC_X86_REG_ESP); ln, wr = s.r32(esp + 4), s.r32(esp + 8)
            off = s.reg(UC_X86_REG_ECX); buf = s.reg(UC_X86_REG_EDX)
            if wr:
                if len(s.fileb) < off: s.fileb += bytes(off - len(s.fileb))
                s.fileb[off:off + ln] = bytes(uc.mem_read(buf, ln))
            else:
                if off + ln > len(s.fileb): uc.reg_write(UC_X86_REG_EAX, 0); s._ret(); return
                uc.mem_write(buf, bytes(s.fileb[off:off + ln]))
            uc.reg_write(UC_X86_REG_EAX, 1); s._ret(); return
        # bypass the stock-saver hook in base class
        if addr == 0x5E1426: return
        Emu._code(s, uc, addr, size, _)
def run(ini, mode, label):
    e = SEmu(x, ini); e.w32(0x5d408c, mode)
    e.fn.clear(); e.hooks['save_result'] = 1
    e.call(0x5E1426, eax=int(sys.argv[3]) if len(sys.argv) > 3 else 0, max_ins=3000000)
    r = e.reg(UC_X86_REG_EAX); print(label, 'mode', mode, 'ret', r, 'len', len(e.fileb) if e.fileb is not None else None)
    return e
if __name__ == '__main__':
    j = open(sys.argv[2],'rb').read() if sys.argv[2] != 'none' else None
    for m in (0, 2, 3, 5): run(j, m, sys.argv[2])

def trace(ini, mode, eax):
    e = SEmu(x, ini); e.w32(0x5d408c, mode)
    seen = []
    from unicorn import UC_HOOK_CODE
    def h(uc, addr, size, _):
        if addr in (0x5e1490, 0x5e1dce, 0x5e14e7, 0x5e1506, 0x5e1560, 0x5e1b75, 0x5e15b3, 0x5e16ce) or 0x5e2100 <= addr <= 0x5e2140: seen.append(hex(addr))
    e.uc.hook_add(UC_HOOK_CODE, h)
    e.call(0x5E1426, eax=eax, max_ins=3000000)
    print(mode, eax, 'ret', e.reg(UC_X86_REG_EAX), 'len', len(e.fileb) if e.fileb is not None else None, seen[:20])
    return e
