#!/usr/bin/env python3
"""Emulation tests for the P39 60 FPS patches (runs the real patched x86 code).
Usage: test_p39_fps.py <P38.xbe> <P39.xbe>
Kernel I/O (NtCreateFile/NtClose and the 0x5DECDB read helper) is faked with an
in-memory CrystalHD.ini; everything else executes unmodified from the XBE.
"""
import struct, sys
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UcError
from unicorn.x86_const import *

BASE = 0x10000
STACK, KERN = 0x02000000, 0x03000000
RES, STATUS = 0x5D4017, 0x5D4FF4
S_NAME, S_30, S_60 = 0x5EC470, 0x5EC47B, 0x5EC482
HDR = b'[Config]\r\nMenu=1\r\nCutsceneBars=0\r\nResolution=%s\r\n'
LEGACY = b'[Cinema]\r\nCutsceneBars=0\r\nResolution=%s\r\n; Mode\r\n'


class Emu:
    def __init__(self, xbe, ini=None):
        self.uc = uc = Uc(UC_ARCH_X86, UC_MODE_32)
        n = struct.unpack('<I', xbe[0x11C:0x120])[0]
        so = struct.unpack('<I', xbe[0x120:0x124])[0] - BASE
        img = struct.unpack('<I', xbe[0x10C:0x110])[0]
        uc.mem_map(BASE, (img + 0xFFF) & ~0xFFF)
        for i in range(n):
            o = so + i * 56
            va, vs, ro, rs = struct.unpack('<IIII', xbe[o + 4:o + 20])
            uc.mem_write(va, xbe[ro:ro + rs])
        uc.mem_map(STACK, 0x100000)
        uc.mem_map(KERN, 0x1000)
        uc.mem_write(KERN, b'\xc3' * 0x1000)
        self.ini, self.calls, self.stops = ini, [], set()
        self.hooks = {}
        uc.mem_write(0x28DF68, struct.pack('<I', KERN + 0x100))  # NtCreateFile
        uc.mem_write(0x28DF6C, struct.pack('<I', KERN + 0x200))  # NtClose
        uc.hook_add(UC_HOOK_CODE, self._code)

    def r32(self, a): return struct.unpack('<I', self.uc.mem_read(a, 4))[0]
    def w32(self, a, v): self.uc.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF))
    def r8(self, a): return self.uc.mem_read(a, 1)[0]
    def w8(self, a, v): self.uc.mem_write(a, bytes([v]))
    def reg(self, r): return self.uc.reg_read(r)

    def _ret(self, pop=0):
        esp = self.reg(UC_X86_REG_ESP)
        self.uc.reg_write(UC_X86_REG_EIP, self.r32(esp))
        self.uc.reg_write(UC_X86_REG_ESP, esp + 4 + pop)

    def _code(self, uc, addr, size, _):
        if addr in self.stops:
            uc.emu_stop(); return
        if addr == 0x5E1426:                              # INI save: record id, succeed
            self.calls.append(self.reg(UC_X86_REG_EAX))
            uc.reg_write(UC_X86_REG_EAX, self.hooks.get('save_result', 1)); self._ret(); return
        if addr == KERN + 0x100:                          # NtCreateFile(9 args)
            if self.ini is None:
                uc.reg_write(UC_X86_REG_EAX, 0xC0000034)
            else:
                self.w32(self.r32(self.reg(UC_X86_REG_ESP) + 4), 0x1234)
                uc.reg_write(UC_X86_REG_EAX, 0)
            self._ret(0x24); return
        if addr == KERN + 0x200:                          # NtClose
            uc.reg_write(UC_X86_REG_EAX, 0); self._ret(4); return
        if addr == 0x5DECDB:                              # file read helper (cdecl)
            esp = self.reg(UC_X86_REG_ESP)
            ln, wr = self.r32(esp + 4), self.r32(esp + 8)
            if wr == 0:
                off = self.reg(UC_X86_REG_ECX)
                uc.mem_write(self.reg(UC_X86_REG_EDX), self.ini[off:off + ln].ljust(ln, b'\0'))
            uc.reg_write(UC_X86_REG_EAX, 1); self._ret(); return

    def call(self, addr, eax=0, ecx=0, edx=0, args=(), ebp=None, stop=None, max_ins=200000):
        uc = self.uc
        sp = STACK + 0x80000
        for a in reversed(args):
            sp -= 4; self.w32(sp, a)
        sp -= 4; self.w32(sp, KERN + 0x300)               # return sentinel
        self.stops = {KERN + 0x300} | ({stop} if isinstance(stop, int) else set(stop or ()))
        uc.mem_write(KERN + 0x300, b'\xc3')
        for r, v in ((UC_X86_REG_EAX, eax), (UC_X86_REG_ECX, ecx), (UC_X86_REG_EDX, edx),
                     (UC_X86_REG_ESP, sp), (UC_X86_REG_EBP, ebp if ebp is not None else sp + 0x100),
                     (UC_X86_REG_EBX, 0), (UC_X86_REG_ESI, 0), (UC_X86_REG_EDI, 0)):
            uc.reg_write(r, v)
        uc.emu_start(addr, 0, count=max_ins)
        return self.reg(UC_X86_REG_EIP)


def new(xbe, ini=None): return Emu(xbe, ini)


def main(p38_path, p39_path):
    p38, p39 = open(p38_path, 'rb').read(), open(p39_path, 'rb').read()
    ok = [0]

    def check(name, cond, detail=''):
        print(('PASS  ' if cond else 'FAIL  ') + name + (('  ' + detail) if detail else ''))
        assert cond, name
        ok[0] += 1

    # --- T1: row -> action mapper (via the original 0x5D8479 thunk target) ---
    for radar, want in ((0, [1, 4, 5, 6, 7, 2, 0]), (1, [1, 3, 4, 5, 6, 7, 2, 0])):
        e = new(p39); obj = STACK + 0x1000
        e.w32(obj, 1); e.w32(obj + 0x10, radar)
        got = [e.call(0x5DCB12, eax=obj, edx=r) and e.reg(UC_X86_REG_EAX) for r in range(len(want))]
        got = []
        for r in range(len(want)):
            e = new(p39); e.w32(obj, 1); e.w32(obj + 0x10, radar)
            e.call(0x5DCB12, eax=obj, edx=r); got.append(e.reg(UC_X86_REG_EAX))
        check('mapper radar=%d' % radar, got == want, str(got))
    # stock P38 mapper for reference
    e = new(p38); obj = STACK + 0x1000; e.w32(obj, 1); e.w32(obj + 0x10, 0)
    e.call(0x5DCB12, eax=obj, edx=4); check('P38 reference: row4 = Back(2)', e.reg(UC_X86_REG_EAX) == 2)

    # --- T2: row count ---
    for radar, want in ((0, 6), (1, 7)):
        e = new(p39); obj = STACK + 0x1000; e.w32(obj + 0x10, radar); e.w32(0x5ED020, 0)
        e.call(0x5DE802, edx=obj); check('row count radar=%d' % radar, e.reg(UC_X86_REG_EAX) == want)

    # --- T3: INI header validators ---
    def valid(xbe, buf, legacy=False):
        e = new(xbe); e.uc.mem_write(STACK + 0x2000, buf.ljust(0x40, b'\0'))
        if legacy:
            e.call(0x5DED7F, eax=STACK + 0x2000, edx=1)
        else:
            e.call(0x5DED31, eax=STACK + 0x2000)
        return e.reg(UC_X86_REG_EAX) & 0xFF
    for d, want38, want39 in ((b'0', 1, 1), (b'1', 1, 1), (b'2', 0, 1), (b'3', 0, 1), (b'4', 0, 0)):
        check('validator Resolution=%s' % d.decode(), valid(p38, HDR % d) == want38 and valid(p39, HDR % d) == want39)
        check('legacy validator Resolution=%s' % d.decode(),
              valid(p38, LEGACY % d, True) == want38 and valid(p39, LEGACY % d, True) == want39)
    check('validator rejects Menu=2', valid(p39, HDR.replace(b'Menu=1', b'Menu=2') % b'0') == 0)
    check('validator rejects CutsceneBars=3', valid(p39, HDR.replace(b'Bars=0', b'Bars=3') % b'0') == 0)
    check('validator accepts CutsceneBars=2', valid(p39, HDR.replace(b'Bars=0', b'Bars=2') % b'0') == 1)

    # --- T4: label / value-label stubs ---
    for rid, want, name in ((7, S_NAME, 'Frame Rate'), (6, 0x5DE787, 'Mod Hub'), (5, 0x5DCD22, 'Resolution'),
                            (4, 0x5DCCC1, 'Cutscene Bars')):
        e = new(p39); e.call(0x5DCBEC, eax=rid, stop=0x5D8615)
        check('label id %d = %s' % (rid, name), e.reg(UC_X86_REG_EAX) == want)
    for res, want in ((0, S_30), (1, S_30), (2, S_60), (3, S_60)):
        e = new(p39); e.w8(RES, res); e.call(0x5DCC42, eax=7, stop=0x5D9BD3)
        check('value Frame Rate, byte=%d' % res, e.reg(UC_X86_REG_EAX) == want)
    for res, want, nm in ((0, 0x5DCD2D, 'Auto 720p'), (2, 0x5DCD2D, 'Auto 720p (60 set)'),
                          (1, 0x5DCD3F, '480p'), (3, 0x5DCD3F, '480p (60 set)')):
        e = new(p39); e.w8(RES, res); e.w8(0x5D401F, 0x0A)   # HD-capable, 480p available
        e.call(0x5DCC42, eax=5, stop=0x5D9BD3)
        check('value Resolution, byte=%d -> %s' % (res, nm), e.reg(UC_X86_REG_EAX) == want,
              hex(e.reg(UC_X86_REG_EAX)))
    check('string table', bytes(new(p39).uc.mem_read(S_NAME, 25)) == b'Frame Rate\0' + b'30 FPS\0' + b'60 FPS\0')

    # --- T5: input handler + toggle + save ---
    for ev, toggles in ((2, 1), (3, 1), (4, 1), (5, 0)):
        e = new(p39); e.w8(RES, 0)
        frame = STACK + 0x90000; e.w32(frame + 0xC, ev)
        e.call(0x5DCB84, eax=7, ebp=frame, stop=0x5D86D6)
        check('handler event %d on Frame Rate' % ev,
              (e.r8(RES) == (2 if toggles else 0)) and (e.calls == ([3] if toggles else [])),
              'byte=%d saves=%s' % (e.r8(RES), e.calls))
    e = new(p39); e.w8(RES, 3); frame = STACK + 0x90000; e.w32(frame + 0xC, 3)
    e.call(0x5DCB84, eax=7, ebp=frame, stop=0x5D86D6)
    check('toggle 60->30 keeps Auto SD bit', e.r8(RES) == 1)
    e = new(p39); e.w8(RES, 1); e.hooks['save_result'] = 0; e.w32(frame + 0xC, 3)
    e.call(0x5DCB84, eax=7, ebp=frame, stop=0x5D86D6)
    check('failed save reverts toggle', e.r8(RES) == 1)
    e = new(p39); frame = STACK + 0x90000; e.w32(frame + 0xC, 4)
    e.call(0x5DCB84, eax=2, ebp=frame, stop=(0x5DE7F8, 0x5DCB93)); check('Back action still routed', e.reg(UC_X86_REG_EIP) == 0x5DE7F8)

    # --- T6: Resolution toggle only flips bit0 ---
    for res, want in ((0, 1), (1, 0), (2, 3), (3, 2)):
        e = new(p39); e.w8(RES, res); e.w8(0x5D401F, 0x02)
        e.call(0x5E395F)
        check('Resolution toggle byte %d -> %d' % (res, want), e.r8(RES) == want and e.calls == [3])
    e = new(p39); e.w8(RES, 2); e.w8(0x5D401F, 2); e.hooks['save_result'] = 0; e.call(0x5E395F)
    check('Resolution failed save reverts, keeps 60 bit', e.r8(RES) == 2)

    # --- T7: early INI peeks ---
    def peek60(xbe, ini, addr):
        e = new(xbe, ini); e.call(addr); return e.reg(UC_X86_REG_EAX)
    PEEK = 0x5EC680
    for dig, sd, fps in ((b'0', 0, 0), (b'1', 1, 0), (b'2', 0, 1), (b'3', 1, 1)):
        for fmt, nm in ((HDR, 'new'), (LEGACY, 'legacy')):
            ini = (fmt % dig).ljust(64, b'\0')
            e = new(p39, ini); e.call(0x5E385B, args=(0x0A,)); s = e.reg(UC_X86_REG_EAX)
            f = peek60(p39, ini, PEEK)
            check('peek %s Resolution=%s: SD=%d FPS=%d' % (nm, dig.decode(), sd, fps), s == sd and f == fps, '%d/%d' % (s, f))
    check('peek: missing file -> 30 FPS', peek60(p39, None, PEEK) == 0)
    check('peek: corrupt header -> 30 FPS', peek60(p39, b'garbage' * 10, PEEK) == 0)
    e = new(p39, (HDR % b'2').ljust(64, b'\0')); e.call(PEEK)
    check('fps_peek does not clobber video flags [0x5D401F]', e.r8(0x5D401F) == 0)

    # --- T8: boot hook decides the presentation interval ---
    for dig, want in ((b'0', 0x80000002), (b'1', 0x80000002), (b'2', 0x80000001), (b'3', 0x80000001)):
        for w in (0x280, 0x500):
            e = new(p39, (HDR % dig).ljust(64, b'\0')); e.w32(0x2C090C, w)
            frame = STACK + 0x90000
            e.w32(frame - 0x24, 0x80000002)
            e.call(0x5DA8D0, ebp=frame, stop=0x175208)
            iv, ms = e.r32(frame - 0x24), e.r32(frame - 0x38)
            check('boot interval Resolution=%s width=%X' % (dig.decode(), w),
                  iv == want and ms == (0x11 if w == 0x500 else 0x1021), '%08X ms=%X' % (iv, ms))
    e = new(p39, None); e.w32(0x2C090C, 0x280); frame = STACK + 0x90000; e.w32(frame - 0x24, 0x80000002)
    e.call(0x5DA8D0, ebp=frame, stop=0x175208)
    check('boot: no INI keeps stock 30 FPS interval', e.r32(frame - 0x24) == 0x80000002)
    print('\n%d checks passed' % ok[0])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
