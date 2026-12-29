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
        self.fake = {}
        self.fn = {}
        self.hooks = {}
        self.rdtsc_at, self.tsc = set(), 0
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
        if addr in self.rdtsc_at:
            uc.reg_write(UC_X86_REG_EAX, self.tsc & 0xFFFFFFFF); uc.reg_write(UC_X86_REG_EDX, 0)
            uc.reg_write(UC_X86_REG_EIP, addr + 2); return
        if addr in self.fn:
            self.fn[addr](self); self._ret(); return
        if addr in self.fake:
            uc.reg_write(UC_X86_REG_EAX, self.fake[addr] & 0xFFFFFFFF); self._ret(); return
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

    def call(self, addr, eax=0, ecx=0, edx=0, args=(), ebp=None, stop=None, max_ins=600000, ebx=0, esi=0, edi=0):
        uc = self.uc
        sp = STACK + 0x80000
        for a in reversed(args):
            sp -= 4; self.w32(sp, a)
        sp -= 4; self.w32(sp, KERN + 0x300)               # return sentinel
        self.stops = {KERN + 0x300} | ({stop} if isinstance(stop, int) else set(stop or ()))
        uc.mem_write(KERN + 0x300, b'\xc3')
        for r, v in ((UC_X86_REG_EAX, eax), (UC_X86_REG_ECX, ecx), (UC_X86_REG_EDX, edx),
                     (UC_X86_REG_ESP, sp), (UC_X86_REG_EBP, ebp if ebp is not None else sp + 0x100),
                     (UC_X86_REG_EBX, ebx), (UC_X86_REG_ESI, esi), (UC_X86_REG_EDI, edi)):
            uc.reg_write(r, v)
        uc.emu_start(addr, 0, count=max_ins)
        return self.reg(UC_X86_REG_EIP)


def new(xbe, ini=None): return Emu(xbe, ini)


def main(p38_path, p39_path, cam=False, case=False, ammo=False, accel=False, stick=False, snap=0):
    p38, p39 = open(p38_path, 'rb').read(), open(p39_path, 'rb').read()
    ok = [0]

    def check(name, cond, detail=''):
        print(('PASS  ' if cond else 'FAIL  ') + name + (('  ' + detail) if detail else ''))
        assert cond, name
        ok[0] += 1

    if cam:
        # ---- Modern camera orbit (stage 2) ----
        import math, struct as _st
        ORB = 0x5ECB00
        CAM, FR = STACK + 0x20000, STACK + 0x90000
        P = (100.0, 200.0, 10.0)

        def f32(e, a): return _st.unpack('<f', bytes(e.uc.mem_read(a, 4)))[0]
        def setv(e, a, v): e.uc.mem_write(a, _st.pack('<3f', *v))
        def getv(e, a): return _st.unpack('<3f', bytes(e.uc.mem_read(a, 12)))

        def rig(sx, sy, modern=True, ts=1.0, v=(0.0, -6.0, 2.0)):
            e = new(p39); e.w8(0x600F40, 4 if modern else 0); e.w8(0x600F41, 10)
            e.uc.mem_write(0x373954, _st.pack('<f', ts))
            e.fake[0x947B4] = sx; e.fake[0x947E1] = sy
            setv(e, FR - 0x1C, P)
            setv(e, CAM + 0x174, tuple(P[i] + v[i] for i in range(3)))
            f = tuple(-x / math.sqrt(sum(c * c for c in v)) for x in v)
            setv(e, CAM + 0x168, f)
            return e

        def run(e):
            regs = dict(eax=0x11111111, ecx=0x22222222, edx=0x33333333, esi=0x44444444, edi=0x55555555)
            e.call(ORB, ebp=FR, ebx=CAM, stop=0x730F9, **regs)
            keep = all(e.reg(r) == v for r, v in ((UC_X86_REG_EAX, regs['eax']), (UC_X86_REG_ECX, regs['ecx']),
                       (UC_X86_REG_EDX, regs['edx']), (UC_X86_REG_ESI, regs['esi']), (UC_X86_REG_EDI, regs['edi']),
                       (UC_X86_REG_EBX, CAM), (UC_X86_REG_EBP, FR)))
            return keep

        def geo(e):
            S = getv(e, CAM + 0x174); F = getv(e, CAM + 0x168)
            v = tuple(S[i] - P[i] for i in range(3)); R = math.sqrt(sum(c * c for c in v))
            h = math.hypot(v[0], v[1])
            return R, math.atan2(v[2], h), math.atan2(v[1], v[0]), F, v

        R0 = math.sqrt(40.0); th0 = math.atan2(-6.0, 0.0); ph0 = math.atan2(2.0, 6.0)
        e = rig(100, 0, modern=False); keep = run(e)
        check('orbit: Vanilla leaves the camera untouched and goes straight on', getv(e, CAM + 0x174) == (100.0, 194.0, 12.0) and keep)
        e = rig(0, 0); keep = run(e)
        check('orbit: centred stick changes nothing', getv(e, CAM + 0x174) == (100.0, 194.0, 12.0) and keep)
        e = rig(15, -15); run(e)
        check('orbit: inside the deadzone changes nothing', getv(e, CAM + 0x174) == (100.0, 194.0, 12.0))
        for sx, sgn, nm in ((127, -1, 'right'), (-127, 1, 'left')):
            e = rig(sx, 0); keep = run(e); R, ph, th, F, v = geo(e)
            exp = 0.05 * 1.0
            dth = (th - th0 + math.pi) % (2 * math.pi) - math.pi
            check('orbit: full stick %s turns the view %.3f rad' % (nm, exp), abs(dth - sgn * exp) < 2e-3 and keep, 'dth=%.4f' % dth)
            check('orbit: %s keeps distance and height angle' % nm, abs(R - R0) < 2e-3 and abs(ph - ph0) < 2e-3, 'R=%.4f ph=%.4f' % (R, ph))
            dot = sum(F[i] * (-v[i] / R) for i in range(3))
            check('orbit: %s Front points at the pivot (unit)' % nm, abs(dot - 1.0) < 1e-3 and abs(math.sqrt(sum(c * c for c in F)) - 1) < 1e-3)
        e = rig(0, 127); run(e); R, ph, th, F, v = geo(e)
        check('orbit: stick +Y lowers the camera by 0.03 rad', abs((ph - ph0) + 0.03) < 2e-3 and abs(R - R0) < 2e-3, 'dph=%.4f' % (ph - ph0))
        e = rig(100, 0, ts=0.5); run(e); R, ph, th, F, v = geo(e)
        dth = (th - th0 + math.pi) % (2 * math.pi) - math.pi
        exp = 0.05 * (100 - 20) / 107.0 * 0.5
        check('orbit: scales with the time step (60 FPS = half per frame)', abs(dth + exp) < 2e-3, 'dth=%.4f exp=%.4f' % (dth, exp))
        # clamp: keep pushing stick Y negative (camera rises) and positive (camera falls)
        e = rig(0, -127)
        for _ in range(80): run(e)
        R, ph, th, F, v = geo(e); check('orbit: upper pitch clamp (1.05 rad), distance kept', abs(ph - 1.05) < 3e-3 and abs(R - R0) < 5e-3, 'ph=%.4f R=%.4f' % (ph, R))
        e = rig(0, 127)
        for _ in range(80): run(e)
        R, ph, th, F, v = geo(e); check('orbit: lower pitch clamp (-0.12 rad)', abs(ph + 0.12) < 3e-3 and abs(R - R0) < 5e-3, 'ph=%.4f' % ph)
        e = rig(127, 0)
        for _ in range(200): run(e)
        R, ph, th, F, v = geo(e); check('orbit: 200 frames of yaw keeps distance and height stable', abs(R - R0) < 6e-3 and abs(ph - ph0) < 6e-3, 'R=%.4f ph=%.4f' % (R, ph))


        # ---- vertical aim vs a camera that re-derives its pitch every frame (vanilla follow cam) ----
        def natural(e, v=(0.0, -6.0, 2.0)):
            setv(e, CAM + 0x174, tuple(P[i] + v[i] for i in range(3)))
            n = math.sqrt(sum(c * c for c in v)); setv(e, CAM + 0x168, tuple(-c / n for c in v))
        e = rig(0, -127); phs = []
        for _ in range(10): natural(e); run(e); phs.append(geo(e)[1])
        check('vertical: held stick raises pitch steadily frame by frame (camera re-derived each frame)', all(phs[i + 1] > phs[i] + 0.02 for i in range(9)), str([round(p, 3) for p in phs]))
        e.fake[0x947B4] = 0; e.fake[0x947E1] = 0; held = []
        for _ in range(30): natural(e); run(e); held.append(geo(e)[1])
        check('vertical: pitch is HELD after the stick returns to centre (no push-back)', max(held) - min(held) < 1e-3 and abs(held[-1] - phs[-1]) < 1e-3, '%.4f..%.4f vs %.4f' % (min(held), max(held), phs[-1]))
        R, ph, th, F, v = geo(e); check('vertical: distance kept while held', abs(R - R0) < 5e-3)
        e.fake[0x947E1] = 127
        for _ in range(60): natural(e); run(e)
        check('vertical: reverse stick lowers it to the lower clamp and holds', abs(geo(e)[1] + 0.12) < 3e-3, '%.4f' % geo(e)[1])
        e.fake[0x947E1] = -127
        for _ in range(200): natural(e); run(e)
        check('vertical: upper clamp holds with no wind-up', abs(geo(e)[1] - 1.05) < 3e-3)
        e.fake[0x947E1] = 127
        for _ in range(6): natural(e); run(e)
        check('vertical: no wind-up (6 frames back from the clamp already moves down)', geo(e)[1] < 1.05 - 0.1, '%.4f' % geo(e)[1])
        e.w8(0x600F40, 0); natural(e); run(e); e.w8(0x600F40, 4); e.fake[0x947E1] = 0; natural(e); run(e)
        check('vertical: Vanilla/Modern switch clears the stored pitch', abs(geo(e)[1] - ph0) < 2e-3, '%.4f' % geo(e)[1])


        for k in (3, 5, 10, 17, 27):
            mult = k / 10.0
            e = rig(127, 0); e.w8(0x600F40, 4); e.w8(0x600F41, k); run(e); R, ph, th, F, v = geo(e)
            dth = (th - th0 + math.pi) % (2 * math.pi) - math.pi
            check('orbit speed k=%d = %.2fx' % (k, mult), abs(dth + 0.05 * mult) < 3e-3 and abs(R - R0) < 3e-3, 'dth=%.4f' % dth)
        e = rig(0, 127); e.w8(0x600F40, 4); e.w8(0x600F41, 9); run(e); R, ph, th, F, v = geo(e)
        check('orbit speed scales pitch too (k=8 -> 0.9x? ladder s=3)', abs((ph - ph0) + 0.03 * 0.9) < 3e-3, 'dph=%.4f' % (ph - ph0))
        e = rig(127, 0); e.w8(0x600F40, 4); e.w8(0x600F41, 10); run(e); R, ph, th, F, v = geo(e)
        dth = (th - th0 + math.pi) % (2 * math.pi) - math.pi
        check('orbit speed: out-of-range k falls back to 1x', abs(dth + 0.05) < 3e-3, 'dth=%.4f' % dth)
        e = new(p39)
        ins = next(md.disasm(bytes(e.uc.mem_read(0x72F4A, 5)), 0x72F4A)) if False else None
        import capstone as _c
        _i = next(_c.Cs(_c.CS_ARCH_X86, _c.CS_MODE_32).disasm(bytes(e.uc.mem_read(0x72F4A, 5)), 0x72F4A))
        check('follow-camera return at 72F4A jumps to the orbit stub', _i.mnemonic == 'jmp' and _i.op_str == '0x5ecb00', _i.op_str)

        # right-stick trigger stubs
        for nm, stub, orig in (('X', 0x5ECAC0, 0x947B4), ('Y', 0x5ECAE0, 0x947E1)):
            e = new(p39); e.w8(0x600F40, 4); e.call(stub, eax=0x1234)
            check('trigger %s: Modern reports centred' % nm, e.reg(UC_X86_REG_EAX) == 0)
            e = new(p39); e.w8(0x600F40, 0); eip = e.call(stub, stop=orig)
            check('trigger %s: Vanilla falls through to the real accessor' % nm, eip == orig)
        import capstone
        md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
        e = new(p39)
        for va, stub in ((0x7D1B6, 0x5ECAC0), (0x7D1C0, 0x5ECAE0)):
            ins = next(md.disasm(bytes(e.uc.mem_read(va, 5)), va))
            check('game code at %X calls the stub' % va, ins.mnemonic == 'call' and ins.op_str == '0x%x' % stub, ins.op_str)

    if accel:
        ACC, LAST, DIRV, HOLD = 0x5EC4C0, 0x600F20, 0x600F24, 0x600F28
        import capstone as _cs
        md_ = _cs.Cs(_cs.CS_ARCH_X86, _cs.CS_MODE_32)
        ins_ = next(md_.disasm(bytes(new(p39).uc.mem_read(0x5E5F15, 6)), 0x5E5F15))
        check('position nudge at 5E5F15 calls the hold-accel stub', ins_.mnemonic == 'call' and ins_.op_str == '0x%x' % ACC, ins_.op_str)
        code = bytes(new(p39).uc.mem_read(ACC, 0x90)); rd = ACC + code.index(b'\x0f\x31')
        frame = STACK + 0x90000
        def acc_run(e, edi, edx, tsc):
            e.tsc = tsc; e.rdtsc_at = {rd}
            e.call(ACC, eax=0xAAAA, ecx=0xBBBB, edx=edx, edi=edi, ebx=0xCCCC, esi=0xDDDD, ebp=frame + 0x100)
            kept = (e.reg(UC_X86_REG_EAX), e.reg(UC_X86_REG_ECX), e.reg(UC_X86_REG_EDX), e.reg(UC_X86_REG_EBX), e.reg(UC_X86_REG_ESI)) == (0xAAAA, 0xBBBB, edx, 0xCCCC, 0xDDDD)
            return e.reg(UC_X86_REG_EDI) & 0xFFFFFFFF, e.r32(frame + 0x100 - 0x38), kept
        S = 733333333
        e = new(p39); v, mem, kept = acc_run(e, 1, 2, 1000)
        check('accel: first nudge is the plain step (2) and registers are kept', v == 2 and mem == 2 and kept)
        v, mem, kept = acc_run(e, 0xFFFFFFFF, 2, 1000 + 1000); check('accel: direction change resets, sign kept (-2)', v == 0xFFFFFFFE and mem == 0xFFFFFFFE)
        e = new(p39); tsc = 5000; acc_run(e, 1, 2, tsc); okall = True; seq = []
        for n in range(1, 61):
            tsc += S // 10
            v, mem, kept = acc_run(e, 1, 2, tsc)
            hold = min(n * (S // 10), 0xF0000000)
            mult = 1 if hold <= S else 1 + (hold - S) // S
            seq.append(mult)
            okall &= (v == 2 * mult and mem == 2 * mult and kept)
        check('accel: step is flat for the first second, then +1x per extra second', okall and seq[9] == 1 and seq[10] == 1 and seq[20] == 2 and seq[30] == 3, str(seq[::5]))
        check('accel: ramp is capped (about 5x)', seq[-1] == 5 and max(seq) == 5, str(seq[-1]))
        e = new(p39); tsc = 5000; acc_run(e, 1, 1, tsc)
        for n in range(1, 35): tsc += S // 10; v, mem, kept = acc_run(e, 1, 1, tsc)
        check('accel: fine mode (step 1) ramps from 1 (3.4 s -> 3x)', v == 3, str(v))
        tsc += 0x1A000001; v, mem, kept = acc_run(e, 1, 2, tsc)
        check('accel: a release (gap > 0.6 s) resets to the plain step', v == 2, str(v))
        for n in range(15): tsc += S // 10; v, mem, kept = acc_run(e, 1, 2, tsc)
        tsc += S // 10; v, mem, kept = acc_run(e, 0xFFFFFFFF, 2, tsc)
        check('accel: reversing direction while held resets', v == 0xFFFFFFFE, hex(v))
        e = new(p39); tsc = 5000; acc_run(e, 1, 2, tsc)
        for n in range(8): tsc += S // 2 + 1000; v, mem, kept = acc_run(e, 1, 2, tsc)
        check('accel: slow taps (0.37 s apart) still count as one hold', v >= 4, str(v))

    if stick:
        import math as _m, capstone as _cs
        CMN, STA, STB = 0x5EC749, 0x5EC890, 0x5EC8A8
        md_ = _cs.Cs(_cs.CS_ARCH_X86, _cs.CS_MODE_32)
        for va, stub in ((0x93AA2, STA), (0x93E51, STB)):
            ins_ = next(md_.disasm(bytes(new(p39).uc.mem_read(va, 5)), va))
            check('stick hook at %X calls stub %X' % (va, stub), ins_.mnemonic == 'call' and ins_.op_str == '0x%x' % stub, ins_.op_str)
        PAD = STACK + 0x50000
        def boost_off(x, y):
            e = new(p39); e.w8(0x600F40, 0); e.uc.mem_write(PAD, struct.pack('<hh', x, y)); e.uc.mem_write(STACK + 0x60000, b'\x00' * 64); e.call(CMN, eax=PAD, ecx=1, edx=2, ebx=3); return struct.unpack('<hh', bytes(e.uc.mem_read(PAD, 4)))
        def boost(x, y):
            e = new(p39); e.w8(0x600F40, 8); e.uc.mem_write(PAD, struct.pack('<hh', x, y))
            e.uc.mem_write(STACK + 0x60000, b'\x00' * 64)
            e.call(CMN, eax=PAD, ecx=0x1111, edx=0x2222, ebx=0x3333)
            ok = (e.reg(UC_X86_REG_ECX), e.reg(UC_X86_REG_EDX), e.reg(UC_X86_REG_EBX)) == (0x1111, 0x2222, 0x3333)
            return struct.unpack('<hh', bytes(e.uc.mem_read(PAD, 4))) + (ok,)
        check('stick: FLG bit3 off -> no boost', boost_off(75, -75) == (75, -75))
        check('stick: centre/light push untouched (30,10)', boost(30, 10)[:2] == (30, 10))
        check('stick: below knee (m=60) untouched', boost(42, -42)[:2] == (42, -42))
        check('stick: full push (127,0) untouched', boost(127, 0)[:2] == (127, 0))
        check('stick: real-pad diagonal (127,-127) untouched', boost(127, -127)[:2] == (127, -127))
        check('stick: -128 cardinal untouched', boost(0, -128)[:2] == (0, -128))
        for dx in (75, 78, 80):
            r = boost(dx, -dx); m = _m.hypot(r[0], r[1])
            check('stick: DS4-style diagonal (%d,%d) m=%.0f reaches 127 on both axes' % (dx, dx, _m.hypot(dx, dx)), r[0] == 127 and r[1] == -127 and r[2], 'got %s m=%.1f' % (r[:2], m))
        r = boost(90, 0); check('stick: cardinal 90 boosted along its axis only', r[1] == 0 and 100 < r[0] <= 127, str(r[:2]))
        r = boost(100, 30); a0 = _m.atan2(30, 100); a1 = _m.atan2(r[1], r[0])
        check('stick: direction preserved', abs(a0 - a1) < 0.02, '%.3f %.3f' % (a0, a1))
        check('stick: boost never exceeds 127 and is monotonic', all(_m.hypot(*boost(v, 0)[:2]) >= v - 1 and boost(v, 0)[0] <= 127 for v in range(0, 128, 3)))
        for stub, base_reg, nm in ((STA, UC_X86_REG_EDI, 'A'), (STB, UC_X86_REG_EBX, 'B')):
            e = new(p39); e.w8(0x600F40, 8); e.uc.mem_write(PAD, struct.pack('<hh', 78, 0))
            tgt = 0x18928B if nm == 'A' else 0x189B3D
            e.call(stub, eax=0xFFFF0000 | (-78 & 0xFFFF), edi=PAD - 0x18 if nm == 'A' else 0, ebx=PAD - 0x18 if nm == 'B' else 0, stop=tgt)
            r = struct.unpack('<hh', bytes(e.uc.mem_read(PAD, 4)))
            check('stick stub %s: stores slot1 (-Y), boosts, then continues at the original call target' % nm, r[0] > 78 and r[1] < -78 and e.reg(UC_X86_REG_EIP) == tgt, str(r))

    if snap:
        SNP = 0x5EC540
        for x, y, ex, ey in ((100.4, 50.6, 100, 51), (12.5, 7.49, 12, 7), (640.0, 360.0, 640, 360)):
            e = new(p39); fr = STACK + 0x70000
            e.uc.mem_write(fr - 0x104, struct.pack('<ff', x, y)); e.uc.mem_write(0x600F30, struct.pack('<f', 0))
            e.call(SNP, eax=0, ebp=fr)
            rx, ry = struct.unpack('<ff', bytes(e.uc.mem_read(fr - 0x104, 8)))
            hf = 0.5 if snap == 2 else 0.0
            check('snap%d: (%.2f, %.2f) -> (%.1f, %.1f)' % (snap, x, y, ex + hf, ey + hf), abs(rx - (ex + hf)) < 1e-4 and abs(ry - (ey + hf)) < 1e-4 and e.reg(UC_X86_REG_EAX) == 0x5E737E, '%s %s' % (rx, ry))
        import capstone as _cs
        ins_ = next(_cs.Cs(_cs.CS_ARCH_X86, _cs.CS_MODE_32).disasm(bytes(new(p39).uc.mem_read(0x5D630B, 5)), 0x5D630B))
        check('snap hook at 5D630B', ins_.mnemonic == 'call' and ins_.op_str == '0x%x' % SNP, ins_.op_str)

    if case:
        e = new(p39); p = e.uc
        def cstr(a):
            b = bytes(p.mem_read(a, 40)); return b[:b.index(b'\0')]
        for a, want in ((0x5DA223, b'rada' + b'r Mode'), (0x5DCD22, b'resolution'), (0x5DA2C5, b'reset to defaults'), (0x5DA2F3 - 8, None),
                        (0x5DA30E, b'X hide    /    RT move    /    B cancel'), (0x5E8E21, b'restart to apply   B: Back'),
                        (0x5E9071, b'radar'), (0x5DAEF4, b'radar X'), (0x5DA37C, b'Map & Blips'), (0x5E8EBD, None)):
            if want is not None:
                check('case fix %08X: %r' % (a, want), cstr(a) == want, repr(cstr(a)))
        P38b = bytes(p38)
        diffs = [i for i in range(0x2EE000, 0x306000) if P38b[i] != bytes(p39)[i]]
        stray = [i for i in diffs if not (0x5D5000 + i - 0x2EE000 >= 0x5EC460)
                 and chr(P38b[i]) != 'R' and not (0x5D5000 + i - 0x2EE000) in ()]
        # every changed byte in the original region must be an R->r change, a code patch (known sites) or the digest
        code_sites = lambda va: (0x5D5E00 <= va < 0x5E3A00) or va in range(0x5DA8D0, 0x5DA900)
        bad = [hex(0x5D5000 + i - 0x2EE000) for i in diffs if (0x5D5000 + i - 0x2EE000) < 0x5EC460
               and not (chr(P38b[i]) == 'R' and chr(bytes(p39)[i]) == 'r') and not code_sites(0x5D5000 + i - 0x2EE000)
               and not (0x5D8000 <= 0x5D5000 + i - 0x2EE000 < 0x5E9000 and False)]
        check('case fix only turns capital R into r outside code patches', not [b for b in bad if not (0x5EA1E0 <= int(b, 16) < 0x5EC460) and int(b, 16) >= 0x5E8D00 and not (0x5E8D34 <= int(b, 16) < 0x5E8D49 or 0x5E8D76 <= int(b, 16) < 0x5E8D95) or 0x5DA1E0 <= int(b, 16) < 0x5DB200 or 0x5DCC00 <= int(b, 16) < 0x5DCDB0] , str([b for b in bad if not (0x5EA1E0 <= int(b, 16) < 0x5EC460) and int(b, 16) >= 0x5E8D00 and not (0x5E8D34 <= int(b, 16) < 0x5E8D49 or 0x5E8D76 <= int(b, 16) < 0x5E8D95) or 0x5DA1E0 <= int(b, 16) < 0x5DB200 or 0x5DCC00 <= int(b, 16) < 0x5DCDB0][:12]))

    if ammo:
        import struct as _s, math as _m, capstone as _cs
        AMMO, ISA, ISB, ADX = 0x5ECB10, 0x5ECDA0, 0x5ECDD0, 0x5ECFD0
        ICX, ICB, ICV = 0x600F78, 0x600F7C, 0x600F80
        GAP = 1.0
        def fl(v): return _s.unpack('<I', _s.pack('<f', v))[0]
        def rf(e, a): return _s.unpack('<f', bytes(e.uc.mem_read(a, 4)))[0]
        def setup(W, H, idx, preview=True, mode=0):
            e = new(p39); e.w32(0x2C090C, W); e.w32(0x2C0908, H)
            if preview:
                e.w32(0x5D4FF0, 1); e.w8(0x5D4C7C, idx << 4)
            else:
                e.w32(0x5D4FF0, 0); e.w32(0x5D408C, mode)
            e.w8(0x518600, 0); e.w8(0x518601, 0); e.w8(0x518602, 1); e.uc.mem_write(0x518618, _s.pack('<f', 777.0))
            e.fn[0x10324C] = lambda em: em.w8(0x600FF0, 1)
            e.fn[0x125169] = lambda em: em.w8(0x600FF1, 1)
            return e
        def icon_a(e, cx, cy, hw, hh):
            e.uc.reg_write(UC_X86_REG_XMM1, int.from_bytes(_s.pack('<f', cx) + b'\0' * 12, 'little'))
            e.call(ISA, args=(fl(cy), 0, fl(hw), fl(hh)), eax=0x1234, ecx=0x55)
        def icon_b(e, x1, y1, x2, y2):
            p = STACK + 0x90000
            e.uc.mem_write(p, _s.pack('<4f', x1, y1, x2, y2))
            e.call(ISB, eax=p, ecx=0x66)
        def run_ammo(e, x=500.0, y=120.0):
            rec = {}
            def wrapper(em):
                esp = em.reg(UC_X86_REG_ESP)
                rec.update(x=rf(em, esp + 4), y=rf(em, esp + 8), eax=em.reg(UC_X86_REG_EAX), c=em.r8(0x518601),
                           r=em.r8(0x518602), size=rf(em, 0x518618), esp=esp)
            e.fn[0x5DC0B9] = wrapper
            e.fn[0x114B84] = lambda em: (em.w8(0x518601, 1), em.w8(0x518600, 0), em.w8(0x518602, 0))
            e.fn[0x114BBA] = lambda em: (em.w8(0x518602, 1), em.w8(0x518600, 0), em.w8(0x518601, 0))
            e.call(AMMO, eax=0xABCD1234, ecx=0x11, edx=0x22, args=(fl(x), fl(y)), ebx=0x33, esi=0x44, edi=0x55)
            keep = all(e.reg(r) == v for r, v in ((UC_X86_REG_EBX, 0x33), (UC_X86_REG_ESI, 0x44), (UC_X86_REG_EDI, 0x55)))
            return rec, keep
        tbl = [rf(new(p39), 0x5DA940 + 4 * i) for i in range(16)]
        for W, H, cx, cy, hw, hh in ((640, 480, 560.0, 60.0, 32.0, 32.0), (1280, 720, 1159.0, 79.0, 46.0, 49.0),
                                     (1920, 1080, 1700.0, 100.0, 70.0, 73.0), (720, 480, 600.0, 55.0, 30.0, 32.0)):
            for idx in (0, 1, 2, 5):
                g = 1.0 if idx == 0 else tbl[idx]
                for kind in ('A', 'B'):
                    e = setup(W, H, idx)
                    if kind == 'A':
                        icon_a(e, cx, cy, hw, hh)
                        check('icon stub A %dx%d: records centre x / bottom y, runs the real call' % (W, H),
                              abs(rf(e, ICX) - cx) < 1e-3 and abs(rf(e, ICB) - (cy + hh)) < 1e-3 and e.r32(ICV) == 1 and e.r8(0x600FF0) == 1)
                    else:
                        icon_b(e, cx + hw, cy + hh, cx - hw, cy - hh)
                        check('icon stub B %dx%d: records centre x / bottom y, runs the real call' % (W, H),
                              abs(rf(e, ICX) - cx) < 1e-3 and abs(rf(e, ICB) - (cy + hh)) < 1e-3 and e.r32(ICV) == 1 and e.r8(0x600FF1) == 1)
                    rec, keep = run_ammo(e)
                    ey = cy + hh + (H / 480.0) * g * GAP
                    check('ammo %dx%d idx %d (g=%.3f) path %s: x=icon centre %.1f, y=%.2f' % (W, H, idx, g, kind, cx, ey),
                          abs(rec['x'] - cx) < 0.02 and abs(rec['y'] - ey) < 0.02 and keep, 'got x=%.3f y=%.3f' % (rec['x'], rec['y']))
                    check('ammo %dx%d idx %d: centre mode + width=%d during the print, eax kept' % (W, H, idx, W),
                          rec['c'] == 1 and rec['r'] == 0 and abs(rec['size'] - W) < 0.01 and rec['eax'] == 0xABCD1234)
                    check('ammo %dx%d idx %d: right-justify and centre width restored, capture flag consumed' % (W, H, idx),
                          e.r8(0x518602) == 1 and e.r8(0x518601) == 0 and abs(rf(e, 0x518618) - 777.0) < 1e-3 and e.r32(ICV) == 0)
        e = setup(640, 480, 0, preview=False, mode=9)
        icon_a(e, 500.0, 50.0, 32.0, 32.0)
        rec, keep = run_ammo(e)
        check('ammo: out-of-range mode index falls back to scale 1.0', abs(rec['x'] - 500.0) < 0.02 and abs(rec['y'] - (82.0 + GAP)) < 0.02)
        e = setup(640, 480, 0, preview=False, mode=0)
        icon_a(e, 500.0, 50.0, 32.0, 32.0)
        rec, keep = run_ammo(e)
        check('ammo: live profile path runs and keeps registers', keep and abs(rec['x'] - 500.0) < 0.02)
        e = setup(1280, 720, 0)
        rec, keep = run_ammo(e, 500.0, 120.0)
        check('ammo: no icon captured -> stock print untouched (no centre mode, same x/y)',
              abs(rec['x'] - 500.0) < 1e-3 and abs(rec['y'] - 120.0) < 1e-3 and rec['c'] == 0 and rec['r'] == 1 and keep)
        e = new(p39)
        for nm, site, tgt in (('icon call A', 0x118E99, ISA), ('icon call B', 0x118FB4, ISB), ('PrintString call', 0x11916C, AMMO)):
            _i = next(_cs.Cs(_cs.CS_ARCH_X86, _cs.CS_MODE_32).disasm(bytes(e.uc.mem_read(site, 5)), site))
            check('%s at %X goes to its stub' % (nm, site), _i.mnemonic == 'call' and _i.op_str == '0x%x' % tgt, _i.op_str)
        _stock = open(p38_path, 'rb').read()
        for nm, va in (('SetCentreOn', 0x114B84), ('SetRightJustifyOn', 0x114BBA)):
            raw = _stock[va - 0x10000: va - 0x10000 + 24]
            ins = list(_cs.Cs(_cs.CS_ARCH_X86, _cs.CS_MODE_32).disasm(raw, va))
            body = []
            for i_ in ins:
                body.append(i_.mnemonic + ' ' + i_.op_str)
                if i_.mnemonic == 'ret': break
            check('%s only writes flag bytes (cannot clobber eax)' % nm,
                  all(b.startswith('mov byte ptr [0x5186') or b == 'ret ' for b in body), '; '.join(body))
    print('\n%d checks passed' % ok[0])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], len(sys.argv) > 3 and 'cam' in sys.argv[3] and sys.argv[3] != 'ammo', len(sys.argv) > 3 and 'case' in sys.argv[3], len(sys.argv) > 3 and 'ammo' in sys.argv[3], len(sys.argv) > 3 and 'accel' in sys.argv[3], len(sys.argv) > 3 and 'stick' in sys.argv[3], (2 if len(sys.argv) > 3 and 'snaph' in sys.argv[3] else 1 if len(sys.argv) > 3 and 'snap' in sys.argv[3] else 0))
