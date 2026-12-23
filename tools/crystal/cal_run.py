exec(open('/tmp/w/test_ammo.py').read().replace("if __name__ == '__main__':","if 0:"))
from unicorn.x86_const import *
import struct, sys
def run(W=1280, H=720, cal='/tmp/w/cal.pkl'):
    m = A(W, H); u = m.u
    state(m, cal)
    spr = m.alloc(64); ras = m.alloc(64); m.w32(spr, ras); m.w32(0x518670, spr)
    ebp = STACK - 0x2000; sp = ebp - 0x600
    log = []
    def at(uc, a, sz, d):
        esp = uc.reg_read(UC_X86_REG_ESP)
        log.append((a, uc.reg_read(UC_X86_REG_EDX), uc.reg_read(UC_X86_REG_ECX), uc.reg_read(UC_X86_REG_EAX), [m.rf(esp + 4 + 4*i) for i in range(6)], len(m.quads)))
    for a in (0x5e0f6b, 0x5dbc31, 0x5dbc43): u.hook_add(UC_HOOK_CODE, at, begin=a, end=a)
    global frame; frame = []
    u.hook_add(UC_HOOK_CODE, lambda uc, *x: frame.append(uc.reg_read(UC_X86_REG_EBP)), begin=0x5e49d8, end=0x5e49d8)
    sub = m.alloc(64); ctx = m.alloc(64)
    u.mem_write(sub, b'\0'*64); u.mem_write(ctx, struct.pack('<4I', sub, 0, 0x5d6116, 0x5d65e5))
    ret = m.alloc(16)
    m.w32(sp, ret); m.w32(sp + 4, ctx)
    m.glyphs = []
    def flush(uc, a, sz, d):
        n = m.r32(uc.reg_read(UC_X86_REG_EBP) + 8)
        m.glyphs.append([[struct.unpack('<ffffIff', uc.mem_read(0x5d44e8 + i*0x90 + k*0x24, 0x1c)) for k in range(4)] for i in range(n)])
    u.hook_add(UC_HOOK_CODE, flush, begin=0x5e0f39, end=0x5e0f39)
    u.hook_add(UC_HOOK_CODE, lambda uc, *x: uc.reg_write(UC_X86_REG_ESI, 1), begin=0x5e4a9e, end=0x5e4a9e)
    def uv(uc, a, sz, d):
        m.uvs.append([[struct.unpack('<ff', uc.mem_read(0x5d44fc + i*0x90 + k*0x24, 8)) for k in range(4)] for i in range(uc.mem_read(uc.reg_read(UC_X86_REG_EBP) + 8, 1)[0])])
    m.uvs = []
    u.hook_add(UC_HOOK_CODE, lambda uc, *x: uc.mem_write(sub + 0xc, b'\0' * 12), begin=0x5e0f6b, end=0x5e0f6b)
    u.hook_add(UC_HOOK_CODE, uv, begin=0x5e0f06, end=0x5e0f06)
    for a in (0x5d6116,):
        u.hook_add(UC_HOOK_CODE, lambda uc, *x: m.ret(1), begin=a, end=a)
    u.reg_write(UC_X86_REG_ESP, sp)
    try: u.emu_start(0x5e3dca, ret, count=30_000_000)
    except Exception as e: print('err', e, hex(u.reg_read(UC_X86_REG_EIP)))
    print('end eip', hex(u.reg_read(UC_X86_REG_EIP)))
    return m, log
if __name__ == '__main__':
    m, log = run()
    i = [k for k, l in enumerate(log) if l[0] == 0x5e0f6b]
    print('textured calls', len(i), 'flushes', len(m.uvs))
    for k in i:
        print('text', hex(log[k][1]), [round(v, 1) for v in log[k][4]])
        for l in log[k+1:k+7]:
            if l[0] == 0x5dbc43: print('   quad', [round(v, 2) for v in l[4][:4]])
    for g in m.uvs[-1:]:
        for q in g: print('   uv', [(round(u_*512, 1), round(v_*512, 1)) for u_, v_ in q])
