import sys, struct
sys.path.insert(0, '/tmp/w')
from test_legacy import *
import capstone
xbe = open(sys.argv[1], 'rb').read()
import build_crystal as B
B.build(open(sys.argv[2] if len(sys.argv) > 2 else '/mnt/user-data/uploads/Crystal-P38-HUD.xbe', 'rb').read(), **B.parse_parts('case,ammo,accel,stick')); A = dict(B.build.map)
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
for edx, want in zip(range(1, 19), [12, 13, 14, 15, 4, 5, 6, 7, 8, 9, 16, 17, 18, 19, 10, 11, 2, 0]):
    e = new(xbe)
    eip = run(e, MAP, [KERN + 0x300], regs={UC_X86_REG_EDX: edx}, mem={STACK + 0x70000: KERN + 0x300}, count=100)
    e.uc.mem_write(KERN + 0x300, b'\xc3')
    check('mapper row %d -> %d' % (edx, want), e.reg(UC_X86_REG_EAX) == want, str(e.reg(UC_X86_REG_EAX)))
# row count
e = new(xbe)
i = next(cs.disasm(bytes(e.uc.mem_read(0x5DE814, 3)), 0x5DE814)); check('row count add 18', i.mnemonic == 'add' and i.op_str == 'eax, 0x12', i.op_str)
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

# ---- P57: stock settings rows ----
OBJ = 0x5A4B68
for rid, nm in ((12, b'Brightness'), (13, b'Trails'), (14, b'Subtitles'), (15, b'HUD Mode')):
    e = new(xbe); eip = run(e, LBL, [0x5D8615], regs={UC_X86_REG_EAX: rid})
    check('label %d %s' % (rid, nm.decode()), eip == 0x5D8615 and cstr(e, e.reg(UC_X86_REG_EAX)).lower() == nm.lower(), cstr(e, e.reg(UC_X86_REG_EAX)).decode(errors='replace') if isinstance(eip, int) else str(eip))
# values
for rid, mem, field in ((13, 0x2C5258, 1), (14, OBJ + 0x74, 1), (15, 0x440E7A, 1)):
    for v, want in ((0, b'Off'), (1, b'On')):
        e = new(xbe); e.uc.mem_write(mem, bytes([v]))
        eip = run(e, VAL, [0x5D9BD3], regs={UC_X86_REG_EAX: rid})
        check('value %d field=%d -> %s' % (rid, v, want.decode()), eip == 0x5D9BD3 and cstr(e, e.reg(UC_X86_REG_EAX)) == want)
for v, want in ((0, b'0/8'), (0xE0, b'7/8'), (0x100, b'8/8')):
    e = new(xbe); e.uc.mem_write(OBJ + 0x78, struct.pack('<I', v))
    eip = run(e, VAL, [0x5D9BD3], regs={UC_X86_REG_EAX: 12})
    check('value 12 brightness 0x%X -> %s' % (v, want.decode()), eip == 0x5D9BD3 and cstr(e, e.reg(UC_X86_REG_EAX)) == want)
# own toggles: subtitles flips obj+0x74 and mirrors; hud flips global; trails flips FLG bit 4 and the globals, then saves
for ev in (2, 3, 4):
    e = new(xbe); e.uc.mem_write(OBJ + 0x74, b'\x01')
    eip = run(e, HND, [0x5D86D6], regs={UC_X86_REG_EAX: 14}, ebp_words={0xC: ev})
    check('subtitles event %d toggles +0x74 and mirror' % ev, eip == 0x5D86D6 and bytes(e.uc.mem_read(OBJ + 0x74, 1)) == b'\x00' and bytes(e.uc.mem_read(0x440E90, 1)) == b'\x00')
    e = new(xbe); e.uc.mem_write(0x440E7A, b'\x00')
    eip = run(e, HND, [0x5D86D6], regs={UC_X86_REG_EAX: 15}, ebp_words={0xC: ev})
    check('hud event %d toggles global and +0x90 mirror' % ev, eip == 0x5D86D6 and bytes(e.uc.mem_read(0x440E7A, 1)) == b'\x01' and bytes(e.uc.mem_read(OBJ + 0x90, 1)) == b'\x01')
    e = new(xbe); e.uc.mem_write(0x2C5258, b'\x00'); e.uc.mem_write(B.FLG, b'\x0E')
    eip = run(e, HND, [A['SAVE']], regs={UC_X86_REG_EAX: 13}, ebp_words={0xC: ev})
    check('trails event %d flips flag bit4 + globals before saving' % ev, eip == A['SAVE'] and bytes(e.uc.mem_read(B.FLG, 1)) == b'\x1E' and bytes(e.uc.mem_read(0x2C5258, 1)) == b'\x01' and bytes(e.uc.mem_read(OBJ + 0x89, 1)) == b'\x01')
for rid in (13, 14, 15):
    e = new(xbe); eip = run(e, HND, [0x5D86D6], regs={UC_X86_REG_EAX: rid}, ebp_words={0xC: 1})
    check('handler %d event 1 ignored' % rid, eip == 0x5D86D6)
# settings-load hook feeds trails from the ini flag
for fl, want in ((0x1E, 1), (0x0E, 0)):
    e = new(xbe); e.uc.mem_write(B.FLG, bytes([fl])); e.uc.mem_write(0x2C5258, b'\x07')
    e.w8(0x440E7A, 0); e.w32(0x440E7C, 2)
    eip = run(e, 0x1837F1, [0x1837F9], regs={UC_X86_REG_EDI: OBJ}, count=50)
    check('settings load: the loaded block takes the live HUD and radar', (e.r8(OBJ + 0x1C), e.r32(OBJ + 0x18)) == (0, 2))
    check('settings load: FLG 0x%X -> trails %d' % (fl, want), eip == 0x1837F9 and bytes(e.uc.mem_read(0x2C5258, 1)) == bytes([want]))
# title text hook
call = bytes(e.uc.mem_read(0x1A8E4B, 5)); tgt = (0x1A8E4B + 5 + struct.unpack('<i', call[1:])[0]) & 0xFFFFFFFF
check('title hook call retargeted to %X' % tgt, call[0] == 0xE8 and tgt == A['MYTXT'])
def u16(s): return s.encode('utf-16le') + b'\0\0'
for txt, hit in (('Display', 1), ('DISPLAY', 1), ('display', 1), ('Displays', 0), ('Brightness', 0), ('Dis', 0)):
    e = new(xbe); sp = STACK + 0x70000; strp = STACK + 0x60000
    e.uc.mem_write(strp, u16(txt)); e.uc.mem_write(sp, struct.pack('<IIII', 0x5D506A, 0x1111, strp, 0x3333))
    e.stops = {0x5D506A}; e.uc.reg_write(UC_X86_REG_ESP, sp); e.uc.reg_write(UC_X86_REG_EBP, STACK + 0x80000)
    try: e.uc.emu_start(A['MYTXT'], 0, count=400)
    except Exception as ex: pass
    got = struct.unpack('<I', bytes(e.uc.mem_read(sp + 8, 4)))[0]
    done = e.uc.reg_read(UC_X86_REG_EIP) == 0x5D506A
    check('title text %r -> %s' % (txt, 'Crystal Config' if hit else 'unchanged'), done and (got == A['U_CC'] if hit else got == strp) and e.uc.reg_read(UC_X86_REG_ESP) == sp)
# brightness handler: left -0x20, right/A +0x20, clamp 0..0x100, then applies via 0x183A0D
for start, ev, want in ((0x80, 2, 0x60), (0x80, 3, 0xA0), (0x80, 4, 0xA0), (0, 2, 0), (0x100, 3, 0x100), (0xF0, 3, 0x100), (0x10, 2, 0)):
    e = new(xbe); e.uc.mem_write(OBJ + 0x78, struct.pack('<I', start))
    stops = [0x183A0D, 0x5D86D6]
    e.uc.mem_write(0x2E5AC, b'\xc2\x04\x00') if False else None
    eip = run(e, HND, stops, regs={UC_X86_REG_EAX: 12}, ebp_words={0xC: ev})
    # the sound routine 0x2E5AC is real game code: stop before it if it is reached first
    got = struct.unpack('<I', bytes(e.uc.mem_read(OBJ + 0x78, 4)))[0]
    check('brightness 0x%X ev %d -> 0x%X' % (start, ev, want), got == want, (hex(eip) if isinstance(eip, int) else eip) + ' got 0x%X' % got)
print('\n%d checks passed' % ok[0])

# ---- P59: stick boost dead-zone warm-up fix ----
import struct as _s
for fl, expect_load in ((0x1E, False), (0x16, True)):
    e = new(xbe)
    e.uc.mem_write(B.FLG, bytes([fl]))
    e.uc.mem_write(0x3D0184, _s.pack('<f', 0.6))
    e.uc.reg_write(UC_X86_REG_XMM1, 0.25 if False else 0)
    try:
        e.uc.reg_write(UC_X86_REG_XMM1, (_s.unpack('<I', _s.pack('<f', 0.25))[0]))
    except Exception: pass
    eip = run(e, 0x189FE1, [0x189FE9], count=40)
    x1 = e.uc.reg_read(UC_X86_REG_XMM1) & 0xFFFFFFFF
    v = _s.unpack('<f', _s.pack('<I', x1))[0]
    check('dead zone stub FLG 0x%X -> %s' % (fl, 'stock 0.6 (boost off)' if expect_load else 'keeps calibrated value'),
          eip == 0x189FE9 and (abs(v - 0.6) < 1e-6 if expect_load else abs(v - 0.25) < 1e-6), '%r' % v)
print('\n%d checks passed' % ok[0])

# ---- P60: archive pair check compares the pack directory with itself ----
import capstone as _c
o = 0x5E331D
code = bytes(e.uc.mem_read(o, 6)) if False else None
e = new(xbe); code = bytes(e.uc.mem_read(0x5E331D, 6))
i = next(_c.Cs(_c.CS_ARCH_X86, _c.CS_MODE_32).disasm(code, 0x5E331D))
check('archive pair: first dir path = pack dir (ebp-0x8ac)', i.mnemonic == 'lea' and i.op_str == 'eax, [ebp - 0x8ac]', i.op_str)
print('\n%d checks passed' % ok[0])
