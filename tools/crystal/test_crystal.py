#!/usr/bin/env python3
"""Emulation tests for the P45 INI options block. Usage: test_crystal.py <P38.xbe> [parts]"""
import os
import sys, struct, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_crystal as B
from test_p39_fps import Emu, STACK, KERN, BASE
from unicorn.x86_const import *

P38 = open(sys.argv[1], 'rb').read()
parts = sys.argv[2] if len(sys.argv) > 2 else 'case,ammo,accel,stick'
X = B.build(P38, **B.parse_parts(parts)); A = dict(B.build.map)
FLG, SPDB = B.FLG, B.SPDB
_tp = A['TPL'] - 0x2E7000
LEN = X[_tp:_tp + 900].index(b'DeadzoneFix=1\r\n') + 15
TPL = bytes(X[_tp:_tp + LEN])
def mk(fps, cam, spd, stk):
    s = TPL.replace(b'Fps60=0', b'Fps60=%d' % fps).replace(b'ModernCamera=0', b'ModernCamera=%d' % cam)
    s = s.replace(b'Trails=1', b'Trails=0')
    s = s.replace(b'CameraSpeed=100', b'CameraSpeed=' + spd).replace(b'DeadzoneFix=1', b'DeadzoneFix=%d' % stk)
    return s
print('block len', LEN)
def _raw(va): return va - 0x5D4000 + 0x2ED000
_ends = [struct.unpack('<I', X[_raw(0x5EA084 + 4*i):_raw(0x5EA084 + 4*i) + 4])[0] for i in range(8)]
_ptrs = [struct.unpack('<I', X[_raw(0x5EA0C0 + 4*i):_raw(0x5EA0C0 + 4*i) + 4])[0] for i in range(8)]
SECS = [bytes(X[_raw(p):_raw(p) + (_ends[i] - (_ends[i-1] if i else 0))]) for i, p in enumerate(_ptrs)]
STOCK = b''.join(SECS) + b'[Launch]\r\nMod=' + b' ' * 42 + b'\r\n'; assert len(STOCK) == 0x1FAA
n = [0]
def check(name, c, det=''):
    print(('PASS  ' if c else 'FAIL  ') + name + ('  ' + det if det else '')); assert c, name; n[0] += 1

from test_p39_fps import KERN as _K
class WEmu(Emu):
    """Emu with a writable fake file: helper at 0x5DECDB honours offset + write flag."""
    def __init__(s, xbe, ini):
        s.fileb = bytearray(ini) if ini is not None else None
        super().__init__(xbe, ini)
        s.writes = 0
    def _code(s, uc, addr, size, x):
        if addr == _K + 0x100:
            esp = s.reg(UC_X86_REG_ESP); disp = s.r32(esp + 4 + 28); iosb = s.r32(esp + 4 + 12)
            info = 1
            if s.fileb is None:
                if disp != 3: uc.reg_write(UC_X86_REG_EAX, 0xC0000034); s._ret(0x24); return
                s.fileb = bytearray(); info = 2; s.created = True
            s.w32(s.r32(esp + 4), 0x1234); s.w32(iosb, 0); s.w32(iosb + 4, info)
            uc.reg_write(UC_X86_REG_EAX, 0); s._ret(0x24); return
        if addr == 0x5DECDB:
            esp = s.reg(UC_X86_REG_ESP); ln, wr = s.r32(esp + 4), s.r32(esp + 8)
            off = s.reg(UC_X86_REG_ECX); buf = s.reg(UC_X86_REG_EDX)
            ok = 1
            if wr:
                if s.hooks.get('wfail'): ok = 0
                else:
                    if len(s.fileb) < off: s.fileb += bytes(off - len(s.fileb))
                    s.fileb[off:off + ln] = bytes(uc.mem_read(buf, ln)); s.writes += 1
            else:
                if s.fileb is None or off + ln > len(s.fileb): ok = 0
                else: uc.mem_write(buf, bytes(s.fileb[off:off + ln]))
            uc.reg_write(UC_X86_REG_EAX, ok); s._ret(); return
        super()._code(uc, addr, size, x)

def fresh(ini):
    e = WEmu(X, ini if ini is None else bytes(ini)); e.w8(FLG, 0xEE); e.w8(SPDB, 0xEE); return e

# T1 loader defaults when file missing / stock-size / garbage
for label, ini in (('missing', None), ('stock body only', STOCK), ('garbage', STOCK + b'X' * LEN), ('junk lines', STOCK + b'Fps60\r\nfoo=1\r\n;Fps60=1\r\n')):
    e = fresh(ini); e.call(A['LOADOPT'])
    check('load %s -> defaults' % label, (e.r8(FLG), e.r8(SPDB)) == (0x1E, 10), str((e.r8(FLG), e.r8(SPDB))))
# T2 parse (full template, then per-line robustness)
blk = mk(1, 1, b'270', 0); blk2 = mk(0, 0, b'030', 1)
e = fresh(STOCK + blk); e.call(A['LOADOPT'])
check('parse 1/1/270/0', (e.r8(FLG), e.r8(SPDB)) == (6, 27), str((e.r8(FLG), e.r8(SPDB))))
e = fresh(STOCK + mk(0, 0, b'030', 1)); e.call(A['LOADOPT']); check('parse 0/0/030/1', (e.r8(FLG), e.r8(SPDB)) == (8, 3))
# one bad line must not scrap the others
for bad, want in ((b'CameraSpeed=280', (6, 10)), (b'CameraSpeed=020', (6, 10)), (b'CameraSpeed=abc', (6, 10)),
                  (b'Fps60=2', (4, 27)), (b'Fps60=', (4, 27)), (b'ModernCamera=x', (2, 27)), (b'DeadzoneFix=9', (6 | 0, 27))):
    k = bad.split(b'=')[0]
    base = mk(1, 1, b'270', 0)
    import re as _re
    b3 = _re.sub(k + rb'=\S*', bad.replace(b'\\', b''), base, count=1)
    e = fresh(STOCK + b3); e.call(A['LOADOPT'])
    exp = list(want)
    if k == b'DeadzoneFix': exp[0] = 6 | 8      # bad stick value keeps its default (on)
    if k == b'Fps60': exp[0] = want[0] | 8 if False else want[0]
    got = (e.r8(FLG), e.r8(SPDB))
    # compute expectation from scratch: defaults 8/10, good keys applied
    fl, sp = 0x0E, 10
    for kk, val in ((b'Fps60', 1), (b'ModernCamera', 1), (b'DeadzoneFix', 0)):
        if kk == k: continue
        bit = {b'Fps60': 2, b'ModernCamera': 4, b'DeadzoneFix': 8}[kk]; fl = (fl & ~bit) | (bit if val else 0)
    if k != b'CameraSpeed': sp = 27
    check('bad line %s keeps the rest' % bad.decode(), got == (fl, sp), '%s vs %s' % (got, (fl, sp)))
# edited by hand: no comments, different order, spaces, shorter file, extra junk, CRLF/LF mix
hand = b'DeadzoneFix=0\nFps60= 1\nCameraSpeed=50\r\nModernCamera=1\n'
e = fresh(STOCK + hand); e.call(A['LOADOPT']); check('hand-edited file (no comments, any order)', (e.r8(FLG), e.r8(SPDB)) == (0x16, 5), str((e.r8(FLG), e.r8(SPDB))))
e = fresh(STOCK + b'[Crystal]\nFps60=1\nFps60=0\n'); e.call(A['LOADOPT']); check('first occurrence wins', e.r8(FLG) == 0x1E)
e = fresh(STOCK + b'Fps60=1'); e.call(A['LOADOPT']); check('no trailing newline', e.r8(FLG) == 0x1E)
e = fresh(STOCK + b'Fps60=10\n'); e.call(A['LOADOPT']); check('two-digit bool rejected', e.r8(FLG) == 0x1E)
e = fresh(STOCK + b'CameraSpeed=105\n'); e.call(A['LOADOPT']); check('speed 105 rounds down to 1.0x', e.r8(SPDB) == 10)
# T3 toggles save + persist
e = fresh(STOCK); e.call(A['LOADOPT']); e.fileb = bytearray(STOCK); e.w8(FLG, 8)
for fn, bit, key in (('TOG2', 2, b'Fps60=1'), ('TOG4', 4, b'ModernCamera=1')):
    e.call(A[fn]); check(fn + ' flips bit', e.r8(FLG) & bit, hex(e.r8(FLG)))
    check(fn + ' written to INI', key in bytes(e.fileb))
check('stock body untouched', bytes(e.fileb[:0x1FAA]) == STOCK)
check('file len = stock + block', len(e.fileb) == 0x1FAA + LEN, str(len(e.fileb)))
e.call(A['TOG8']); check('TOG8 off', not e.r8(FLG) & 8 and b'DeadzoneFix=0' in bytes(e.fileb))
f2 = bytes(e.fileb); e2 = fresh(f2); e2.call(A['LOADOPT']); check('reload matches', e2.r8(FLG) == e.r8(FLG), hex(e2.r8(FLG)))
# T3b missing file: first toggle creates INI = stock template + block
e = fresh(None); e.call(A['LOADOPT']); e.w8(FLG, 8); e.call(A['TOG2'])
check('missing INI: toggle creates it', e.fileb is not None and e.r8(FLG) & 2 and e.r32(0x5D4FF4) == 1)
check('created file = stock sections + block', bytes(e.fileb[:0x1FAA]) == STOCK and bytes(e.fileb[0x1FAA:0x1FAA + 11]) == b'[Crystal]\r\n' and len(e.fileb) == 0x1FAA + LEN and b'Fps60=1' in bytes(e.fileb))
# T4 failed write reverts
e = fresh(STOCK); e.call(A['LOADOPT']); e.hooks['wfail'] = 1; f0 = e.r8(FLG); e.call(A['TOG2'])
check('failed save reverts flag', e.r8(FLG) == f0 and e.r32(0x5D4FF4) == 0)
# T5 speed cycle
e = fresh(STOCK); e.call(A['LOADOPT']); e.fileb = bytearray(STOCK)
e.w8(SPDB, 27); e.call(A['SPD'], args=(3,)); check('speed wraps up 27->3', e.r8(SPDB) == 3)
e.call(A['SPD'], args=(2,)); check('speed wraps down 3->27', e.r8(SPDB) == 27)
e.call(A['SPD'], args=(2,)); check('speed 27->26', e.r8(SPDB) == 26 and b'CameraSpeed=260' in bytes(e.fileb))
for v, s in ((10, b'1.0x'), (3, b'0.3x'), (27, b'2.7x')):
    e.w8(SPDB, v); e.call(A['SPDSTR']); a = e.reg(UC_X86_REG_EAX)
    check('SPDSTR %d' % v, bytes(e.uc.mem_read(a, 5)) == s + b'\0')
# T6 mapper / row count / label / value / handler dispatch
for r, want in enumerate([12, 13, 14, 15, 4, 5, 6, 7, 8, 9, 16, 17, 10, 11, 2]):
    e = fresh(STOCK); e.w32(STACK + 0x1000, 1); e.w32(STACK + 0x1010, 0)
    e.call(0x5DCB12, eax=STACK + 0x1000, edx=r + 1)
    check('mapper row %d -> %d' % (r + 1, want), e.reg(UC_X86_REG_EAX) == want, str(e.reg(UC_X86_REG_EAX)))
def cstr(e, a): return bytes(e.uc.mem_read(a, 24)).split(b'\0')[0]
for rid, nm in ((7, b'Frame Rate'), (8, b'Camera Mode'), (9, b'Camera Speed'), (10, b'Deadzone Fix')):
    p = A[{7: 'S_FPS', 8: 'S_CAM', 9: 'S_SPD', 10: 'S_STK'}[rid]]
    e = fresh(STOCK); check('label %d' % rid, cstr(e, p).lower() == nm.lower(), cstr(e, p).decode())
# value hook reachability: disassemble hook bytes
import capstone
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
for va, key in ((0x5DCB32, 'MAP'), (0x5DCBEC, 'LBL'), (0x5DCC42, 'VAL'), (0x5DCB84, 'HND'), (0x5DA8EE, 'BOOT')):
    o = va - 0x2E7000; ins = next(cs.disasm(X[o:o + 8], va))
    check('hook %06X -> %s' % (va, key), ins.mnemonic == 'jmp' and int(ins.op_str, 16) == A[key], ins.op_str)
# T7 boot stub: 60fps flag sets [ebp-0x24]
for flg, want in ((2, 0x80000001), (8, 0)):
    e = fresh(STOCK + (blk if flg == 2 else blk2)); e.w32(STACK + 0x80100 - 0x24 + 0, 0)
    e.stops = set(); sp = STACK + 0x80000; ebp = sp + 0x100
    e.w32(ebp - 0x24, 0)
    e.call(A['BOOT'], ebp=ebp, stop=0x175208)
    check('boot flg=%d -> [ebp-24]=%X' % (flg, want), e.r32(ebp - 0x24) == want, hex(e.r32(ebp - 0x24)))
# T8 integrity
so = struct.unpack_from('<I', X, 0x120)[0] - BASE; ns = struct.unpack_from('<I', X, 0x11C)[0]
good = 0
for i in range(ns):
    h = struct.unpack_from('<9I', X, so + i * 56)
    good += hashlib.sha1(struct.pack('<I', h[4]) + X[h[3]:h[3] + h[4]]).digest() == X[so + i * 56 + 36:so + i * 56 + 56]
check('section digests %d/%d' % (good, ns), good == ns)
# partial / customised stock file
user = bytearray(STOCK); user[0x1F3 + 20] = ord('+'); user[0x2D] = ord('1')
e = fresh(bytes(user)); e.call(A['LOADOPT']); e.call(A['TOG2'])
check('customised stock body is never rewritten', bytes(e.fileb[:0x1FAA]) == bytes(user))
e = fresh(STOCK[:0x234]); e.call(A['LOADOPT']); e.call(A['TOG2'])
check('config-only file: missing stock sections filled, config kept', bytes(e.fileb[:0x1FAA]) == STOCK and len(e.fileb) == 0x1FAA + LEN)
# T-new Camera Follow / FOV: defaults, parse, bad values, menu steps, save
FOLB, FOVB = B.FOLB, B.FOVB
T2 = X[_tp:_tp + 900]; T2 = bytes(T2[:T2.index(b'DeadzoneFix=1\r\n') + 15])
assert b'CameraFollow=06\r\n' in T2 and b'\nFov=70\r\n' in T2
e = fresh(STOCK); e.call(A['LOADOPT']); check('defaults follow 6 / fov 70', (e.r8(FOLB), e.r8(FOVB)) == (6, 70))
e = fresh(STOCK + T2.replace(b'CameraFollow=06', b'CameraFollow=07').replace(b'\nFov=70', b'\nFov=85')); e.call(A['LOADOPT'])
check('parse follow 7 / fov 85', (e.r8(FOLB), e.r8(FOVB)) == (7, 85), str((e.r8(FOLB), e.r8(FOVB))))
for a_, b_ in ((b'CameraFollow=00', b'\nFov=69'), (b'CameraFollow=11', b'\nFov=91'), (b'CameraFollow=ab', b'\nFov=xx')):
    e = fresh(STOCK + T2.replace(b'CameraFollow=06', a_).replace(b'\nFov=70', b_).replace(b'Fps60=0', b'Fps60=1')); e.call(A['LOADOPT'])
    check('bad %s ignored, rest still loads' % a_.decode(), (e.r8(FOLB), e.r8(FOVB)) == (6, 70) and e.r8(FLG) & 2 == 2)
def stepv(fn, byte, key, start, arg):
    e = fresh(STOCK); e.call(A['LOADOPT']); e.fileb = bytearray(STOCK); e.w8(byte, start); e.call(A[fn], args=(arg,)); return e.r8(byte), bytes(e.fileb)
for fn, byte, start, arg, want, line in (('FOLSTEP', FOLB, 4, 3, 5, b'CameraFollow=05'), ('FOLSTEP', FOLB, 10, 4, 1, b'CameraFollow=01'), ('FOLSTEP', FOLB, 1, 2, 10, b'CameraFollow=10'),
                                         ('FOVSTEP', FOVB, 70, 3, 75, b'\nFov=75'), ('FOVSTEP', FOVB, 90, 3, 70, b'\nFov=70'), ('FOVSTEP', FOVB, 70, 2, 90, b'\nFov=90'), ('FOVSTEP', FOVB, 85, 2, 80, b'\nFov=80')):
    v, f = stepv(fn, byte, line, start, arg); check('%s %d %s -> %d and saved' % (fn, start, 'left' if arg == 2 else 'right', want), v == want and line + b'\r\n' in f, str(v))
print('ALL PASS', n[0])
