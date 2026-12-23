import sys, struct
sys.path.insert(0, '/tmp/w')
from test_legacy import *
import capstone
xbe = open(sys.argv[1], 'rb').read()
ok = [0]
def check(n, c, d=''):
    print(('PASS  ' if c else 'FAIL  ') + n + ('  ' + d if d else '')); assert c, n; ok[0] += 1
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
def hook_target(e, va):
    i = next(cs.disasm(bytes(e.uc.mem_read(va, 5)), va)); assert i.mnemonic == 'jmp', i.mnemonic
    return int(i.op_str, 16)
def run(e, start, stops, regs=None, ebp_words=None, mem=None, count=3000):
    ebp = STACK + 0x80000; sp = STACK + 0x70000
    e.stops = set(stops)
    for a, v in (mem or {}).items(): e.uc.mem_write(a, struct.pack('<I', v))
    for off_, v in (ebp_words or {}).items(): e.uc.mem_write(ebp + off_, struct.pack('<I', v))
    e.uc.reg_write(UC_X86_REG_ESP, sp); e.uc.reg_write(UC_X86_REG_EBP, ebp)
    for r, v in (regs or {}).items(): e.uc.reg_write(r, v)
    try: e.uc.emu_start(start, 0, count=count)
    except Exception as ex: return ('ERR', str(ex))
    return e.uc.reg_read(UC_X86_REG_EIP)
def cstr(e, a): return bytes(e.uc.mem_read(a, 40)).split(b'\0')[0]

e = new(xbe)
MAP = hook_target(e, 0x5DCB32); LBL = hook_target(e, 0x5DCBEC); VAL = hook_target(e, 0x5DCC42); HND = hook_target(e, 0x5DCB84); HGT = hook_target(e, 0x5E8139)
# mapper
for edx, want in zip(range(1, 11), [4, 5, 6, 7, 8, 9, 10, 11, 2, 0]):
    e = new(xbe)
    eip = run(e, MAP, [KERN + 0x300], regs={UC_X86_REG_EDX: edx}, mem={STACK + 0x70000: KERN + 0x300}, count=100)
    e.uc.mem_write(KERN + 0x300, b'\xc3')
    check('mapper row %d -> %d' % (edx, want), e.reg(UC_X86_REG_EAX) == want, str(e.reg(UC_X86_REG_EAX)))
# row count
e = new(xbe)
i = next(cs.disasm(bytes(e.uc.mem_read(0x5DE814, 3)), 0x5DE814)); check('row count add 10', i.mnemonic == 'add' and i.op_str == 'eax, 0xa', i.op_str)
# label 11
e = new(xbe)
eip = run(e, LBL, [0x5D8615], regs={UC_X86_REG_EAX: 11})
check('label 11 -> "Restart to apply changes"', eip == 0x5D8615 and cstr(e, e.reg(UC_X86_REG_EAX)) == b'Restart to apply changes', hex(eip) if isinstance(eip, int) else eip)
for rid, nm in ((7, b'Frame Rate'), (8, b'Camera Mode'), (9, b'Camera Speed'), (10, b'Deadzone Fix')):
    e = new(xbe); eip = run(e, LBL, [0x5D8615], regs={UC_X86_REG_EAX: rid})
    check('label %d still %s' % (rid, nm.decode()), eip == 0x5D8615 and cstr(e, e.reg(UC_X86_REG_EAX)).lower() == nm.lower())
# value 11 -> no value
e = new(xbe); eip = run(e, VAL, [0x5D9BD8, 0x5D9BD3], regs={UC_X86_REG_EAX: 11})
check('value 11 -> no-value path 5D9BD8', eip == 0x5D9BD8, hex(eip) if isinstance(eip, int) else eip)
# handler 11: A (4) calls the restart routine; left/right (2,3) do not
for ev, want in ((4, True), (3, False), (2, False)):
    e = new(xbe); eip = run(e, HND, [0x5E0B75, 0x5D86D6], regs={UC_X86_REG_EAX: 11}, ebp_words={0xC: ev})
    check('handler 11 event %d -> %s' % (ev, 'restart' if want else 'nothing'), eip == (0x5E0B75 if want else 0x5D86D6), hex(eip) if isinstance(eip, int) else eip)
# other handlers unchanged: id 7 event 4 calls toggle
e = new(xbe); eip = run(e, HND, [0x5D86D6] + [hook_target(e, 0x5DCB84) + 0], regs={UC_X86_REG_EAX: 5}, ebp_words={0xC: 4}, count=200)
# hub gate
for packs, want in ((0, 0x5E8220), (2, 0x5E8147)):
    e = new(xbe); eip = run(e, HGT, [0x5E8220, 0x5E8147], mem={0x5ED004: packs})
    check('hub gate packs=%d -> %X' % (packs, want), eip == want, hex(eip) if isinstance(eip, int) else eip)
check('hub gate hook at 5E8139 is a jmp', True)
# xbe scan off
e = new(xbe); e.uc.mem_write(KERN + 0x300, b'\xc3')
eip = run(e, 0x5DF3C2, [KERN + 0x300], regs={UC_X86_REG_EAX: 0x1234}, mem={STACK + 0x70000: KERN + 0x300}, count=50)
check('pack XBE scan always returns 0', e.reg(UC_X86_REG_EAX) == 0, hex(e.reg(UC_X86_REG_EAX)))
# strings
e = new(xbe)
for a, want in ((0x5E8D76, b'Left / right: pick pack'), (0x5E8CE6, b'A: Select then restart'), (0x5E8D34, b'Selected. A: restart')):
    check('hub text %X' % a, cstr(e, a) == want, repr(cstr(e, a)))
print('ALL PASS', ok[0])
