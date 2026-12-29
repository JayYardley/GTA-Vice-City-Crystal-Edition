#!/usr/bin/env python3
"""Build Crystal P45 from Crystal-P38-HUD.xbe: one readable INI, all Crystal options as 0/1 keys.

Usage: build_crystal.py <P38.xbe> <out.xbe> [parts]   parts = case,ammo,accel,stick  (default: all four)

Options are appended to CrystalHD.ini after the stock 0x1F70 bytes (the stock saver never reads or writes past that):
    [Crystal]
    Fps60=0            0 = 30 FPS, 1 = 60 FPS
    ModernCamera=0     0 = vanilla, 1 = modern right-stick orbit camera
    CameraSpeed=100    percent, 030..270 in steps of 10
    DeadzoneFix=1       0/1: stretch weak diagonals on non-Xbox pads
The stock [Config] header is untouched (Resolution= is 0/1 again), so the stock validators/loaders are unchanged.
Runtime state: FLG (bit1 = 60 FPS, bit2 = modern, bit3 = stick boost) and SPDB (speed/10) in the tail of .crmods.
"""
import hashlib, math, os, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

XBE_BASE, CR_VA, CR_RAW, CR_SZ = 0x10000, 0x5D5000, 0x2EE000, 0x18000
ks = Ks(KS_ARCH_X86, KS_MODE_32)
FLG, SPDB, SBUF, TENTH = 0x600F40, 0x600F41, 0x600F10, 0x5ECF50
FOVB, FOLB = 0x600F42, 0x600F43   # field of view in degrees; camera follow 1..10
RDB, PDB = 0x600F44, 0x600F45     # render distance 100..200 percent; pedestrian density 0..200 percent
TDB = 0x600F46                    # traffic density 0..200 percent
MENU_VA = 0x626000                # the full-screen Crystal Config menu (crystal_menu.c), at the top of .crx
INI_OFS = 0x1FAA         # Crystal options are appended to CrystalHD.ini after the stock sections (stock size 0x1F70)
TAIL_LO, TAIL_HI = 0x601000, 0x606000


def asm(code, addr):
    enc, _ = ks.asm(code, addr)
    return bytes(enc)


NEW_VA, NEW_SZ = 0x601000, 0x70000
RAM_STREAM, RAM_CARS = 48 << 20, 18     # streaming budget and car models kept loaded when there is more than 64MB
CTL_VA = 0x620E00          # controller mapping (controls.c), above the radar in .crx
DEF_VA = 0x62FB00          # first-run CrystalHD.ini image, between the save lists and wpn.c (data only)
CNT_VA, CNT_END = 0x62C700, 0x62DA00       # the frame rate counter (counter.c), between the menu and the cheat menu's far part
CHEAT_VA, CHEAT_END = 0x606000, 0x609F00   # the cheat menu (cheats.c); its settings sit at 0x609FF0
EXP_VA, EXP_END = 0x661000, 0x668FF0     # the cheat menu's Experimental code and all its text
CHEAT_FAR = 0x62DA00       # the part of it that no longer fits there, above the Crystal Config menu
VP_VA, VP_END = 0x669000, 0x66F000       # ots.c's aim assist, strafe legs and weight (part of the controls build)
MX_VA, MX_END = 0x66F000, 0x670F00       # the part of the Crystal Config menu that no longer fits above it
VPA_AT = 0x670F0C                        # aim assist strength, then the reticle choice (ots.c, hud.c)
WPN_VA = 0x633000         # wpn.c (part of the radar build)
HD_VA = 0x637000          # the redrawn weapon icons (hd_art.bin, read by wpn.c); data only, to the end of .crx
MUF_VA = 0x635800         # the cheat menu's sound muffle and its memory (cheats.c)
SAVE_VA = 0x62E000        # the two save lists (saves.c), in the last pages of .crx
KEY11 = bytes.fromhex('9975de4365166cd69b6b87c8f41c431d')   # 1.1's certificate signature key, for the 1.1 save list
RADAR_VA = 0x60A000      # crystal radar code and art (radar.c, radar_atlas.h), in the upper part of .crx


def add_section(d, name=b'.crx\0', size=NEW_SZ, flags=7):   # writable: the radar keeps a few variables here
    """Append a preloaded executable section at the end (XboxImageXploder style)."""
    so = struct.unpack('<I', d[0x120:0x124])[0] - XBE_BASE
    n = struct.unpack('<I', d[0x11C:0x120])[0]
    end = so + n * 56
    assert len(d) == 0x31A000 and bytes(d[end:end + 56]) != bytes(56) and end == 0x1670
    # make room: the three .cr* names and page-ref words follow the array; move them
    SHIFT = 0x90
    blob = bytes(d[end:end + 64]); assert not any(d[end + SHIFT:end + SHIFT + 64])
    d[end + SHIFT:end + SHIFT + 64] = blob
    d[end:end + 64] = bytes(64)
    for i in range(n):
        o = so + i * 56
        for f in (20, 24, 28, 32):
            p = struct.unpack('<I', d[o + f:o + f + 4])[0]
            if end <= p - XBE_BASE < end + 64:
                d[o + f:o + f + 4] = struct.pack('<I', p + SHIFT)
    nm = end + 0xE0
    assert not any(d[nm:nm + 16])
    d[nm:nm + len(name)] = name
    head = nm + 8
    d += bytes(size)
    raw = len(d) - size
    hdr = struct.pack('<IIIIIIIII', flags, NEW_VA, size, raw, size, nm + XBE_BASE, 0, head + XBE_BASE, head + XBE_BASE)
    d[end:end + 36] = hdr
    d[end + 36:end + 56] = hashlib.sha1(struct.pack('<I', size) + bytes(size)).digest()
    d[0x11C:0x120] = struct.pack('<I', n + 1)
    soi, = struct.unpack('<I', d[0x10C:0x110]); d[0x10C:0x110] = struct.pack('<I', soi + size)
    return d


MENU_EXTERN = dict(G_SOUND=0x2E5AC, G_BRIGHT=0x183A0D, G_DRAW_STOCK=0x5DCCEA, G_CAL_BEGIN=0x5D8046, G_CAL_ENTER=0x5DAA0F,
                   G_IN_NONE=0x5D86D6, G_IN_RET=0x5D8A1F, G_PAD_RT=0x5D7EB4, G_PAD_NEXT=0x5D7EBC, G_PAD_DONE=0x5D7E8F, G_OPEN=0x5D8A72,
                   G_TEXT=0x1A75A0, G_FILL=0x5D65E5)


def compile_menu(defs, extern=()):
    """crystal_menu.c -> flat binary linked at MENU_VA (needs gcc and binutils). Returns (bytes, {symbol: address})."""
    import os, subprocess, tempfile
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crystal_menu.c')
    with tempfile.TemporaryDirectory() as t:
        o, elf, out, ld = (os.path.join(t, n) for n in ('m.o', 'm.elf', 'm.bin', 'm.ld'))
        subprocess.check_call(['gcc', '-m32', '-Os', '-ffreestanding', '-fno-pic', '-fno-pie', '-fno-stack-protector', '-fno-builtin',
                               '-fno-asynchronous-unwind-tables', '-fno-tree-loop-distribute-patterns', '-fcf-protection=none',
                               '-march=pentium3', '-mfpmath=387', '-mno-sse', '-mno-mmx', '-mpreferred-stack-boundary=2',
                               '-fno-math-errno', '-Wall', '-Werror'] + ['-D%s=0x%Xu' % kv for kv in defs.items()] + ['-c', src, '-o', o])
        open(ld, 'w').write('SECTIONS { .mx 0x%X : SUBALIGN(4) { *(.mx) } '
                            '.m 0x%X : SUBALIGN(4) { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(COMMON) } '   # nothing here needs more than 4
                            '/DISCARD/ : { *(.note*) *(.comment) *(.eh_frame) } }\n'
                            'ASSERT(ADDR(.m) == 0x%X, "MENU_VA is not aligned enough: the code would not be where it was linked for")\n' % (MX_VA, MENU_VA, MENU_VA))
        size = subprocess.check_output(['size', '-A', o], text=True)
        for line in size.splitlines():
            if line.startswith(('.data', '.bss')):
                assert int(line.split()[1]) == 0, 'the menu must have no writable data: ' + line
        subprocess.check_call(['ld', '-m', 'elf_i386', '-T', ld, '--build-id=none', '-e', 'menu_draw_entry']
                              + ['--defsym=%s=0x%X' % kv for kv in dict(MENU_EXTERN, **dict(extern)).items()]
                              + ['--defsym=%s=0x%X' % (n, CTL_VA + 5 * i) for i, n in enumerate(CTL_ENTRIES)] + [o, '-o', elf])
        parts = []
        for sec in ('.m', '.mx'):
            subprocess.check_call(['objcopy', '-O', 'binary', '-j', sec, elf, out])
            parts.append(open(out, 'rb').read())
        sym = {f[2]: int(f[0], 16) for f in (l.split() for l in subprocess.check_output(['nm', elf], text=True).splitlines()) if len(f) == 3}
        return parts[0], parts[1], sym


CTL_ENTRIES = ('ctl_load ctl_rows ctl_row ctl_label ctl_value ctl_changed ctl_set ctl_note ctl_reset '
               'ctl_capture ctl_cancel ctl_busy ctl_tick ctl_write').split()


def compile_controls(defs):
    """controls.c -> flat binary linked at CTL_VA, variables included. Returns (bytes, {symbol: address})."""
    import os, subprocess, tempfile, controls_gen
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'controls.c')
    with tempfile.TemporaryDirectory() as t:
        o, elf, out, ld = (os.path.join(t, n) for n in ('c.o', 'c.elf', 'c.bin', 'c.ld'))
        open(os.path.join(t, 'controls_gen.h'), 'w').write(controls_gen.header())
        subprocess.check_call(['gcc', '-m32', '-Os', '-ffreestanding', '-fno-pic', '-fno-pie', '-fno-stack-protector', '-fno-builtin',
                               '-fno-asynchronous-unwind-tables', '-fno-tree-loop-distribute-patterns', '-fcf-protection=none',
                               '-march=pentium3', '-mfpmath=387', '-mno-sse', '-mno-mmx', '-mpreferred-stack-boundary=2',
                               '-fno-math-errno', '-ffunction-sections', '-fdata-sections', '-Wall', '-Werror', '-I', t]
                              + ['-D%s=0x%Xu' % kv for kv in defs.items()]
                              + ['-c', src, '-o', o])
        open(ld, 'w').write('SECTIONS { .vp 0x%X : { *(.text.vp_* .rodata.vp_* .data.vp_* .bss.vp_*) BYTE(0) } '
                            '.m 0x%X : { *(.entry) *(.text*) *(.rodata*) *(.data*) *(.bss*) *(COMMON) BYTE(0) } '
                            '/DISCARD/ : { *(.note*) *(.comment) *(.eh_frame) } }\n' % (VP_VA, CTL_VA))
        subprocess.check_call(['ld', '-m', 'elf_i386', '-T', ld, '--build-id=none', '-e', 'ctl_entry', o, '-o', elf])
        parts = []
        for sec in ('.m', '.vp'):
            subprocess.check_call(['objcopy', '-O', 'binary', '-j', sec, elf, out])
            parts.append(open(out, 'rb').read())
        sym = {f[2]: int(f[0], 16) for f in (l.split() for l in subprocess.check_output(['nm', elf], text=True).splitlines()) if len(f) == 3}
        return parts[0], parts[1], sym


def compile_cheats(defs):
    """cheats.c -> flat binary linked at CHEAT_VA (variables included). Returns (bytes, {symbol: address})."""
    import os, subprocess, tempfile
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cheats.c')
    with tempfile.TemporaryDirectory() as t:
        o, elf, out, ld = (os.path.join(t, n) for n in ('c.o', 'c.elf', 'c.bin', 'c.ld'))
        subprocess.check_call(['gcc', '-m32', '-Os', '-ffreestanding', '-fno-pic', '-fno-pie', '-fno-stack-protector', '-fno-builtin',
                               '-fno-asynchronous-unwind-tables', '-fno-tree-loop-distribute-patterns', '-fcf-protection=none',
                               '-march=pentium3', '-mfpmath=387', '-mno-sse', '-mno-mmx', '-mpreferred-stack-boundary=2',
                               '-fno-math-errno', '-ffunction-sections', '-fdata-sections', '-Wall', '-Werror'] + ['-D%s=0x%X' % kv for kv in defs.items()]
                              + ['-c', src, '-o', o])
        open(ld, 'w').write('SECTIONS { .exp 0x%X : { *(.text.exp_* .rodata.exp_* .rodata.EXP_* .data.exp_* .bss.exp_*) *(.rodata.str*) BYTE(0) } ' % EXP_VA +
                            '.far 0x%X : { *(.text.far) } '
                            '.muf 0x%X : { *(.text.muf) *(.muf.data) *(.muf.bss) BYTE(0) } '
                            '.m 0x%X : { *(.entry) *(.text*) *(.rodata*) *(.data*) *(.bss*) *(COMMON) BYTE(0) } '
                            '/DISCARD/ : { *(.note*) *(.comment) *(.eh_frame) } }\n' % (CHEAT_FAR, MUF_VA, CHEAT_VA))
        subprocess.check_call(['ld', '-m', 'elf_i386', '-T', ld, '--build-id=none', '-e', '0x%X' % CHEAT_VA, o, '-o', elf])
        parts = []
        for sec in ('.m', '.far', '.muf', '.exp'):
            subprocess.check_call(['objcopy', '-O', 'binary', '-j', sec, elf, out])
            parts.append(open(out, 'rb').read())
        sym = {f[2]: int(f[0], 16) for f in (l.split() for l in subprocess.check_output(['nm', elf], text=True).splitlines()) if len(f) == 3}
        return parts[0], parts[1], parts[2], parts[3], sym


def compile_counter():
    """counter.c -> flat binary linked at CNT_VA, variables included."""
    import os, subprocess, tempfile
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'counter.c')
    with tempfile.TemporaryDirectory() as t:
        o, elf, out, ld = (os.path.join(t, n) for n in ('n.o', 'n.elf', 'n.bin', 'n.ld'))
        subprocess.check_call(['gcc', '-m32', '-Os', '-ffreestanding', '-fno-pic', '-fno-pie', '-fno-stack-protector', '-fno-builtin',
                               '-fno-asynchronous-unwind-tables', '-fno-tree-loop-distribute-patterns', '-fcf-protection=none',
                               '-march=pentium3', '-mfpmath=387', '-mno-sse', '-mno-mmx', '-mpreferred-stack-boundary=2',
                               '-fno-math-errno', '-Wall', '-Werror', '-c', src, '-o', o])
        open(ld, 'w').write('SECTIONS { .m 0x%X : { *(.entry) *(.text*) *(.rodata*) *(.data*) *(.bss*) *(COMMON) BYTE(0) } '
                            '/DISCARD/ : { *(.note*) *(.comment) *(.eh_frame) } }\n' % CNT_VA)
        subprocess.check_call(['ld', '-m', 'elf_i386', '-T', ld, '--build-id=none', '-e', '0x%X' % CNT_VA, o, '-o', elf])
        subprocess.check_call(['objcopy', '-O', 'binary', '-j', '.m', elf, out])
        sym = {f[2]: int(f[0], 16) for f in (l.split() for l in subprocess.check_output(['nm', elf], text=True).splitlines()) if len(f) == 3}
        return open(out, 'rb').read(), sym


def compile_saves():
    """saves.c -> flat binary linked at SAVE_VA (variables included). Returns (bytes, {symbol: address})."""
    import os, subprocess, tempfile
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'saves.c')
    with tempfile.TemporaryDirectory() as t:
        o, elf, out, ld = (os.path.join(t, n) for n in ('s.o', 's.elf', 's.bin', 's.ld'))
        subprocess.check_call(['gcc', '-m32', '-Os', '-ffreestanding', '-fno-pic', '-fno-pie', '-fno-stack-protector', '-fno-builtin',
                               '-fno-asynchronous-unwind-tables', '-fno-tree-loop-distribute-patterns', '-fcf-protection=none',
                               '-march=pentium3', '-mfpmath=387', '-mno-sse', '-mno-mmx', '-mpreferred-stack-boundary=2',
                               '-fno-math-errno', '-Wall', '-Werror', '-c', src, '-o', o])
        open(ld, 'w').write('SECTIONS { .m 0x%X : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(COMMON) BYTE(0) } '
                            '/DISCARD/ : { *(.note*) *(.comment) *(.eh_frame) } }\n' % SAVE_VA)
        subprocess.check_call(['ld', '-m', 'elf_i386', '-T', ld, '--build-id=none', '-e', '0x%X' % SAVE_VA, o, '-o', elf])
        subprocess.check_call(['objcopy', '-O', 'binary', '-j', '.m', elf, out])
        sym = {f[2]: int(f[0], 16) for f in (l.split() for l in subprocess.check_output(['nm', elf], text=True).splitlines()) if len(f) == 3}
        return open(out, 'rb').read(), sym


WPN_BYTES = []


def compile_radar(res2):
    """radar.c -> flat binary linked at RADAR_VA (its variables included). Returns (bytes, {symbol: address})."""
    import os, subprocess, tempfile
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'radar.c')
    with tempfile.TemporaryDirectory() as t:
        o, elf, out, ld = (os.path.join(t, n) for n in ('r.o', 'r.elf', 'r.bin', 'r.ld'))
        subprocess.check_call(['gcc', '-m32', '-Os', '-ffreestanding', '-fno-pic', '-fno-pie', '-fno-stack-protector', '-fno-builtin',
                               '-fno-asynchronous-unwind-tables', '-fno-tree-loop-distribute-patterns', '-fcf-protection=none',
                               '-march=pentium3', '-mfpmath=387', '-mno-sse', '-mno-mmx', '-mpreferred-stack-boundary=2',
                               '-fno-math-errno', '-Wall', '-Werror', '-DRES2=0x%Xu' % res2, '-c', src, '-o', o])
        open(ld, 'w').write('SECTIONS { .wpn 0x%X : { *(.wpn.text) *(.wpn.data) *(.wpn.bss) BYTE(0) } '
                            '.m 0x%X : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(COMMON) BYTE(0) } '
                            '/DISCARD/ : { *(.note*) *(.comment) *(.eh_frame) } }\n' % (WPN_VA, RADAR_VA))
        subprocess.check_call(['ld', '-m', 'elf_i386', '-T', ld, '--build-id=none', '-e', 'radar_disc_stub',
                               '--defsym=game_set_sprite=0x1259C0', '--defsym=game_radar_sprite=0xA1AC2',
                               '--defsym=game_load_sprite=0x124FAF', '--defsym=game_icon_xlu=0x5ECDA0', '--defsym=game_icon_rect=0x5ECDD0',
                               '--defsym=game_sight=0x5DC92B', '--defsym=game_hud_draw=0x118232', '--defsym=game_arrow=0xA19B2', '--defsym=game_help_print=0x5DC7AE',
                               '--defsym=game_draw_rect=0x1259D5', '--defsym=game_set_state=0x1CE490', '--defsym=game_cal_text=0x5DBC31', '--defsym=game_cal_mark=0x5E3A2D', o, '-o', elf])
        subprocess.check_call(['objcopy', '-O', 'binary', '-j', '.wpn', elf, out + 'w'])
        WPN_BYTES[:] = [open(out + 'w', 'rb').read()]
        subprocess.check_call(['objcopy', '-O', 'binary', '-j', '.m', elf, out])
        sym = {f[2]: int(f[0], 16) for f in (l.split() for l in subprocess.check_output(['nm', elf], text=True).splitlines()) if len(f) == 3}
        return open(out, 'rb').read(), sym


def build(src, case=True, ammo=True, accel=True, stick=True, diag=False):
    d = add_section(bytearray(src))

    def off(va): return CR_RAW + (va - CR_VA)

    def patch(va, old, new, tag):
        o = off(va)
        assert bytes(d[o:o + len(old)]) == old, '%s: unexpected bytes at %08X: %s' % (
            tag, va, bytes(d[o:o + len(old)]).hex())
        assert len(new) <= len(old), tag
        d[o:o + len(old)] = new + b'\x90' * (len(old) - len(new))

    def place(va, blob, tag):
        o = off(va)
        assert not any(d[o:o + len(blob)]), '%s: free space not empty at %08X' % (tag, va)
        d[o:o + len(blob)] = blob

    def rdata_off(va):
        so = struct.unpack_from('<I', d, 0x120)[0] - XBE_BASE
        for i in range(struct.unpack_from('<I', d, 0x11C)[0]):
            _, sva, _, raw, rsize = struct.unpack_from('<5I', d, so + 56 * i)
            if sva <= va < sva + rsize: return raw + va - sva
        raise AssertionError(hex(va))

    def tpatch(va, old, new, tag):
        o = va - 0x10000          # .text: VA 0x12000 <-> raw 0x2000
        assert bytes(d[o:o + len(old)]) == old, '%s: unexpected bytes at %08X: %s' % (tag, va, bytes(d[o:o + len(old)]).hex())
        assert len(new) == len(old), tag
        d[o:o + len(old)] = new

    def jmp(va, target): return asm('jmp 0x%X' % target, va)

    def T(b):  # capital R renders with a stray mark in the game font; lowercase r is clean
        return b.replace(b'R', b'r') if case else b

    if True:
        # ---- Modern camera: the right stick no longer requests first-person look ----
        # The two stick reads feeding the free-look trigger (TheCamera update) go through stubs
        # that report "centred" when bit2 of RES is set, else tail-jump to the real accessors.
        for tag, va, tgt, old in (('X', 0x7D1B6, 0x947B4, 'e8f9750100'), ('Y', 0x7D1C0, 0x947E1, 'e81c760100')):
            stub = {'X': 0x5ECAC0, 'Y': 0x5ECAE0}[tag]
            place(stub, asm('test byte ptr [0x%X],4 ; je v ; xor eax,eax ; ret ; v: jmp 0x%X' % (FLG, tgt), stub), 'trigger ' + tag)
            tpatch(va, bytes.fromhex(old), asm('call 0x%X' % stub, va), 'trigger hook ' + tag)

        # ---- Modern camera stage 2: orbit the follow camera with the right stick ----
        # Hooked at the return of the mode-4 (follow ped) camera call in the camera dispatcher.
        # ebx = CCam*, [ebp-0x1C..0x14] = follow target (pivot), Source = +0x174, Front = +0x168.
        # View turns right for +X; camera goes down for +Y.  Flip SX/SY below if hardware disagrees.
        ORB, CST = 0x5ECB00, 0x5ECF20
        place(TENTH, struct.pack('<f', 0.1), 'speed step')
        SX, SY = 1.0, 1.0
        consts = struct.pack('<10f', 1.0 / 107.0, 0.05, 0.03, -0.12, 1.05, SX, SY, 1.0, -1.0, 0.01)
        place(CST, consts, 'orbit constants')
        C = dict(INV=CST, YAW=CST + 4, PIT=CST + 8, PMIN=CST + 12, PMAX=CST + 16, SX=CST + 20,
                 SY=CST + 24, ONE=CST + 28, NEG=CST + 32, EPS=CST + 36)
        CK = 0x5ECF60
        place(CK, struct.pack('<6f', 100.0, 0.05, 0.08, 10.0, 1.0 / (2 * math.pi), 2 * math.pi), 'camera tuning')
        CK2N = ['STEPK', 'RDELAY', 'MINSP', 'SPMAX', 'INVRUN', 'RK', 'OMAX', 'FMIN', 'FMAX', 'SQK', 'SQYAW', 'RDEC', 'WLO', 'WHI', 'INVWR', 'HDLY']
        CK2V = [0.12, 25.0, 0.02, 0.5, 1 / 0.09, 0.045, 0.035, 0.7, 1.6, 0.8, 0.35, 0.002, 1.75, 2.6, 1 / 0.85, 25.0]
        place(0x5ECF80, struct.pack('<%df' % len(CK2V), *CK2V), 'camera tuning 2')
        CK2 = {n: 0x5ECF80 + 4 * i for i, n in enumerate(CK2N)}
        orb = """
            test byte ptr [0x%(RES)X],4
            jne L_go
            mov dword ptr [0x%(TH)X],0
            mov dword ptr [0x%(VALID)X],0
            mov dword ptr [0x%(RMAX)X],0
            jmp 0x730F9
          L_go:
            pushfd
            pushad
            sub esp,0x80
            ; ---- follow camera just (re)started (left a vehicle, helicopter, scope): no stale distance or azimuth ----
            cmp dword ptr [0x600FA0],0
            jne L_cont
            mov dword ptr [0x600F94],0x43160000
            mov dword ptr [0x%(VALID)X],0
          L_cont:
            call 0x947B4
            movsx eax,ax
            mov [esp+0x40],eax
            call 0x947E1
            movsx eax,ax
            mov [esp+0x44],eax
            ; ---- deadzone (20/127) and normalise both axes ----
            mov eax,[esp+0x40]
            mov ecx,eax
            sar ecx,31
            xor eax,ecx
            sub eax,ecx
            sub eax,20
            jg L_axok
            xor eax,eax
          L_axok:
            xor eax,ecx
            sub eax,ecx
            cvtsi2ss xmm0,eax
            mulss xmm0,[0x%(INV)X]
            movss [esp+0x48],xmm0
            mov eax,[esp+0x44]
            mov ecx,eax
            sar ecx,31
            xor eax,ecx
            sub eax,ecx
            sub eax,20
            jg L_ayok
            xor eax,eax
          L_ayok:
            xor eax,ecx
            sub eax,ecx
            cvtsi2ss xmm0,eax
            mulss xmm0,[0x%(INV)X]
            movss [esp+0x4C],xmm0
            ; ---- idle recentre: after ~2 s without right-stick input ease the vertical offset back to 0 ----
            mov eax,[esp+0x48]
            or eax,[esp+0x4C]
            add eax,eax
            jne L_stk
            movss xmm0,[0x%(IDLE)X]
            addss xmm0,[0x373954]
            movss [0x%(IDLE)X],xmm0
            comiss xmm0,[0x%(IDLET)X]
            jbe L_idl
            movss xmm1,[0x373954]
            mulss xmm1,[0x%(EASEK)X]
            minss xmm1,[0x%(ONE)X]
            movss xmm3,[0x%(TH)X]
            mulss xmm1,xmm3
            subss xmm3,xmm1
            movss [0x%(TH)X],xmm3
            mov eax,[0x%(TH)X]
            and eax,0x7FFFFFFF
            cmp eax,0x3B03126F
            jae L_idl
            mov dword ptr [0x%(TH)X],0
            jmp L_idl
          L_stk:
            mov dword ptr [0x%(IDLE)X],0
          L_idl:
            ; ---- angular deltas (time-step scaled) ----
            movss xmm2,[0x373954]
            movzx eax,byte ptr [0x%(SPDB)X]
            cvtsi2ss xmm3,eax
            mulss xmm3,[0x%(TENTH)X]
            movss xmm0,[esp+0x48]
            mulss xmm0,[0x%(YAW)X]
            mulss xmm0,xmm2
            mulss xmm0,xmm3
            mulss xmm0,[0x%(SX)X]
            movss [esp+0x00],xmm0
            movss xmm1,[esp+0x4C]
            mulss xmm1,[0x%(PIT)X]
            mulss xmm1,xmm2
            mulss xmm1,xmm3
            mulss xmm1,[0x%(SY)X]
            movss [esp+0x04],xmm1
            ; ---- v = Source - pivot ----
            movss xmm0,[ebx+0x174]
            subss xmm0,[ebp-0x1C]
            movss [esp+0x08],xmm0
            movss xmm0,[ebx+0x178]
            subss xmm0,[ebp-0x18]
            movss [esp+0x0C],xmm0
            movss xmm0,[ebx+0x17C]
            subss xmm0,[ebp-0x14]
            movss [esp+0x10],xmm0
            ; ---- h^2, R ----
            fld dword ptr [esp+0x08]
            fmul st(0),st(0)
            fld dword ptr [esp+0x0C]
            fmul st(0),st(0)
            faddp st(1),st(0)
            fst dword ptr [esp+0x14]
            fld dword ptr [esp+0x10]
            fmul st(0),st(0)
            faddp st(1),st(0)
            fsqrt
            fstp dword ptr [esp+0x18]
            movss xmm0,[esp+0x18]
            comiss xmm0,[0x%(EPS)X]
            jbe L_done
            fld dword ptr [esp+0x14]
            fsqrt
            fstp dword ptr [esp+0x1C]
            ; ---- collision squeeze: R well below its recent maximum means the game is pushing the camera off a wall ----
            mov eax,dword ptr [0x43F530]
            cmp eax,dword ptr [0x600F90]
            je L_zsame
            mov dword ptr [0x600F90],eax
            mov dword ptr [0x600F94],0x43160000
          L_zsame:
            movss xmm0,[0x600F94]
            xorps xmm1,xmm1
            comiss xmm0,xmm1
            jbe L_zdone
            subss xmm0,[0x373954]
            movss [0x600F94],xmm0
            movss xmm0,[esp+0x18]
            movss [0x%(RMAX)X],xmm0
          L_zdone:
            movss xmm0,[esp+0x18]
            movss xmm1,[0x%(RMAX)X]
            comiss xmm0,xmm1
            jae L_rup
            movss xmm2,[0x373954]
            mulss xmm2,[0x%(RDEC)X]
            minss xmm2,[0x%(ONE)X]
            subss xmm1,xmm0
            mulss xmm1,xmm2
            movss xmm3,[0x%(RMAX)X]
            subss xmm3,xmm1
            movss [0x%(RMAX)X],xmm3
            jmp L_rdone
          L_rup:
            movss [0x%(RMAX)X],xmm0
          L_rdone:
            movss xmm1,[0x%(RMAX)X]
            mulss xmm1,[0x%(SQK)X]
            xor eax,eax
            comiss xmm1,xmm0
            seta al
            mov [esp+0x50],eax
            cmp eax,0
            je L_nosq
            ; slowed against a wall, but a stick held right over goes at full speed: SQYAW at half over, 1 at 95%%
            movss xmm0,[esp+0x48]
            xorps xmm2,xmm2
            subss xmm2,xmm0
            maxss xmm0,xmm2
            sub esp,8
            mov dword ptr [esp],0x3F000000
            mov dword ptr [esp+4],0x3FB8E38E
            subss xmm0,[esp]
            mulss xmm0,[esp+4]
            add esp,8
            addss xmm0,[0x%(SQYAW)X]
            maxss xmm0,[0x%(SQYAW)X]
            minss xmm0,[0x%(ONE)X]
            mulss xmm0,[esp+0x00]
            movss [esp+0x00],xmm0
          L_nosq:
            ; ---- player velocity from the pivot ----
            movss xmm0,[ebp-0x1C]
            subss xmm0,[0x%(PPX)X]
            movss xmm1,[ebp-0x18]
            subss xmm1,[0x%(PPY)X]
            movss [esp+0x5C],xmm0
            movss [esp+0x60],xmm1
            movss xmm2,[ebp-0x1C]
            movss [0x%(PPX)X],xmm2
            movss xmm2,[ebp-0x18]
            movss [0x%(PPY)X],xmm2
            ; ---- elevation phi (clamped) and azimuth theta ----
            fld dword ptr [esp+0x10]
            fld dword ptr [esp+0x1C]
            fpatan
            fstp dword ptr [esp+0x38]
            movss xmm0,[0x%(TH)X]
            subss xmm0,[esp+0x04]
            addss xmm0,[esp+0x38]
            minss xmm0,[0x%(PMAX)X]
            maxss xmm0,[0x%(PMIN)X]
            movss [esp+0x20],xmm0
            subss xmm0,[esp+0x38]
            movss [0x%(TH)X],xmm0
            fld dword ptr [esp+0x0C]
            fld dword ptr [esp+0x08]
            fpatan
            cmp dword ptr [esp+0x50],0
            jne L_nosm
            cmp dword ptr [0x%(VALID)X],0
            je L_nosm
            movss xmm0,[0x373954]
            comiss xmm0,[0x%(DTMAX)X]
            ja L_nosm
            ; ---- azimuth: small per-frame steps (the game's own follow) pass untouched; big snaps are spread out ----
            fld st(0)
            fsub dword ptr [0x%(PREV)X]
            fld st(0)
            fmul dword ptr [0x%(INV2PI)X]
            frndint
            fmul dword ptr [0x%(TWOPI)X]
            fsubp st(1),st(0)
            fstp dword ptr [esp+0x54]
            mov eax,[esp+0x54]
            and eax,0x7FFFFFFF
            mov [esp+0x58],eax
            movss xmm0,[esp+0x58]
            movss xmm1,[0x373954]
            mulss xmm1,[0x%(STEPK)X]
            comiss xmm0,xmm1
            jbe L_step
            movss xmm0,[0x373954]
            mulss xmm0,[0x%(KSM)X]
            minss xmm0,[0x%(ONE)X]
            movss [esp+0x3C],xmm0
            fstp st(0)
            fld dword ptr [esp+0x54]
            fmul dword ptr [esp+0x3C]
            fadd dword ptr [0x%(PREV)X]
            jmp L_small
          L_step:
            ; ---- Camera Follow: take only part of the game's own follow step (not while it is deliberately recentring) ----
            cmp byte ptr [ebx+4],0
            jne L_small
            movzx eax,byte ptr [0x%(FOLB)X]
            test eax,eax
            jne L_f1
            mov eax,6
          L_f1:
            cvtsi2ss xmm0,eax
            mulss xmm0,[0x%(TENTH)X]
            movss [esp+0x3C],xmm0
            fstp st(0)
            fld dword ptr [esp+0x54]
            fmul dword ptr [esp+0x3C]
            fadd dword ptr [0x%(PREV)X]
          L_small:
            ; ---- recentre behind the direction of travel; faster the more the player runs towards the camera, and when sprinting ----
            movss xmm0,[0x%(IDLE)X]
            comiss xmm0,[0x%(RDELAY)X]
            jbe L_nosm
            fld dword ptr [esp+0x5C]
            fmul st(0),st(0)
            fld dword ptr [esp+0x60]
            fmul st(0),st(0)
            faddp st(1),st(0)
            fsqrt
            fdiv dword ptr [0x373954]
            fstp dword ptr [esp+0x64]
            movss xmm0,[esp+0x64]
            comiss xmm0,[0x%(MINSP)X]
            jbe L_nosm
            comiss xmm0,[0x%(SPMAX)X]
            ja L_nosm
            fld dword ptr [esp+0x60]
            fchs
            fld dword ptr [esp+0x5C]
            fchs
            fpatan
            fsub st(0),st(1)
            fld st(0)
            fmul dword ptr [0x%(INV2PI)X]
            frndint
            fmul dword ptr [0x%(TWOPI)X]
            fsubp st(1),st(0)
            fst dword ptr [esp+0x68]
            mov eax,[esp+0x68]
            and eax,0x7FFFFFFF
            mov [esp+0x6C],eax
            movss xmm1,[esp+0x6C]
            movss xmm3,[0x%(ONE)X]
            cmp dword ptr [0x600FA4],0
            je L_nolat
            movss xmm4,[0x600FC0]
            addss xmm4,[0x373954]
            movss [0x600FC0],xmm4
            comiss xmm4,[0x%(HDLY)X]
            ja L_w1
          L_nolat:
            comiss xmm1,[0x%(WLO)X]
            jbe L_w1
            movss xmm3,[0x%(WHI)X]
            subss xmm3,xmm1
            mulss xmm3,[0x%(INVWR)X]
            xorps xmm4,xmm4
            maxss xmm3,xmm4
          L_w1:
            movss xmm2,[esp+0x64]
            mulss xmm2,[0x%(INVRUN)X]
            maxss xmm2,[0x%(FMIN)X]
            minss xmm2,[0x%(FMAX)X]
            movss xmm4,xmm1
            mulss xmm4,[0x%(RK)X]
            movss xmm5,[0x%(OMAX)X]
            mulss xmm5,xmm2
            minss xmm4,xmm5
            mulss xmm4,xmm3
            movzx eax,byte ptr [0x%(FOLB)X]
            test eax,eax
            jne L_f2
            mov eax,6
          L_f2:
            cvtsi2ss xmm5,eax
            mulss xmm5,[0x%(TENTH)X]
            mulss xmm4,xmm5
            mulss xmm4,[0x373954]
            minss xmm4,xmm1
            movss [esp+0x70],xmm4
            mov eax,[esp+0x68]
            and eax,0x80000000
            xor [esp+0x70],eax
            fstp st(0)
            fadd dword ptr [esp+0x70]
          L_nosm:
            fsub dword ptr [esp+0x00]
            fst dword ptr [0x%(PREV)X]
            mov dword ptr [0x%(VALID)X],1
            fstp dword ptr [esp+0x24]
            ; ---- sin/cos ----
            fld dword ptr [esp+0x24]
            fsincos
            fstp dword ptr [esp+0x28]
            fstp dword ptr [esp+0x2C]
            mov eax,[esp+0x28]
            mov dword ptr [0x600FA8],eax
            mov eax,[esp+0x2C]
            mov dword ptr [0x600FAC],eax
            mov dword ptr [0x600FA0],4
            fld dword ptr [esp+0x20]
            fsincos
            fstp dword ptr [esp+0x30]
            fstp dword ptr [esp+0x34]
            ; ---- v' = R*(cphi*cth, cphi*sth, sphi) ----
            movss xmm0,[esp+0x18]
            movss xmm1,xmm0
            mulss xmm1,[esp+0x30]
            movss xmm2,xmm1
            mulss xmm2,[esp+0x28]
            movss xmm3,xmm1
            mulss xmm3,[esp+0x2C]
            movss xmm4,xmm0
            mulss xmm4,[esp+0x34]
            ; ---- Source = pivot + v' ----
            movss xmm5,[ebp-0x1C]
            addss xmm5,xmm2
            movss [ebx+0x174],xmm5
            movss xmm5,[ebp-0x18]
            addss xmm5,xmm3
            movss [ebx+0x178],xmm5
            movss xmm5,[ebp-0x14]
            addss xmm5,xmm4
            movss [ebx+0x17C],xmm5
            ; ---- Front = -v'/R ----
            movss xmm6,[0x%(NEG)X]
            divss xmm6,xmm0
            mulss xmm2,xmm6
            movss [ebx+0x168],xmm2
            mulss xmm3,xmm6
            movss [ebx+0x16C],xmm3
            mulss xmm4,xmm6
            movss [ebx+0x170],xmm4
          L_done:
            add esp,0x80
            popad
            popfd
            jmp 0x730F9""" % dict(FOLB=FOLB, RES=FLG, SPDB=SPDB, TENTH=TENTH, TH=0x600F00, IDLE=0x600F60, PREV=0x600F64, VALID=0x600F68, RMAX=0x600F74, PPX=0x600F6C, PPY=0x600F70,
                                **CK2,
                                IDLET=CK, EASEK=CK + 4, KSM=CK + 8, DTMAX=CK + 12, INV2PI=CK + 16, TWOPI=CK + 20, **C)
        orb = '\n'.join(l for l in orb.split('\n') if not l.strip().startswith(';'))
        tpatch(0x72F4A, bytes.fromhex('e9aa010000'), asm('jmp 0x%X' % ORB, 0x72F4A), 'orbit hook')



    if ammo:
        # ---- HUD ammo count: centre it directly under the weapon icon, whatever the resolution / aspect / calibration ----
        # The icon is drawn by one of two calls (centre-based quad 0x10324C at 0x118E99, or rect quad 0x125169 at 0x118FB4).
        # Two small stubs record the icon's real on-screen centre X and bottom Y; the ammo print at 0x11916C then uses them,
        # so the text always follows the icon (including HUD scale / offset set in the calibration screen).
        AMMO, ISA, ISB, ADX, AGAP, AONE = 0x5ECB10, 0x5ECDA0, 0x5ECDD0, 0x5ECFD0, 0x5ECFD4, 0x5ECFD8
        ICX, ICB, ICV = 0x600F78, 0x600F7C, 0x600F80
        AMMO_GAP = -23.0 / 6.0                # HUD units (the rim ends where the stock frame does). The digits sit about 5 px down inside their glyph cell, so a
        #                                       negative gap puts their top 3 px under the icon at 720p, just clear of the rim
        place(ADX, struct.pack('<3f', 0.0, AMMO_GAP, 1.0), 'ammo constants')
        place(ISA, asm("""
            movss [0x%X],xmm1
            movss xmm0,[esp+4]
            addss xmm0,[esp+0x10]
            movss [0x%X],xmm0
            mov dword ptr [0x%X],1
            jmp 0x10324C""" % (ICX, ICB, ICV), ISA), 'icon capture A')
        place(ISB, asm("""
            movss xmm0,[eax]
            addss xmm0,[eax+8]
            mulss xmm0,[0x2B37F0]
            movss [0x%X],xmm0
            movss xmm0,[eax+4]
            maxss xmm0,[eax+0xC]
            movss [0x%X],xmm0
            mov dword ptr [0x%X],1
            jmp 0x125169""" % (ICX, ICB, ICV), ISB), 'icon capture B')
        am = """
            cmp dword ptr [0x%X],0
            je L_stock
            mov dword ptr [0x%X],0
            push dword ptr [0x518618]
            mov ecx,[0x5D408C]
            cmp ecx,7
            ja L_g1
            mov ecx,[ecx*4+0x5DA980]
            cmp dword ptr [0x5D4FF0],0
            je L_p
            mov ecx,0x5D4C78
          L_p:
            movzx ecx,byte ptr [ecx+4]
            shr ecx,4
            je L_g1
            movss xmm2,[ecx*4+0x5DA940]
            jmp L_h
          L_g1:
            movss xmm2,[0x%X]
          L_h:
            cvtsi2ss xmm0,dword ptr [0x2C0908]
            mulss xmm0,[0x2B3990]
            mulss xmm0,xmm2
            mulss xmm0,[0x%X]
            addss xmm0,[0x%X]
            movss xmm1,[0x%X]
            sub esp,8
            movss [esp],xmm1
            movss [esp+4],xmm0
            call 0x114B84
            cvtsi2ss xmm0,dword ptr [0x2C090C]
            movss [0x518618],xmm0
            call 0x5DC0B9
            add esp,8
            call 0x114BBA
            pop dword ptr [0x518618]
            ret
          L_stock:
            jmp 0x5DC0B9""" % (ICV, ICV, AONE, AGAP, ICB, ICX)
        place(AMMO, asm(am, AMMO), 'ammo centre')
        tpatch(0x118E99, asm('call 0x10324C', 0x118E99), asm('call 0x%X' % ISA, 0x118E99), 'icon hook A')
        tpatch(0x118FB4, asm('call 0x125169', 0x118FB4), asm('call 0x%X' % ISB, 0x118FB4), 'icon hook B')
        tpatch(0x11916C, asm('call 0x5DC0B9', 0x11916C), asm('call 0x%X' % AMMO, 0x11916C), 'ammo hook')

        # ---- Calibration screen: the mock HUD draws its own sample "90-30" right-aligned at a fixed offset from the icon box.
        # Replace that placement: centre the sample under the sample icon box (same rule as the live HUD).
        CAL, CGAP = 0x5ECE20, 0x5ECFDC
        place(CGAP, struct.pack('<f', AMMO_GAP), 'calibration ammo gap')
        cal = """
            mov eax,9
            call 0x5DEB8F
            fst dword ptr [ebp-0x1E8]
            movss xmm2,[ebp-0x1E8]
            movss xmm3,[ebp-0x1D0]
            mulss xmm3,[0x2B3AC8]
            test esi,esi
            je L_vec
            movss xmm3,[ebp-0x1E0]
            mulss xmm3,[0x2B37F0]
          L_vec:
            mulss xmm3,xmm2
            xor ecx,ecx
            xor edx,edx
          L_w:
            movzx eax,byte ptr [edx+0x5E8AC6]
            test eax,eax
            je L_d
            sub eax,0x20
            movsx eax,word ptr [eax*2+0x2C4A7C]
            add ecx,eax
            inc edx
            jmp L_w
          L_d:
            cvtsi2ss xmm0,ecx
            mulss xmm0,xmm3
            mulss xmm0,[0x2B37F0]
            movss xmm1,[ebp-0x1F8]
            mulss xmm1,[0x2B37F0]
            addss xmm1,[ebp-0x1EC]
            addss xmm1,xmm0
            movss [ebp-0x1DC],xmm1
            movss xmm0,[ebp-0x1D0]
            mulss xmm0,xmm2
            mulss xmm0,[0x%X]
            addss xmm0,[ebp-0x1F0]
            addss xmm0,[ebp-0x1F4]
            movss [ebp-0x1E8],xmm0
            test esi,esi
            jmp 0x5E4AEE""" % CGAP
        place(CAL, asm(cal, CAL), 'calibration ammo stub')
        patch(0x5E4A9E, bytes.fromhex('b809000000'), jmp(0x5E4A9E, CAL), 'calibration ammo hook')


    if accel:
        # ---- Calibration: position nudges ramp up the longer a direction is held ----
        # The L/R handler at 5E5F15 does  edi = +-1 * step (step 2, or 1 in fine mode)  and stores it at [ebp-0x38].
        # ACC keeps a hold timer (TSC based; a gap > ~0.6 s or a direction change resets it) and after 1 s of
        # holding multiplies the step by 1 + (extra seconds), capped by the hold clamp (about 5x).
        ACC, LAST, DIRV, HOLD = 0x5EC4C0, 0x600F20, 0x600F24, 0x600F28
        acc = """
            push eax
            push ecx
            push edx
            rdtsc
            mov ecx,eax
            sub ecx,[0x%(LAST)X]
            mov [0x%(LAST)X],eax
            cmp edi,[0x%(DIRV)X]
            jne L_reset
            cmp ecx,0x1A000000
            ja L_reset
            mov eax,[0x%(HOLD)X]
            add eax,ecx
            jc L_cap
            cmp eax,0xF0000000
            jbe L_st
          L_cap:
            mov eax,0xF0000000
          L_st:
            mov [0x%(HOLD)X],eax
            jmp L_mul
          L_reset:
            mov [0x%(DIRV)X],edi
            xor eax,eax
            mov [0x%(HOLD)X],eax
          L_mul:
            mov ecx,1
            sub eax,733333333
            jbe L_apply
            xor edx,edx
            mov ecx,733333333
            div ecx
            lea ecx,[eax+1]
          L_apply:
            mov edx,[esp]
            imul edx,ecx
            imul edi,edx
            mov [ebp-0x38],edi
            pop edx
            pop ecx
            pop eax
            ret""" % dict(LAST=LAST, DIRV=DIRV, HOLD=HOLD)
        place(ACC, asm(acc, ACC), 'hold accel')
        patch(0x5E5F15, bytes.fromhex('0faffa897dc8'), asm('call 0x%X' % ACC, 0x5E5F15) + b'\x90', 'hold accel hook')

    if stick:
        # ---- Left-stick diagonal fix (DS4 / adapters whose gate is not fully circular) ----
        # The pad fillers (93AA2 and 93E51) store the left stick as slot0 = X, slot1 = -Y (-128..127).
        # After the Y store a radial boost is applied: inside KNEE nothing changes (walking stays precise),
        # between KNEE and FULL the magnitude is stretched so ~105/127 reads as 127, and >=127 is untouched
        # (a real Xbox pad is unaffected).  Direction is preserved.
        CMN, STA, STB = 0x5EC749, 0x5EC890, 0x5EC8A8
        KC = 0x5EC8C0
        def _nc(t): return '\n'.join(l for l in t.split('\n') if not l.strip().startswith(';'))
        def cmx(a):
            Kc = a['STKC']
            return _nc("""
            push ecx
            push edx
            sub esp,0x70
            movups [esp],xmm0
            movups [esp+0x10],xmm1
            movups [esp+0x20],xmm2
            movups [esp+0x30],xmm3
            movups [esp+0x40],xmm4
            movups [esp+0x50],xmm5
            movups [esp+0x60],xmm6
            test byte ptr [0x%(FL)X],8
            je L_done
            movsx ecx,word ptr [eax]
            movsx edx,word ptr [eax+2]
            cvtsi2ss xmm0,ecx
            cvtsi2ss xmm1,edx
            movaps xmm2,xmm0
            mulss xmm2,xmm2
            movaps xmm3,xmm1
            mulss xmm3,xmm3
            addss xmm2,xmm3
            sqrtss xmm2,xmm2
            comiss xmm2,[0x%(K)X]
            jbe L_done
            comiss xmm2,[0x%(F)X]
            jae L_s2
            ; stage 1: stretch a weak gate so the rim reads full
            movaps xmm3,xmm2
            subss xmm3,[0x%(K)X]
            mulss xmm3,[0x%(G)X]
            addss xmm3,[0x%(K)X]
            minss xmm3,[0x%(F)X]
            movaps xmm4,xmm3
            divss xmm4,xmm2
            mulss xmm0,xmm4
            mulss xmm1,xmm4
            movaps xmm2,xmm3
          L_s2:
            ; stage 2: near the rim push the dominant axis to full (circular gate -> square gate), so a
            ; DualShock-style diagonal (~90,90) reaches 127 on both axes
            movaps xmm3,xmm2
            divss xmm3,[0x%(F)X]
            subss xmm3,[0x%(R0)X]
            xorps xmm4,xmm4
            comiss xmm3,xmm4
            jbe L_store
            mulss xmm3,[0x%(IW)X]
            minss xmm3,[0x%(ONE)X]
            movaps xmm4,xmm0
            mulss xmm4,[0x%(NEG)X]
            maxss xmm4,xmm0
            movaps xmm5,xmm1
            mulss xmm5,[0x%(NEG)X]
            maxss xmm5,xmm1
            maxss xmm4,xmm5
            comiss xmm4,[0x%(F)X]
            jae L_store
            movss xmm6,[0x%(F)X]
            divss xmm6,xmm4
            subss xmm6,[0x%(ONE)X]
            mulss xmm6,xmm3
            addss xmm6,[0x%(ONE)X]
            mulss xmm0,xmm6
            mulss xmm1,xmm6
            minss xmm0,[0x%(F)X]
            minss xmm1,[0x%(F)X]
            maxss xmm0,[0x%(NF)X]
            maxss xmm1,[0x%(NF)X]
          L_store:
            cvtss2si ecx,xmm0
            cvtss2si edx,xmm1
            mov [eax],cx
            mov [eax+2],dx
          L_done:
            ; ---- hold the running direction while the follow camera swings behind ----
            cmp eax,0x441070
            jne H_out
            cmp dword ptr [0x600FA0],0
            je H_off
            dec dword ptr [0x600FA0]
            cmp dword ptr [0x600F60],0
            je H_off
            ; locked on or firing (shoulder 1 / circle): leave the controls and camera alone
            cmp word ptr [eax+8],0
            jne H_off
            cmp word ptr [eax+0xC],0
            jne H_off
            cmp word ptr [eax+0x22],0
            jne H_off
            movsx ecx,word ptr [eax]
            movsx edx,word ptr [eax+2]
            neg edx
            cvtsi2ss xmm0,ecx
            cvtsi2ss xmm1,edx
            movaps xmm2,xmm0
            mulss xmm2,xmm2
            movaps xmm3,xmm1
            mulss xmm3,xmm3
            addss xmm2,xmm3
            sqrtss xmm2,xmm2
            comiss xmm2,[0x%(H)X]
            jbe H_off
            cmp dword ptr [0x600FA4],0
            je H_try
            movaps xmm3,xmm0
            mulss xmm3,[0x600FB8]
            movaps xmm4,xmm1
            mulss xmm4,[0x600FBC]
            addss xmm3,xmm4
            movaps xmm4,xmm2
            mulss xmm4,[0x%(HKEEP)X]
            comiss xmm3,xmm4
            jae H_rot
          H_try:
            xorps xmm3,xmm3
            subss xmm3,xmm1
            movaps xmm4,xmm2
            mulss xmm4,[0x%(HCONE)X]
            comiss xmm3,xmm4
            jb H_off
            mov dword ptr [0x600FA4],1
            mov dword ptr [0x600FC0],0
            movaps xmm3,xmm0
            divss xmm3,xmm2
            movss [0x600FB8],xmm3
            movaps xmm3,xmm1
            divss xmm3,xmm2
            movss [0x600FBC],xmm3
            mov ecx,dword ptr [0x600FA8]
            mov dword ptr [0x600FB0],ecx
            mov ecx,dword ptr [0x600FAC]
            mov dword ptr [0x600FB4],ecx
          H_rot:
            movss xmm3,[0x600FB0]
            mulss xmm3,[0x600FA8]
            movss xmm4,[0x600FB4]
            mulss xmm4,[0x600FAC]
            addss xmm3,xmm4
            movss xmm4,[0x600FB4]
            mulss xmm4,[0x600FA8]
            movss xmm5,[0x600FB0]
            mulss xmm5,[0x600FAC]
            subss xmm4,xmm5
            movaps xmm5,xmm0
            mulss xmm5,xmm3
            movaps xmm6,xmm1
            mulss xmm6,xmm4
            subss xmm5,xmm6
            mulss xmm0,xmm4
            mulss xmm1,xmm3
            addss xmm0,xmm1
            xorps xmm1,xmm1
            subss xmm1,xmm5
            maxss xmm1,xmm5
            xorps xmm2,xmm2
            subss xmm2,xmm0
            maxss xmm2,xmm0
            maxss xmm1,xmm2
            comiss xmm1,[0x%(F)X]
            jbe H_put
            movss xmm2,[0x%(F)X]
            divss xmm2,xmm1
            mulss xmm5,xmm2
            mulss xmm0,xmm2
          H_put:
            cvtss2si ecx,xmm5
            cvtss2si edx,xmm0
            neg edx
            mov word ptr [eax],cx
            mov word ptr [eax+2],dx
            jmp H_out
          H_off:
            mov dword ptr [0x600FA4],0
          H_out:
            movups xmm0,[esp]
            movups xmm1,[esp+0x10]
            movups xmm2,[esp+0x20]
            movups xmm3,[esp+0x30]
            movups xmm4,[esp+0x40]
            movups xmm5,[esp+0x50]
            movups xmm6,[esp+0x60]
            add esp,0x70
            pop edx
            pop ecx
            ret""" % dict(K=Kc, F=Kc + 4, G=Kc + 8, R0=Kc + 12, IW=Kc + 16, ONE=Kc + 20, NEG=Kc + 24, NF=Kc + 28, FL=FLG, H=Kc + 32, HKEEP=Kc + 36, HCONE=Kc + 40))
        def dzf(a):   # 0x189FE1: the pad code uses a 0.6 dead zone until every stick direction has been pushed past 0.6
            # ("calibration"), then 0.25.  With Deadzone Fix on, always use the calibrated dead zone (no warm-up).
            return ('test byte ptr [0x%X],8\njne L_b\nmovss xmm1,[0x3D0184]\nL_b:\njmp 0x189FE9' % FLG)
        STK_DEFER = True
        place(STA, asm('mov [edi+0x1a],ax ; lea eax,[edi+0x18] ; call 0x%X ; jmp 0x18928B' % CMN, STA), 'stick stub A')
        place(STB, asm('mov [ebx+0x1a],ax ; lea eax,[ebx+0x18] ; call 0x%X ; jmp 0x189B3D' % CMN, STB), 'stick stub B')
        tpatch(0x93AA2, bytes.fromhex('6689471a' 'e8') + asm('call 0x18928B', 0x93AA6)[1:], asm('call 0x%X' % STA, 0x93AA2) + b'\x90' * 4, 'stick hook A')
        tpatch(0x93E51, bytes.fromhex('66894 31a'.replace(' ', '') + 'e8') + asm('call 0x189B3D', 0x93E55)[1:], asm('call 0x%X' % STB, 0x93E51) + b'\x90' * 4, 'stick hook B')

    if case:
        import re as _re
        skip = ('Mode=', 'Routes=', 'Error=', '.ini', '.img', '.dir', 'CrystalHD', 'CrystalMatches', 'D:', 'models',
                'anim', 'RT move', '.xbe')
        n_case = 0
        for lo, hi in ((0x5DA1E0, 0x5DB200), (0x5DCC00, 0x5DCDB0), (0x5E8D00, 0x5E9100)):
            region = bytes(d[off(lo):off(hi)])
            for mt in _re.finditer(rb"[A-Za-z0-9 :/&,'.\-]{3,}\x00", region):
                t = mt.group()[:-1]
                if b'R' not in t or any(k.encode() in t for k in skip) or t == b'TIME':
                    continue
                o = off(lo) + mt.start()
                d[o:o + len(t)] = t.replace(b'R', b'r')
                n_case += 1
        assert n_case > 15, n_case
        print('case fix: %d strings changed' % n_case)


    # ====================================================================================
    # Options block in CrystalHD.ini, loader / saver, Crystal Config rows, boot hook
    # ====================================================================================
    TPL_TXT = (b'[Crystal]\r\n'
               b'; Frame rate. 0 = 30 FPS (stock), 1 = 60 FPS.\r\n'
               b'; Also set in Crystal Config > Frame Rate.\r\n'
               b'Fps60=0\r\n'
               b'; Camera mode. 0 = Vanilla (stock right-stick aim),\r\n'
               b'; 1 = Modern (free orbit camera, no pseudo first-person look).\r\n'
               b'ModernCamera=1\r\n'.replace(b'=1', b'=0') +
               b'; Modern camera turn speed in percent: 030 to 270, steps of 10.\r\n'
               b'; 100 = normal. Also set in Crystal Config > Camera Speed.\r\n'
               b'CameraSpeed=100\r\n'
               b'; Modern camera follow while you move: 01 (loose) to 10 (tight).\r\n'
               b'CameraFollow=06\r\n'
               b'; Field of view for normal play: 70 (stock) to 90.\r\n'
               b'Fov=70\r\n'
               b'; Render distance in percent: 100 (stock) to 200, steps of 10.\r\n'
               b'; Also set in Crystal Config > World.\r\n'
               b'RenderDistance=100\r\n'
               b'; Pedestrian density in percent: 000 to 200, steps of 25. 100 = stock.\r\n'
               b'; Also set in Crystal Config > World.\r\n'
               b'PedDensity=100\r\n'
               b'; Traffic density in percent: 000 to 200, steps of 25. 100 = stock.\r\n'
               b'; Also set in Crystal Config > World.\r\n'
               b'TrafficDensity=100\r\n'
               b'; Motion trails. 0 = off, 1 = on. Also set in Crystal Config > Graphics.\r\n'
               b'Trails=1\r\n'
               b'; HUD. 0 = off, 1 = on. Also set in Crystal Config > HUD.\r\n'
               b'Hud=1\r\n'
               b'; Radar. 0 = map and blips, 1 = blips only, 2 = off.\r\n'
               b'; Also set in Crystal Config > Radar.\r\n'
               b'Radar=0\r\n'
               b'; Deadzone fix. 1 = stretch weak diagonal stick input and use the\r\n'
               b'; calibrated dead zone from the start so pads that cannot reach full\r\n'
               b'; diagonal (DualShock 4 etc.) run instead of walk. Also set in Crystal Config.\r\n'
               b'DeadzoneFix=1\r\n')
    LEN = len(TPL_TXT)
    assert LEN <= 0x5C0
    D_FPS = TPL_TXT.index(b'Fps60=') + 6
    D_CAM = TPL_TXT.index(b'ModernCamera=') + 13
    D_SP = TPL_TXT.index(b'CameraSpeed=') + 12
    D_STK = TPL_TXT.index(b'DeadzoneFix=') + 12
    D_TRL = TPL_TXT.index(b'Trails=') + 7
    D_FOL = TPL_TXT.index(b'CameraFollow=') + 13
    D_FOV = TPL_TXT.index(b'\nFov=') + 5
    D_RD = TPL_TXT.index(b'\nRenderDistance=') + 16
    D_PD = TPL_TXT.index(b'\nPedDensity=') + 12
    D_TD = TPL_TXT.index(b'\nTrafficDensity=') + 16
    D_HUD = TPL_TXT.index(b'\nHud=') + 5
    D_RADAR = TPL_TXT.index(b'\nRadar=') + 7
    HUD_V, RADAR_V = 0x440E7A, 0x440E7C    # live values the renderer reads (the game starts them at on / 0 and never reloads them)
    BUF = 0x640           # [ebp-BUF] = block buffer in LOADOPT / SAVEOPT

    ZERO0 = ('xor eax,eax\nmov [ebp-0x24],eax\nmov [ebp-0x20],eax\nmov [ebp-0x1C],eax\n'
            'mov dword ptr [ebp-0x30],0x110010\nmov dword ptr [ebp-0x2C],0x5EC2D4\n'
            'mov dword ptr [ebp-0x3C],0xFFFFFFFD\nlea eax,[ebp-0x30]\nmov [ebp-0x38],eax\n'
            'mov dword ptr [ebp-0x34],0x40\n')

    def Z(a):   # NT object attributes zeroing + ANSI_STRING for the stock path T:\\CrystalHD.ini
        return ZERO0

    def open_call(access, share, attr, disp, opts):
        return ('push 0x%X\npush %d\npush %d\npush 0x%X\npush 0\nlea eax,[ebp-0x20]\npush eax\nlea eax,[ebp-0x3C]\npush eax\n'
                'push 0x%X\nlea eax,[ebp-0x24]\npush eax\ncall dword ptr [0x28DF68]\nor eax,[ebp-0x20]\njne L_fail\n'
                'mov ebx,[ebp-0x24]\ntest ebx,ebx\nje L_fail\n') % (opts, disp, share, attr, access)

    KEYLIST = [(b'Fps60=', 'bool', 2, 1), (b'ModernCamera=', 'bool', 4, 2), (b'DeadzoneFix=', 'bool', 8, 4), (b'CameraSpeed=', 'spd', 0, 8), (b'Trails=', 'bool', 16, 16), (b'CameraFollow=', 'num', (FOLB, 1, 10), 32), (b'Fov=', 'num', (FOVB, 70, 90), 64), (b'RenderDistance=', 'num', (RDB, 100, 200), 128), (b'PedDensity=', 'num', (PDB, 0, 200), 256), (b'TrafficDensity=', 'num', (TDB, 0, 200), 512), (b'Hud=', 'num', (HUD_V, 0, 1), 1024), (b'Radar=', 'num', (RADAR_V, 0, 2), 2048)]
    KEYS_BLOB = b''.join(k + b'\0' for k, *_ in KEYLIST)
    KEY_OFF = {}
    _o = 0
    for k, *_ in KEYLIST:
        KEY_OFF[k] = _o; _o += len(k) + 1

    def loadopt(a):
        CAP = 0x5D0
        t = ('push ebp\nmov ebp,esp\npush ebx\npush esi\npush edi\nsub esp,0x%X\n' % (BUF + 0x14)
             + 'mov byte ptr [0x%X],0x1E\nmov byte ptr [0x%X],10\n' % (FLG, SPDB)
             + 'mov byte ptr [0x%X],70\nmov byte ptr [0x%X],6\n' % (FOVB, FOLB)
             + 'mov byte ptr [0x%X],100\nmov byte ptr [0x%X],100\nmov byte ptr [0x%X],100\n' % (RDB, PDB, TDB)
             + 'mov byte ptr [0x%X],1\nmov dword ptr [0x%X],0\n' % (HUD_V, RADAR_V)) + Z(a) \
            + open_call(0x80100000, 1, 0x80, 1, 0x60)
        t += 'mov dword ptr [ebp-0x48],0\n'
        t += ('L_rd:\ncmp dword ptr [ebp-0x48],%d\njae L_done\npush 0\npush 1\nmov eax,[ebp-0x24]\nmov ecx,[ebp-0x48]\n'
              'lea edx,[ebp+ecx-%d]\nadd ecx,%d\ncall 0x5DECDB\nadd esp,8\nand eax,1\nje L_done\ninc dword ptr [ebp-0x48]\njmp L_rd\n'
              'L_done:\npush dword ptr [ebp-0x24]\ncall dword ptr [0x28DF6C]\n') % (CAP, BUF, INI_OFS)
        t += 'lea esi,[ebp-%d]\nmov edi,esi\nadd edi,[ebp-0x48]\nmov dword ptr [ebp-0x4C],0\nL_line:\ncmp esi,edi\njae L_fail\n' % BUF
        for i, (k, kind, bit, seen) in enumerate(KEYLIST):
            n = 'K%d' % i
            t += ('mov ebx,esi\nxor ecx,ecx\nL_%sc:\nmov al,[ecx+0x%X]\ntest al,al\nje L_%sm\ncmp ebx,edi\njae L_%sx\ncmp al,[ebx]\njne L_%sx\n'
                  'inc ebx\ninc ecx\njmp L_%sc\nL_%sm:\ntest dword ptr [ebp-0x4C],%d\njne L_skip\n') % (n, a['KEYS'] + KEY_OFF[k], n, n, n, n, n, seen)
            t += 'L_%ss:\ncmp ebx,edi\njae L_skip\ncmp byte ptr [ebx],0x20\njne L_%sv\ninc ebx\njmp L_%ss\nL_%sv:\n' % (n, n, n, n)
            if kind == 'bool':
                t += ('movzx eax,byte ptr [ebx]\nsub eax,0x30\ncmp eax,1\nja L_skip\nlea edx,[ebx+1]\ncmp edx,edi\njae L_%sk\n'
                      'movzx ecx,byte ptr [edx]\nsub ecx,0x30\ncmp ecx,9\njbe L_skip\nL_%sk:\n'
                      'or dword ptr [ebp-0x4C],%d\nand byte ptr [0x%X],%d\nshl eax,%d\nor [0x%X],al\njmp L_skip\nL_%sx:\n') % (
                          n, n, seen, FLG, 0xFF ^ (1 << (bit.bit_length() - 1)), bit.bit_length() - 1, FLG, n)
            elif kind == 'num':   # plain decimal stored in a byte, rejected when out of range
                dst, lo, hi = bit
                t += ('xor eax,eax\nxor ecx,ecx\nL_%sd:\ncmp ebx,edi\njae L_%sn\nmovzx edx,byte ptr [ebx]\nsub edx,0x30\ncmp edx,9\nja L_%sn\n'
                      'imul eax,eax,10\nadd eax,edx\ninc ebx\ninc ecx\ncmp ecx,4\njb L_%sd\nL_%sn:\n'
                      'test ecx,ecx\nje L_skip\ncmp ecx,3\nja L_skip\ncmp eax,%d\njb L_skip\ncmp eax,%d\nja L_skip\n'
                      'mov byte ptr [0x%X],al\nor dword ptr [ebp-0x4C],%d\njmp L_skip\nL_%sx:\n') % (n, n, n, n, n, lo, hi, dst, seen, n)
            else:
                t += ('xor eax,eax\nxor ecx,ecx\nL_%sd:\ncmp ebx,edi\njae L_%sn\nmovzx edx,byte ptr [ebx]\nsub edx,0x30\ncmp edx,9\nja L_%sn\n'
                      'imul eax,eax,10\nadd eax,edx\ninc ebx\ninc ecx\ncmp ecx,4\njb L_%sd\nL_%sn:\n'
                      'test ecx,ecx\nje L_skip\ncmp ecx,3\nja L_skip\nxor edx,edx\nmov ecx,10\ndiv ecx\ncmp eax,3\njb L_skip\ncmp eax,27\nja L_skip\n'
                      'mov byte ptr [0x%X],al\nor dword ptr [ebp-0x4C],%d\njmp L_skip\nL_%sx:\n') % (n, n, n, n, n, SPDB, seen, n)
        t += 'L_skip:\ncmp esi,edi\njae L_fail\ncmp byte ptr [esi],0x0A\nlea esi,[esi+1]\njne L_skip\njmp L_line\n'
        t += 'L_fail:\ncall 0x%X\ncall 0x%X\n' % (CTL_VA, a['APPLY'])   # controller mapping first
        t += 'add esp,0x%X\npop edi\npop esi\npop ebx\npop ebp\nret' % (BUF + 0x14)
        return t

    def saveopt(a):
        return '''
            push ebp
            mov ebp,esp
            push ebx
            push esi
            push edi
            sub esp,%(FRAME)d
            xor ebx,ebx
            lea edi,[ebp-%(BUF)d]
            mov esi,0x%(TPL)X
            mov ecx,%(LEN)d
            rep movsb
            mov al,[0x%(FLG)X]
            mov dl,al
            shr dl,1
            and dl,1
            add dl,0x30
            mov [ebp-%(BUF)d+%(DF)d],dl
            mov dl,al
            shr dl,2
            and dl,1
            add dl,0x30
            mov [ebp-%(BUF)d+%(DC)d],dl
            shr al,3
            and al,1
            add al,0x30
            mov [ebp-%(BUF)d+%(DK)d],al
            mov al,[0x%(FLG)X]
            shr al,4
            and al,1
            add al,0x30
            mov [ebp-%(BUF)d+%(DT)d],al
            movzx eax,byte ptr [0x%(SPDB)X]
            xor edx,edx
            mov ecx,10
            div ecx
            add al,0x30
            mov [ebp-%(BUF)d+%(DS)d],al
            add dl,0x30
            mov [ebp-%(BUF)d+%(DS1)d],dl
            movzx eax,byte ptr [0x%(FOLB)X]
            xor edx,edx
            div ecx
            add al,0x30
            mov [ebp-%(BUF)d+%(DFL)d],al
            add dl,0x30
            mov [ebp-%(BUF)d+%(DFL1)d],dl
            movzx eax,byte ptr [0x%(FOVB)X]
            xor edx,edx
            div ecx
            add al,0x30
            mov [ebp-%(BUF)d+%(DFV)d],al
            add dl,0x30
            mov [ebp-%(BUF)d+%(DFV1)d],dl
            ''' % dict(FOLB=FOLB, FOVB=FOVB, DFL=D_FOL, DFL1=D_FOL + 1, DFV=D_FOV, DFV1=D_FOV + 1, LEN=LEN, BUF=BUF, FRAME=BUF + 0x14, TPL=a['TPL'], FLG=FLG, SPDB=SPDB, DF=D_FPS, DC=D_CAM, DK=D_STK, DS=D_SP, DS1=D_SP + 1, DT=D_TRL) \
            + ''.join('movzx eax,byte ptr [0x%X]\nxor edx,edx\nmov ecx,100\ndiv ecx\nadd al,0x30\nmov [ebp-%d],al\n'
                      'mov eax,edx\nxor edx,edx\nmov ecx,10\ndiv ecx\nadd al,0x30\nmov [ebp-%d],al\nadd dl,0x30\nmov [ebp-%d],dl\n'
                      % (mem, BUF - o, BUF - o - 1, BUF - o - 2) for mem, o in ((RDB, D_RD), (PDB, D_PD), (TDB, D_TD))) \
            + ('cmp byte ptr [0x%X],0\nsetne al\nadd al,0x30\nmov [ebp-%d],al\n'
               'mov eax,dword ptr [0x%X]\ncmp eax,2\njbe L_rdok\nxor eax,eax\nL_rdok:\nadd al,0x30\nmov [ebp-%d],al\n'
               % (HUD_V, BUF - D_HUD, RADAR_V, BUF - D_RADAR)) \
            + Z(a) + open_call(0xC0100080, 0, 0x80, 3, 0x62) + '''
            mov dword ptr [ebp-0x44],1
            mov dword ptr [ebp-0x50],0
          L_fill:
            cmp dword ptr [ebp-0x50],8
            jae L_filled
            mov eax,[ebp-0x50]
            xor ecx,ecx
            test eax,eax
            je L_s1
            mov ecx,[eax*4+0x5EA080]
          L_s1:
            mov [ebp-0x54],ecx
            mov edx,[eax*4+0x5EA084]
            sub edx,ecx
            mov [ebp-0x58],edx
            push 0
            push 1
            mov eax,ebx
            mov ecx,[ebp-0x54]
            lea edx,[ebp-0x5C]
            call 0x5DECDB
            add esp,8
            and eax,1
            jne L_have
            mov eax,[ebp-0x50]
            push 1
            push dword ptr [ebp-0x58]
            mov edx,[eax*4+0x5EA0C0]
            mov eax,ebx
            mov ecx,[ebp-0x54]
            call 0x5DECDB
            add esp,8
            and eax,1
            and [ebp-0x44],eax
          L_have:
            inc dword ptr [ebp-0x50]
            jmp L_fill
          L_filled:
            push 0
            push 1
            mov eax,ebx
            mov ecx,0x1F70
            lea edx,[ebp-0x5C]
            call 0x5DECDB
            add esp,8
            and eax,1
            jne L_hastr
            push 1
            push 58
            mov edx,0x%(TRLR)X
            mov eax,ebx
            mov ecx,0x1F70
            call 0x5DECDB
            add esp,8
            and eax,1
            and [ebp-0x44],eax
          L_hastr:
            push 1
            push %(LEN)d
            mov eax,ebx
            mov ecx,%(OFS)d
            lea edx,[ebp-%(BUF)d]
            call 0x5DECDB
            add esp,8
            mov esi,eax
            push ebx
            call 0x%(CTLW)X
            add esp,4
            and [ebp-0x44],eax
            push ebx
            call dword ptr [0x28DF6C]
            test eax,eax
            jne L_fail
            and esi,1
            and esi,[ebp-0x44]
            mov eax,esi
            jmp L_end
          L_fail:
            xor eax,eax
          L_end:
            add esp,%(FRAME)d
            pop edi
            pop esi
            pop ebx
            pop ebp
            ret''' % dict(LEN=LEN, OFS=INI_OFS, BUF=BUF, FRAME=BUF + 0x14, TRLR=a['TRLR'], CTLW=CTL_VA + 5 * CTL_ENTRIES.index('ctl_write'))

    def toggle(bit):
        def f(a):
            return '''
            push ebp
            mov ebp,esp
            xor byte ptr [0x%(F)X],%(b)d
            call 0x%(S)X
            mov dword ptr [0x5D4FF4],eax
            test eax,eax
            jne L_ok
            xor byte ptr [0x%(F)X],%(b)d
          L_ok:
            pop ebp
            ret''' % dict(F=FLG, b=bit, S=a['SAVE'])
        return f

    SND = 'push 0xac\nxor eax,eax\ncall 0x2E5AC\n'
    def togt(a):   # Trails: stock global + mirror, persisted in CrystalHD.ini (FLG bit 4)
        return ('push ebp\nmov ebp,esp\nxor byte ptr [0x%X],0x10\nmov al,[0x%X]\nshr al,4\nand al,1\n'
                'mov byte ptr [0x2C5258],al\nmov byte ptr [0x5A4BF1],al\ncall 0x%X\nmov dword ptr [0x5D4FF4],eax\n' % (FLG, FLG, a['SAVE'])
                + SND + 'pop ebp\nret')
    def togs(a):   # Subtitles: settings object byte +0x74 and its mirror
        return ('xor byte ptr [0x5A4BDC],1\nmov al,[0x5A4BDC]\nmov byte ptr [0x440E90],al\n' + SND + 'ret')
    def togh(a):   # HUD mode: global used by the renderer and the object mirror
        return ('xor byte ptr [0x440E7A],1\nmov al,[0x440E7A]\nmov byte ptr [0x5A4BF8],al\ncall 0x%X\nmov dword ptr [0x5D4FF4],eax\n' % a['SAVE']
                + SND + 'ret')
    def tapply(a): # settings-load stub: trails come from the INI flag instead of the saved setting
        return ('mov al,[0x%X]\nshr al,4\nand al,1\nmov byte ptr [0x2C5258],al\nmov byte ptr [0x5A4BF1],al\n' % FLG
                # edi = the settings block just loaded: keep its HUD / radar copies equal to the live values from CrystalHD.ini
                + 'push eax\nmov al,[0x440E7A]\nmov byte ptr [edi+0x1C],al\nmov eax,dword ptr [0x440E7C]\nmov dword ptr [edi+0x18],eax\npop eax\n'
                + 'jmp 0x1837F9')

    # ---- HUD / radar / trails changed outside the full menu (small Crystal page, stock handlers, radar apply): write the ini ----
    KEEP = 'pushad\ncall 0x%X\nmov dword ptr [0x5D4FF4],eax\npopad\n'
    def keep_trl(a):
        return ('mov byte ptr [0x2C5258],al\nand byte ptr [0x%X],0xEF\ntest al,al\nje L_t\nor byte ptr [0x%X],0x10\nL_t:\n' % (FLG, FLG)
                + KEEP % a['SAVE'] + 'jmp 0x18555B')
    def keep_hud(a):
        return 'mov byte ptr [0x440E7A],cl\n' + KEEP % a['SAVE'] + 'jmp 0x1855B6'
    def keep_rad(a):
        return 'mov dword ptr [0x440E7C],eax\n' + KEEP % a['SAVE'] + 'jmp 0x185594'
    def keep_radf(a):   # the radar apply step of the frame hook; a failed save takes its own "radar failed" path
        return ('mov dword ptr [0x5A4BF4],eax\nmov dword ptr [0x440E7C],eax\ncall 0x%X\nmov dword ptr [0x5D4FF4],eax\ntest eax,eax\njne 0x5D5FA6\n'
                'mov eax,dword ptr [0x5D4254]\nmov dword ptr [0x5A4BF4],eax\nmov dword ptr [0x440E7C],eax\njmp 0x5D5F92' % a['SAVE'])
    def spd(a):
        return '''
            push ebp
            mov ebp,esp
            push ebx
            movzx ebx,byte ptr [0x%(SP)X]
            mov eax,ebx
            cmp dword ptr [ebp+8],2
            je L_prev
            inc eax
            cmp eax,27
            jbe L_set
            mov eax,3
            jmp L_set
          L_prev:
            dec eax
            cmp eax,3
            jge L_set
            mov eax,27
          L_set:
            mov byte ptr [0x%(SP)X],al
            call 0x%(S)X
            mov dword ptr [0x5D4FF4],eax
            test eax,eax
            jne L_ok
            mov byte ptr [0x%(SP)X],bl
          L_ok:
            pop ebx
            pop ebp
            ret''' % dict(SP=SPDB, S=a['SAVE'])

    def spdstr(a):
        return '''
            push ecx
            push edx
            movzx eax,byte ptr [0x%(SP)X]
            xor edx,edx
            mov ecx,10
            div ecx
            add al,0x30
            mov byte ptr [0x%(B)X],al
            mov byte ptr [0x%(B1)X],0x2E
            add dl,0x30
            mov byte ptr [0x%(B2)X],dl
            mov byte ptr [0x%(B3)X],0x78
            mov byte ptr [0x%(B4)X],0
            mov eax,0x%(B)X
            pop edx
            pop ecx
            ret''' % dict(SP=SPDB, B=SBUF, B1=SBUF + 1, B2=SBUF + 2, B3=SBUF + 3, B4=SBUF + 4)

    def stepper(mem, lo, hi, step):   # left = down, right / A = up, wraps; revert if the ini could not be saved
        def f(a):
            return '''
            push ebp
            mov ebp,esp
            push ebx
            movzx ebx,byte ptr [0x%(M)X]
            mov eax,ebx
            cmp dword ptr [ebp+8],2
            je L_prev
            add eax,%(ST)d
            cmp eax,%(HI)d
            jle L_set
            mov eax,%(LO)d
            jmp L_set
          L_prev:
            sub eax,%(ST)d
            cmp eax,%(LO)d
            jge L_set
            mov eax,%(HI)d
          L_set:
            mov byte ptr [0x%(M)X],al
            call 0x%(S)X
            mov dword ptr [0x5D4FF4],eax
            test eax,eax
            jne L_ok
            mov byte ptr [0x%(M)X],bl
          L_ok:
            pop ebx
            pop ebp
            ret''' % dict(M=mem, LO=lo, HI=hi, ST=step, S=a['SAVE'])
        return f
    def apply(a):
        # Push the two percentages into the game.  Stock: CRenderer LOD distance scale 1.0 (0x2C2EF8), pedestrian number multiplier
        # 0.6 (0x2C2F9C), most pedestrians outdoors 25 (0x2C34C4) / indoors 40 (0x2C34C8).  100 percent writes exactly those values.
        rng = lambda mem, lo, hi, n: ('movzx eax,byte ptr [0x%X]\ncmp eax,%d\njb L_%sd\ncmp eax,%d\njbe L_%sk\nL_%sd:\nmov eax,100\nL_%sk:\n'
                                     % (mem, lo, n, hi, n, n, n))
        def scale(dst, k):
            return 'push eax\nfild dword ptr [esp]\nfmul dword ptr [0x%X]\nfstp dword ptr [0x%X]\npop eax\n' % (a['APPK'] + k, dst)
        def count(dst, base):
            return 'push eax\nimul eax,eax,%d\nxor edx,edx\nmov ecx,100\ndiv ecx\nmov dword ptr [0x%X],eax\npop eax\n' % (base, dst)
        return ('pushfd\npush eax\npush ecx\npush edx\n' + rng(RDB, 100, 200, 'r') + scale(0x2C2EF8, 0)
                + rng(PDB, 0, 200, 'p') + scale(0x2C2F9C, 4) + count(0x2C34C4, 25) + count(0x2C34C8, 40)
                + rng(TDB, 0, 200, 't') + scale(0x2C2FA0, 4) + count(0x2BFFFC, 12)
                + 'pop edx\npop ecx\npop eax\npopfd\nret')

    def slider(mem, lo, hi, step):   # like Brightness: left = down, right / A = up, stops at the ends
        def f(a):
            return '''
            push ebp
            mov ebp,esp
            push ebx
            movzx ebx,byte ptr [0x%(M)X]
            mov eax,ebx
            cmp dword ptr [ebp+8],2
            je L_prev
            add eax,%(ST)d
            cmp eax,%(HI)d
            jle L_set
            mov eax,%(HI)d
            jmp L_set
          L_prev:
            sub eax,%(ST)d
            cmp eax,%(LO)d
            jge L_set
            mov eax,%(LO)d
          L_set:
            cmp eax,ebx
            je L_ok
            mov byte ptr [0x%(M)X],al
            call 0x%(S)X
            mov dword ptr [0x5D4FF4],eax
            test eax,eax
            jne L_ok
            mov byte ptr [0x%(M)X],bl
          L_ok:
            call 0x%(AP)X
            pop ebx
            pop ebp
            ret''' % dict(M=mem, LO=lo, HI=hi, ST=step, S=a['SAVE'], AP=a['APPLY'])
        return f

    BARW = 56.0   # bar width in menu x units; its left edge sits BARW + 48 units in from the right edge of the window
    def bar(mem, lo, hi, step, k):
        # Value column of a slider row: segmented bar (drawn with the popup's rectangle call) and the percentage as the row text.
        # Frame of the popup draw routine: ux [ebp-0x80], uy [ebp-0x5C], left [ebp-0x44] (80 bit), width [ebp-0x4C], row top [ebp-0x9C].
        total = (hi - lo) // step + 1
        def f(a):
            K = a['BARS']
            return '''
            movzx eax,byte ptr [0x%(M)X]
            cmp eax,%(LO)d
            jb L_def
            cmp eax,%(HI)d
            jbe L_in
          L_def:
            mov eax,100
          L_in:
            push eax
            sub eax,%(LO)d
            xor edx,edx
            mov ecx,%(ST)d
            div ecx
            inc eax
            push eax
            push ebx
            xor ebx,ebx
          L_seg:
            sub esp,16
            mov dword ptr [esp],ebx
            fild dword ptr [esp]
            fmul dword ptr [0x%(PITCH)X]
            fsub dword ptr [0x%(INSET)X]
            fld xword ptr [ebp-0x80]
            fmulp st(1),st
            fadd dword ptr [ebp-0x4C]
            fld xword ptr [ebp-0x44]
            faddp st(1),st
            fstp dword ptr [esp]
            fld xword ptr [ebp-0x5C]
            fmul dword ptr [0x%(TOP)X]
            fadd dword ptr [ebp-0x9C]
            fstp dword ptr [esp+4]
            fld xword ptr [ebp-0x80]
            fmul dword ptr [0x%(WID)X]
            fstp dword ptr [esp+8]
            fld xword ptr [ebp-0x5C]
            fmul dword ptr [0x%(HGT)X]
            fstp dword ptr [esp+12]
            mov edx,0xFFF4A1D0
            cmp ebx,[esp+20]
            jb L_col
            mov edx,0x60BCD0DC
          L_col:
            mov eax,edi
            call 0x5D9471
            add esp,16
            inc ebx
            cmp ebx,%(TOT)d
            jb L_seg
            pop ebx
            add esp,4
            pop eax
            xor edx,edx
            mov ecx,100
            div ecx
            mov ecx,0x%(B)X
            test eax,eax
            je L_two
            add al,0x30
            mov byte ptr [ecx],al
            inc ecx
          L_two:
            mov eax,edx
            xor edx,edx
            push ecx
            mov ecx,10
            div ecx
            pop ecx
            add al,0x30
            mov byte ptr [ecx],al
            add dl,0x30
            mov byte ptr [ecx+1],dl
            mov byte ptr [ecx+2],0x25
            mov byte ptr [ecx+3],0
            mov eax,0x%(B)X
            jmp 0x5D9BD3''' % dict(M=mem, LO=lo, HI=hi, ST=step, TOT=total, B=SBUF, PITCH=K + 12 + 8 * k, WID=K + 16 + 8 * k,
                                   INSET=K, TOP=K + 4, HGT=K + 8)
        return f
    BAR_CONSTS = struct.pack('<7f', BARW + 48.0, 4.0, 9.0, BARW / 11, BARW / 11 - 1.5, BARW / 9, BARW / 9 - 1.5)

    def numstr(a):   # eax = 0..99 -> text
        return ('push ecx\npush edx\nxor edx,edx\nmov ecx,10\ndiv ecx\ntest al,al\nje L_one\n'
                'add al,0x30\nmov byte ptr [0x%X],al\nadd dl,0x30\nmov byte ptr [0x%X],dl\nmov byte ptr [0x%X],0\njmp L_r\n'
                'L_one:\nadd dl,0x30\nmov byte ptr [0x%X],dl\nmov byte ptr [0x%X],0\n'
                'L_r:\nmov eax,0x%X\npop edx\npop ecx\nret') % (SBUF, SBUF + 1, SBUF + 2, SBUF, SBUF + 1, SBUF)
    def fovx(a):   # common exit of the camera dispatcher (ebx = CCam*): replaces "lea esi,[ebx+0x174]"
        # Widen only the normal gameplay cameras (on foot 4, cars 3 and 18, boats 22) and only when the game set its standard 70,
        # so aiming, sniper scopes, first person and cutscenes keep their own framing.
        return '''
            movzx eax,word ptr [ebx+0xc]
            cmp eax,4
            je L_m
            cmp eax,3
            je L_m
            cmp eax,18
            je L_m
            cmp eax,22
            jne L_done
          L_m:
            cmp dword ptr [ebx+0xb4],0x428c0000
            jne L_done
            movzx eax,byte ptr [0x%X]
            cmp eax,70
            jbe L_done
            cvtsi2ss xmm0,eax
            movss dword ptr [ebx+0xb4],xmm0
          L_done:
            lea esi,[ebx+0x174]
            jmp 0x73102''' % FOVB

    # ---- row -> action mapper, label, value, handler ----
    IDS = [12, 13, 14, 15, 4, 5, 6, 7, 8, 9, 16, 17, 18, 19, 10, 11, 2]

    def mapper(a):
        m = ''.join('cmp edx,%d ; je r%d\n' % (i + 1, k) for i, k in enumerate(IDS))
        return m + 'xor eax,eax ; ret\n' + ''.join('r%d: mov eax,%d ; ret\n' % (k, k) for k in IDS)

    def label(a):
        s = ''
        for rid, nm in ((15, 'S_HUD'), (14, 'S_SUB'), (13, 'S_TRL'), (12, 'S_BRT'), (11, 'S_RST'), (10, 'S_STK'), (19, 'S_PED'), (18, 'S_RDI'), (17, 'S_FOV'), (16, 'S_FOL'), (9, 'S_SPD'), (8, 'S_CAM'), (7, 'S_FPS')):
            s += 'cmp eax,%d ; jne n%d\nmov eax,0x%X ; jmp 0x5D8615\nn%d:\n' % (rid, rid, a[nm], rid)
        return s + 'cmp eax,6 ; jne 0x5DCBFB\njmp 0x5DCBF1'

    def value(a):
        s = 'cmp eax,11 ; jne n11\njmp 0x5D9BD8\nn11:\n'
        s += 'cmp eax,12 ; jne n12\nmov eax,dword ptr [0x5A4BE0]\nshr eax,5\ncmp eax,8\njbe okb\nmov eax,8\nokb: add al,0x30\nmov byte ptr [0x%X],al\nmov byte ptr [0x%X],0x2F\nmov byte ptr [0x%X],0x38\nmov byte ptr [0x%X],0\nmov eax,0x%X\njmp 0x5D9BD3\nn12:\n' % (SBUF, SBUF + 1, SBUF + 2, SBUF + 3, SBUF)
        for rid, mem in ((13, '0x2C5258'), (14, '0x5A4BDC'), (15, '0x440E7A')):
            s += 'cmp eax,%d ; jne n%d\nmov eax,0x%X\ncmp byte ptr [%s],0\nje 0x5D9BD3\nmov eax,0x%X ; jmp 0x5D9BD3\nn%d:\n' % (rid, rid, a['S_OFF'], mem, a['S_ON'], rid)
        s += 'cmp eax,10 ; jne n10\nmov eax,0x%X\ntest byte ptr [0x%X],8\nje 0x5D9BD3\nmov eax,0x%X ; jmp 0x5D9BD3\nn10:\n' % (a['S_OFF'], FLG, a['S_ON'])
        s += 'cmp eax,9 ; jne n9\ncall 0x%X\njmp 0x5D9BD3\nn9:\n' % a['SPDSTR']
        for rid, mem in ((16, FOLB), (17, FOVB)):
            s += 'cmp eax,%d ; jne n%d\nmovzx eax,byte ptr [0x%X]\ncall 0x%X\njmp 0x5D9BD3\nn%d:\n' % (rid, rid, mem, a['NUMSTR'], rid)
        for rid, fn in ((18, 'RDBAR'), (19, 'PDBAR')):
            s += 'cmp eax,%d ; jne n%d\njmp 0x%X\nn%d:\n' % (rid, rid, a[fn], rid)
        s += 'cmp eax,8 ; jne n8\nmov eax,0x%X\ntest byte ptr [0x%X],4\nje 0x5D9BD3\nmov eax,0x%X ; jmp 0x5D9BD3\nn8:\n' % (a['S_VAN'], FLG, a['S_MOD'])
        s += 'cmp eax,7 ; jne n7\nmov eax,0x%X\ntest byte ptr [0x%X],2\nje 0x5D9BD3\nmov eax,0x%X ; jmp 0x5D9BD3\nn7:\n' % (a['S_30'], FLG, a['S_60'])
        return s + 'cmp eax,6 ; je 0x5DE7A0\njmp 0x5DCC4B'

    def handler(a):
        s = 'cmp eax,11 ; jne n11\ncmp dword ptr [ebp+0xC],4 ; jne 0x5D86D6\ncall 0x5E0B75\njmp 0x5D86D6\nn11:\n'
        s += ('cmp eax,12 ; jne n12\ncmp dword ptr [ebp+0xC],2 ; jb 0x5D86D6\ncmp dword ptr [ebp+0xC],4 ; ja 0x5D86D6\npushad\n'
              'mov esi,0x5A4B68\nmov eax,dword ptr [esi+0x78]\ncmp dword ptr [ebp+0xC],2 ; jne binc\nsub eax,0x20 ; jns bset\nxor eax,eax ; jmp bset\n'
              'binc: add eax,0x20\ncmp eax,0x100 ; jbe bset\nmov eax,0x100\nbset: mov dword ptr [esi+0x78],eax\n'
              'push 0xac\nxor eax,eax\ncall 0x2E5AC\nmov ecx,dword ptr [esi+0x78]\ncall 0x183A0D\npopad\njmp 0x5D86D6\nn12:\n')
        for rid, fn in ((13, 'TOGT'), (14, 'TOGS'), (15, 'TOGH')):
            s += 'cmp eax,%d ; jne n%d\ncmp dword ptr [ebp+0xC],2 ; jb 0x5D86D6\ncmp dword ptr [ebp+0xC],4 ; ja 0x5D86D6\npushad\ncall 0x%X\npopad\njmp 0x5D86D6\nn%d:\n' % (rid, rid, a[fn], rid)
        for rid, fn in ((16, 'FOLSTEP'), (17, 'FOVSTEP'), (18, 'RDSTEP'), (19, 'PDSTEP')):
            s += 'cmp eax,%d ; jne n%d\ncmp dword ptr [ebp+0xC],2 ; jb 0x5D86D6\ncmp dword ptr [ebp+0xC],4 ; ja 0x5D86D6\npush dword ptr [ebp+0xC]\ncall 0x%X\nadd esp,4\njmp 0x5D86D6\nn%d:\n' % (rid, rid, a[fn], rid)
        for rid, fn in ((10, 'TOG8'), (8, 'TOG4'), (7, 'TOG2')):
            s += 'cmp eax,%d ; jne n%d\ncmp dword ptr [ebp+0xC],2 ; jb 0x5D86D6\ncmp dword ptr [ebp+0xC],4 ; ja 0x5D86D6\ncall 0x%X\njmp 0x5D86D6\nn%d:\n' % (rid, rid, a[fn], rid)
        s += 'cmp eax,9 ; jne n9\ncmp dword ptr [ebp+0xC],2 ; jb 0x5D86D6\ncmp dword ptr [ebp+0xC],4 ; ja 0x5D86D6\npush dword ptr [ebp+0xC]\ncall 0x%X\nadd esp,4\njmp 0x5D86D6\nn9:\n' % a['SPD']
        return s + 'cmp eax,2 ; jne 0x5DCB93\njmp 0x5DCB89'

    def boot(a):
        return '''
            push eax ; push ecx ; push edx
            call 0x%X
            mov cl,[0x%X]
            shr cl,4
            and cl,1
            mov byte ptr [0x2C5258],cl
            mov byte ptr [0x5A4BF1],cl
            mov cl,[0x440E7A]
            mov byte ptr [0x5A4BF8],cl
            mov ecx,dword ptr [0x440E7C]
            mov dword ptr [0x5A4BF4],ecx
            cmp byte ptr [0x600F4E],0
            je noaa
            mov dword ptr [ebp-0x38],0x1021
          noaa:
            test byte ptr [0x%X],2
            pop edx ; pop ecx ; pop eax
            je skip
            mov dword ptr [ebp-0x24],0x80000001
          skip: jmp 0x175208''' % (a['LOADOPT'], FLG, FLG)

    def hfa(a):   # 0x5D5302: session abort bookkeeping. Code 0xD (page draw failed) must not latch,
        # and Mod Hub must drop back to vanilla, otherwise Crystal Config can never be re-opened.
        return ('cmp eax,0xD\njne L_s\nmov dword ptr [0x5ED020],0\njmp 0x5D5307\nL_s:\nmov dword ptr [0x5D4058],eax\njmp 0x5D5307')

    def hgate(a):  # 0x5E8139: Mod Hub row, A pressed. The stock list page (mode 1) aborts its own draw check (0xD), so it is never opened.
        # A goes to the pick/save/restart routine (0x5E7BCF -> 0x5E2C6B); with no packs installed nothing happens.
        return ('cmp dword ptr [0x5ED004],0\nje L_no\njmp 0x5E8147\nL_no:\njmp 0x5E8220')

    def bary(a):   # 0x5E7050: calibration overlay highlight bar y.  The row text is a fixed-size glyph anchored at
        # its baseline (y = row + 4*uy), the bar is 25*uy tall from the row top.  Centre the bar on the text:
        # y = row - 8.5*uy - 8   (uy = screen height / 480, [ebp-0x6C]).  Equal to the old y only when uy*8.5+8 == 0.
        return ('fld dword ptr [ebp-0x6C]\nfmul dword ptr [0x%X]\nfsubr dword ptr [ebp-0xA8]\nfsub dword ptr [0x%X]\n'
                'sub esp,4\nfstp dword ptr [esp]\njmp 0x5E7056' % (a['BARK'], a['BARK'] + 4))

    # ---- first-run defaults: when the game creates a brand-new CrystalHD.ini it writes the 0x234 byte Config template only.
    # We make it write a complete stock-layout file instead, carrying the 720p/16:9 HUD layout from hud720.ini (if present).
    import os as _os
    def _ro(va): return off(va)
    _ends = [struct.unpack('<I', d[_ro(0x5EA084 + 4 * i):_ro(0x5EA084 + 4 * i) + 4])[0] for i in range(8)]
    _ptr = [struct.unpack('<I', d[_ro(0x5EA0C0 + 4 * i):_ro(0x5EA0C0 + 4 * i) + 4])[0] for i in range(8)]
    img = bytearray(b''.join(bytes(d[_ro(p):_ro(p) + _ends[i] - (_ends[i - 1] if i else 0)]) for i, p in enumerate(_ptr)))
    assert len(img) == 0x1F70
    _src = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'hud720.ini')
    if _os.path.exists(_src):
        import re as _r
        txt = open(_src, 'rb').read()
        n_set = 0
        for m in _r.finditer(rb'\[((?:\w+_)?720p_16x9)\]\r\n((?:[A-Za-z]+=[+-]\d+\r\n)+)', txt):
            hdr = b'[' + m.group(1) + b']\r\n'
            at = bytes(img).find(hdr); assert at >= 0 and bytes(img).count(hdr) == 1, hdr
            pos = at + len(hdr)
            for ln in m.group(2).split(b'\r\n')[:-1]:
                k, v = ln.split(b'=')
                kb = k + b'='
                assert bytes(img[pos:pos + len(kb)]) == kb, (hdr, k, bytes(img[pos:pos + 24]))
                assert len(v) == len(img[pos + len(kb):img.index(b'\r', pos + len(kb))]), (hdr, k, v)
                img[pos + len(kb):pos + len(kb) + len(v)] = v
                pos += len(kb) + len(v) + 2; n_set += 1
        print('first-run defaults: %d HUD values from hud720.ini' % n_set)
    _cfg = b'[Config]\r\nMenu=1\r\nCutsceneBars=0\r\n'
    assert bytes(img).count(_cfg) == 1, 'default [Config] header'
    _at = bytes(img).find(_cfg) + len(_cfg) - 3
    img[_at] = 0x31                       # adaptive cutscene bars by default
    CTL_TXT = __import__('controls_gen').template()[0]
    _blk = TPL_TXT.replace(b'Fps60=0', b'Fps60=1').replace(b'ModernCamera=0', b'ModernCamera=1')
    assert b'Fps60=1' in _blk and b'ModernCamera=1' in _blk
    DEFIMG = bytes(img) + b'[Launch]\r\nMod=' + b' ' * 42 + b'\r\n' + _blk + CTL_TXT
    assert len(DEFIMG) == 0x1F70 + 58 + len(TPL_TXT) + len(CTL_TXT)

    # ---- stray dot before capital M ----
    # Stock bug in neo\\UserInterface\\fonts\\RwFont.met: capital L's foot runs to x=113 in the atlas and the box for capital M starts at
    # x=112, so every M also draws that scrap at its lower left.  M's own pixels start at x=117.  Move the left edge of M's box to 115 as the
    # game loads the metrics.  Only the exact stock row is touched, so a mod pack with its own font is left alone.
    def mfix(a):   # replaces "add esp,0x1c ; cmp eax,5" after the METRICS1 sscanf("id x0 y0 x1 y1") at 0x1A61B5
        return """
            add esp, 0x1c
            cmp eax, 5
            jne done
            cmp dword ptr [esp+0x48], 77
            jne done
            cmp dword ptr [esp+0x3c], 112
            jne done
            cmp dword ptr [esp+0x28], 60
            jne done
            cmp dword ptr [esp+0x38], 134
            jne done
            cmp dword ptr [esp+0x24], 90
            jne done
            mov dword ptr [esp+0x3c], 115
        done:
            cmp eax, 5
            jmp 0x1A61C1"""

    # ---- mod loader: any file in the active pack wins over the stock one (new files and main.scm included) ----
    def res2(a):
        return """
            push ebp
            mov ebp,esp
            push esi
            push edi
            push ebx
            sub esp,0x120
            mov esi,dword ptr [ebp+8]
            xor eax,eax
            cmp dword ptr [0x5ED000],0
            je out
            mov edi,esi
            mov ecx,esi
          copy:
            mov al,byte ptr [ecx]
            mov byte ptr [edi],al
            inc ecx
            test al,al
            je table
            cmp al,0x5C
            jne next
          skip:
            cmp byte ptr [ecx],0x5C
            jne dot
            inc ecx
            jmp skip
          dot:
            cmp byte ptr [ecx],0x2E
            jne next
            cmp byte ptr [ecx+1],0x5C
            jne next
            add ecx,2
            jmp skip
          next:
            inc edi
            jmp copy
          table:
            mov ecx,esi
            mov ebx,esi
          base:
            mov al,byte ptr [ecx]
            inc ecx
            test al,al
            je named
            cmp al,0x5C
            jne base
            mov ebx,ecx
            jmp base
          named:
            sub ecx,ebx
            cmp ecx,16
            jb serve
            mov eax,dword ptr [ebx]
            or eax,0x20202020
            cmp eax,0x706D6F63
            jne serve
            mov eax,dword ptr [ebx+4]
            or eax,0x20202020
            cmp eax,0x73736572
            jne serve
            mov eax,dword ptr [ebx+7]
            or eax,0x00202020
            cmp eax,0x5F646573
            jne serve
            mov eax,dword ptr [ebx+ecx-5]
            or eax,0x20202000
            cmp eax,0x6D6E612E
            jne serve
            lea edi,[esp]
            mov ecx,esi
          head:
            cmp ecx,ebx
            je tail
            mov al,byte ptr [ecx]
            mov byte ptr [edi],al
            inc ecx
            inc edi
            jmp head
          tail:
            add ecx,11
          tcopy:
            mov al,byte ptr [ecx]
            mov byte ptr [edi],al
            inc ecx
            inc edi
            test al,al
            jne tcopy
            lea eax,[esp]
            push eax
            call 0x%X
            pop ecx
            test eax,eax
            je no
          serve:
            push esi
            call 0x5E7A17
            pop ecx
            test eax,eax
            jne out
            mov al,byte ptr [esi]
            or al,0x20
            cmp al,0x64
            jne no
            cmp word ptr [esi+1],0x5C3A
            jne no
            lea edi,[esi+3]
            cmp byte ptr [edi],0
            je no
            mov eax,edi
            call 0x5DF57F
            test eax,eax
            jne no
            mov eax,edi
            call 0x5DE9E8
            cmp eax,90
            ja no
            lea eax,[esp]
            mov edx,0x5ED62D
            call 0x5DEAC6
            mov edx,edi
            call 0x5DEAC6
            lea eax,[esp]
            call 0x5DEAE1
            test eax,eax
            je no
            mov eax,esi
            lea edx,[esp]
            call 0x5DEAC6
            mov eax,1
            jmp out
          no:
            xor eax,eax
          out:
            add esp,0x120
            pop ebx
            pop edi
            pop esi
            pop ebp
            ret""" % a['RES2']

    # Guessing by file name is only for packs that do not keep the game's folder layout.
    def cand(a):
        return """
            pushad
            mov esi,dword ptr [ebp-0x70]
            sub esp,0x200
            lea eax,[esp]
            mov edx,0x5E8939
            call 0x5DEAC6
          comp:
            mov cl,byte ptr [esi]
            test cl,cl
            je allow
            cmp cl,0x5C
            je dir
            mov byte ptr [eax],cl
            inc eax
            inc esi
            jmp comp
          dir:
            mov byte ptr [eax],0
            lea eax,[esp+0x80]
            push eax
            lea eax,[esp+4]
            push eax
            mov eax,0x194461
            call eax
            cmp eax,-1
            je allow
            push eax
            call dword ptr [0x28DF6C]
            test byte ptr [esp+0x80],0x10
            je allow
            add esp,0x200
            popad
            jmp 0x5DFD97
          allow:
            add esp,0x200
            popad
            cmp eax,0x7F
            ja 0x5DFE99
            jmp 0x5DFEF6"""

    # More redirected files than the table holds: some audio may be served by folder, so measure it again.
    def aud(a):
        return """
            mov edi,dword ptr [0x5ED000]
            cmp edi,127
            jae 0x5E8528
            jmp 0x5E8508"""

    # ---- 128MB: at streaming start-up, ask the kernel how much RAM there is.  64MB consoles keep the game's own numbers
    # (18MB of models and textures, 12 car models); with more, 48MB and 18 (the list behind the latter holds 20).
    def ram(a):
        return '''
            mov dword ptr [0x2C56EC],edi
            pushfd
            pushad
            sub esp,0x24
            mov dword ptr [esp],0x24
            push esp
            call dword ptr [0x28E060]
            test eax,eax
            jl L_done
            cmp dword ptr [esp+4],0x5000
            jbe L_done
            mov dword ptr [0x2C56E8],0x%X
            mov dword ptr [0x2C56EC],%d
          L_done:
            add esp,0x24
            popad
            popfd
            ret''' % (RAM_STREAM, RAM_CARS)

    items = [
        ('RES2', res2, 16), ('CAND', cand, 4), ('AUD', aud, 4),
        ('TPL', TPL_TXT, 4), ('TRLR', b'[Launch]\r\nMod=' + b' ' * 42 + b'\r\n', 1), ('KEYS', KEYS_BLOB, 1),
        ('S_FPS', T(b'Frame Rate') + b'\0', 1), ('S_30', b'30 FPS\0', 1), ('S_60', b'60 FPS\0', 1),
        ('S_EMPTY', b'Mod list empty. Place mod packs into their own folders in /modpacks/\0', 1),
        ('S_RST', b'Restart to apply changes\0', 1), ('S_BRT', T(b'Brightness') + b'\0', 1), ('S_TRL', T(b'Trails') + b'\0', 1), ('S_SUB', T(b'Subtitles') + b'\0', 1), ('S_HUD', T(b'HUD Mode') + b'\0', 1), ('S_CAM', b'Camera Mode\0', 1), ('S_VAN', b'Vanilla\0', 1), ('S_MOD', b'Modern\0', 1),
        ('S_SPD', b'Camera Speed\0', 1), ('S_STK', b'Deadzone Fix\0', 1), ('S_FOL', b'Camera Follow\0', 1), ('S_FOV', b'FOV\0', 1),
        ('S_RDI', T(b'Render Distance') + b'\0', 1), ('S_PED', b'Ped Density\0', 1), ('APPK', struct.pack('<2f', 0.01, 0.006), 4), ('APPLY', apply, 4),
        ('RDSTEP', slider(RDB, 100, 200, 10), 4), ('PDSTEP', slider(PDB, 0, 200, 25), 4), ('BARS', BAR_CONSTS, 4),
        ('RDBAR', bar(RDB, 100, 200, 10, 0), 4), ('PDBAR', bar(PDB, 0, 200, 25, 1), 4),
        ('NUMSTR', numstr, 4), ('FOLSTEP', stepper(FOLB, 1, 10, 1), 4), ('FOVSTEP', stepper(FOVB, 70, 90, 5), 4), ('FOVX', fovx, 4), ('S_OFF', b'Off\0', 1), ('S_ON', b'On\0', 1),
        ('LOADOPT', loadopt, 4), ('SAVE', saveopt, 4), ('TOG2', toggle(2), 4), ('TOG4', toggle(4), 4), ('TOG8', toggle(8), 4),
        ('SPD', spd, 4), ('TOGT', togt, 4), ('TOGS', togs, 4), ('TOGH', togh, 4), ('TAPPLY', tapply, 4), 
        ('KTRL', keep_trl, 4), ('KHUD', keep_hud, 4), ('KRAD', keep_rad, 4), ('KRADF', keep_radf, 4),
        ('SPDSTR', spdstr, 4), ('MAP', mapper, 4), ('LBL', label, 4), ('VAL', value, 4), ('HND', handler, 4),
        ('BOOT', boot, 4), ('MFIX', mfix, 4), ('RAM', ram, 4),
        ('HFA', hfa, 4), ('HGT', hgate, 4),
        ('ORBX', lambda a: orb, 16),  ('BARK', struct.pack('<2f', 8.5, 8.0), 4), ('BARY', bary, 4),
    ]

    if stick:
        items += [('STKC', struct.pack('<11f', 64.0, 127.0, 63.0 / 41.0, 0.85, 10.0, 1.0, -1.0, -128.0, 40.0, 0.766, 0.6428), 16), ('CMNX', cmx, 16), ('DZF', dzf, 4)]

    def gap(n, al):
        o, lim = off(TAIL_LO), off(TAIL_HI)
        while o + n <= lim:
            va = CR_VA + (o - CR_RAW)
            if va % al == 0 and not any(d[o:o + n]):
                return va
            o += 1
        raise AssertionError('no free space for %d bytes in the .crcode tail' % n)

    class Dummy(dict):
        def __missing__(self, k): return 0x601800
    sizes = {}
    for nm, v, al in items:
        sizes[nm] = len(v) if isinstance(v, bytes) else len(asm(v(Dummy()), 0x601800))
    A_ = {}
    for nm, v, al in sorted(items, key=lambda t: -sizes[t[0]]):   # first-fit decreasing
        va = gap(sizes[nm], al)
        A_[nm] = va
        o = off(va)
        d[o:o + sizes[nm]] = b'\xA5' * sizes[nm]        # reserve (overwritten below)
    for nm, v, al in items:
        o = off(A_[nm]); d[o:o + sizes[nm]] = bytes(sizes[nm])
        blob = v if isinstance(v, bytes) else asm(v(A_), A_[nm])
        assert len(blob) == sizes[nm], nm
        place(A_[nm], blob, nm)
    A_['DEFIMG'] = DEF_VA                               # too big for the options block now
    assert DEF_VA + len(DEFIMG) <= WPN_VA and not any(d[off(DEF_VA):off(DEF_VA) + len(DEFIMG)])
    place(DEF_VA, DEFIMG, 'default ini image')
    used = sum(sizes.values())
    print('options block: %d bytes of code/data placed, ini block %d bytes at +0x%X' % (used, LEN, INI_OFS))

    # ---- hooks into the game ----
    def rel(op, va, tgt): return asm('%s 0x%X' % (op, tgt), va)
    for va in (0x5DE7BF, 0x5DE7E7, 0x5E7CAD, 0x5E82A8):
        patch(va, rel('call', va, 0x5E7A17), rel('call', va, A_['RES2']), 'folder redirect')
    patch(0x5DFE99, bytes.fromhex('8b458cc60000'), rel('jmp', 0x5DFE99, 0x5DFD97), 'full table: skip the file, keep the pack')
    patch(0x5DFEF1, bytes.fromhex('83f87f77a3'), rel('jmp', 0x5DFEF1, A_['CAND']), 'name guessing')
    patch(0x5E3585, rel('je', 0x5E3585, 0x5E3027), rel('je', 0x5E3585, 0x5E31B5), 'guess not added: skip')
    patch(0x5E35B5, rel('jne', 0x5E35B5, 0x5E3027), rel('jne', 0x5E35B5, 0x5E31B5), 'guess duplicate: skip')
    patch(0x5E8502, bytes.fromhex('8b3d00d05e00'), rel('jmp', 0x5E8502, A_['AUD']), 'audio lengths')
    patch(0x5DCB32, bytes.fromhex('83fa01741e'), jmp(0x5DCB32, A_['MAP']), 'mapper hook')
    patch(0x5DE814, bytes.fromhex('83c005'), bytes.fromhex('83c012'), 'row count')
    patch(0x5DCBEC, bytes.fromhex('83f806750a'), jmp(0x5DCBEC, A_['LBL']), 'label hook')
    patch(0x5DCC42, bytes.fromhex('83f806' '0f84551b0000'), jmp(0x5DCC42, A_['VAL']), 'value hook')
    patch(0x5DCB84, bytes.fromhex('83f802750a'), jmp(0x5DCB84, A_['HND']), 'handler hook')
    tpatch(0x1837F1, bytes.fromhex('8a4715a258522c00'), jmp(0x1837F1, A_['TAPPLY']) + b'\x90' * 3, 'trails from ini')
    # ---- archive pair check: a pack's gta3.dir used to have to match the stock directory byte for byte (same length, same names in the
    # same order, no bigger entries), so any mod that adds or reorders models was refused ("Archive pair invalid").  The pack directory is
    # now compared with itself; the structural checks on it (entry layout, names, offsets and sizes inside the pack .img) all remain.
    patch(0x5E331D, bytes.fromhex('8d8518f6ffff'), bytes.fromhex('8d8554f7ffff'), 'archive pair: no stock dir comparison')
    patch(0x5DA8E1, bytes.fromhex('0f8521a9b9ff'), asm('jne 0x%X' % A_['BOOT'], 0x5DA8E1), 'boot jne')
    patch(0x5DA8EE, bytes.fromhex('e915a9b9ff'), jmp(0x5DA8EE, A_['BOOT']), 'boot jmp')


    # (720p default HUD values cannot live in the stock templates: they are format masks the saver validates literally)
    tpatch(0x730FC, bytes.fromhex('8db374010000'), jmp(0x730FC, A_['FOVX']) + b'\x90', 'camera fov')
    tpatch(0x1A61BB, bytes.fromhex('83c41c83f805'), jmp(0x1A61BB, A_['MFIX']) + b'\x90', 'font M box')
    place(ORB, jmp(ORB, A_['ORBX']), 'orbit trampoline')
    patch(0x5E14EB, bytes.fromhex('6834020000'), b'\x68' + struct.pack('<I', len(DEFIMG)), 'new-file default size')
    patch(0x5E14F2, bytes.fromhex('ba60c05e00'), b'\xba' + struct.pack('<I', A_['DEFIMG']), 'new-file default image')
    if stick:
        place(CMN, jmp(CMN, A_['CMNX']), 'stick trampoline')
        tpatch(0x189FE1, bytes.fromhex('f30f100d84013d00'), jmp(0x189FE1, A_['DZF']) + b'\x90' * 3, 'stick dead zone (no warm-up)')
    # the stock reader takes the Mod Hub launch line (58 bytes at 0x1F70) as a 63 byte window; with our block behind it that must be exactly 58
    patch(0x5E16F5, bytes.fromhex('6a3f'), bytes.fromhex('6a3a'), 'trailer window (saver)')
    patch(0x5E22EA, bytes.fromhex('b93f000000'), bytes.fromhex('b93a000000'), 'trailer window (launch)')
    patch(0x5E7050, bytes.fromhex('ffb558ffffff'), jmp(0x5E7050, A_['BARY']), 'calibration bar y')
    # the hint line said 'Y move' but the page maps the right trigger (button 8) to move; make the text truthful
    patch(0x5E7BBC, bytes.fromhex('b85e8d5e00'), b'\xb8' + struct.pack('<I', A_['S_EMPTY']), 'empty list text A')
    patch(0x5E7F43, bytes.fromhex('b85e8d5e00'), b'\xb8' + struct.pack('<I', A_['S_EMPTY']), 'empty list text B')
    # ---- Mod Hub: packs are file packs only. A root XBE inside a pack folder used to flag it "standalone" (A -> "Launch and end session"
    # -> "Incompatible XBE"). The pack scanner now never reports an XBE, so every pack uses select -> save -> restart.
    patch(0x5DF3C2, bytes.fromhex('55 89 e5'.replace(' ', '')), bytes.fromhex('31c0c3'), 'pack xbe scan off')
    def _str(va, old, new):
        assert len(new) <= len(old)
        patch(va, old + b'\0', new + b'\0' * (len(old) - len(new) + 1), 'hub text %X' % va)
    _str(0x5E8D76, b'A: Browse   Left / right: Pick', b'Left / right: pick pack')
    _str(0x5E8CE6, b'A: Save for next restart', b'A: Select then restart')
    _str(0x5E8D34, b'Saved - restart game', b'Selected. A: restart')
    patch(0x5E8BE4, b'X hide   Y move\0', b'X hide  rt move\0', 'hint text 1')
    patch(0x5E8BF4, b'Left defaults   Y move\0', b'Left defaults  rt move\0', 'hint text 2')

    # ---- controller mapping (controls.c): an override in front of the game's action -> button table ----
    ctl, ctl_vp, csym = compile_controls(dict(CTL_SAVE=A_['SAVE'], CTL_INI_AT=INI_OFS + LEN))
    assert CTL_VA + len(ctl) <= MENU_VA, len(ctl)
    place(CTL_VA, ctl, 'controller mapping')
    assert VP_VA + len(ctl_vp) <= VP_END, len(ctl_vp)
    place(VP_VA, ctl_vp, 'shoulder view extras')
    place(VPA_AT, bytes([4, 2]), 'aim assist and reticle defaults')
    counter = compile_counter()[0]
    assert CNT_VA + len(counter) <= CNT_END, len(counter)
    place(CNT_VA, counter, 'frame rate counter')
    print('counter: %d bytes at 0x%X' % (len(counter), CNT_VA))
    assert [csym['ctl_entry']] == [CTL_VA]
    tpatch(0x178909, bytes.fromhex('8b0496c9c3'), jmp(0x178909, csym['ctl_lookup']), 'button lookup')
    for va, stock, stub in ((0x76BC0, 0x94759, 'aim_x'), (0x76BD4, 0x9477D, 'aim_y'), (0x777DC, 0x94759, 'aim_x'),
                            (0x777F0, 0x9477D, 'aim_y'), (0x77E22, 0x94759, 'aim_x'), (0x77E36, 0x9477D, 'aim_y')):
        tpatch(va, asm('call 0x%X' % stock, va), asm('call 0x%X' % csym[stub], va), 'first-person aim')
    for va, stock, stub in ((0x77FB0, 0x9472B, 'aim_out_stub'), (0x77FB9, 0x946FD, 'aim_in_stub'),
                            (0x77FC6, 0x9472B, 'aim_out_stub'), (0x78019, 0x946FD, 'aim_in_stub')):
        tpatch(va, asm('call 0x%X' % stock, va), asm('call 0x%X' % csym[stub], va), 'sniper zoom')
    tpatch(0x81721, asm('call 0x81B51', 0x81721), asm('call 0x%X' % csym['ots_stub'], 0x81721), 'shoulder camera')
    # shoulder view: its own right-stick aim in place of the orbit, and the player's shots sent to the crosshair
    tpatch(0x72F4A, asm('jmp 0x%X' % ORB, 0x72F4A), asm('jmp 0x%X' % csym['ots_cam_stub'], 0x72F4A), 'shoulder aim')
    for va, stock, stub, what in ((0xF0B5F, 0xF116B, 'vp_lock_stub', 'shoulder view: no lock-on'),
                                  (0x7D102, 0x942DB, 'vp_cycle_stub', 'shoulder view: the only view on foot')):
        tpatch(va, asm('call 0x%X' % stock, va), asm('call 0x%X' % csym[stub], va), what)
    # car camera (carcam.c): the right stick orbits, so the camera's look behind / left / right questions answer no
    for va, stock, stub in ((0x7325A, 0x1548B1, 'vp_look_b_stub'), (0x73284, 0x15496D, 'vp_look_l_stub'),
                            (0x7329C, 0x1549BB, 'vp_look_r_stub'), (0x170A70, 0x17161B, 'vp_car_aim_stub')):
        tpatch(va, asm('call 0x%X' % stock, va), asm('call 0x%X' % csym[stub], va), 'car camera')
    tpatch(0x172126, bytes.fromhex('8b87a8030000'), asm('call 0x%X' % csym['vp_car_gun_stub'], 0x172126) + b'\x90', 'drive-by side, cars')
    tpatch(0x1723E0, bytes.fromhex('807dfb007546'), asm('call 0x%X' % csym['vp_bike_gun_stub'], 0x1723E0) + b'\x90', 'drive-by side, bikes')
    # sprint fling: the ground-contact reach and the mid-air shove keep their 30 FPS size at 60
    tpatch(0xC56CF, bytes.fromhex('f30f5935703c2b00'), asm('call 0x%X' % csym['vp_ground_stub'], 0xC56CF) + b'\x90' * 3, 'ground reach')
    tpatch(0xC43D7, bytes.fromhex('f30f100d34382b00'), asm('call 0x%X' % csym['vp_shove_stub'], 0xC43D7) + b'\x90' * 3, 'mid-air shove')
    for va, what in ((0x16C0CD, 'shoulder shots'), (0x16E856, 'shoulder shotgun')):
        tpatch(va, asm('call 0xAAB4D', va), asm('call 0x%X' % csym['ots_shot_stub'], va), what)
    tpatch(0xC14B7, asm('call 0xECA22', 0xC14B7), asm('call 0x%X' % csym['ots_arm_stub'], 0xC14B7), 'shoulder arm')
    for va, stock, stub, what in ((0xEECD7, 0xF108B, 'ots_group_stub', 'shoulder strafe animations'),
                                  (0xC1CB8, 0x71612, 'ots_move_stub', 'shoulder strafe movement'),
                                  (0x16FA26, 0x169D3C, 'ots_flame_stub', 'shoulder flamethrower')):
        tpatch(va, asm('call 0x%X' % stock, va), asm('call 0x%X' % csym[stub], va), what)
    tpatch(0x16963D, bytes.fromhex('8b75f48b06'), asm('call 0x%X' % csym['ots_throw_stub'], 0x16963D), 'shoulder throw')
    # ---- 128MB ----
    flags, = struct.unpack_from('<I', d, 0x124)
    assert flags == 7, flags                              # mount + format utility drive, "limit to 64MB"
    d[0x124:0x128] = struct.pack('<I', flags & ~4)
    tpatch(0x125EE5, bytes.fromhex('893dec562c00'), asm('call 0x%X' % A_['RAM'], 0x125EE5) + b'\x90', 'ram budget')
    tpatch(0x93B96, asm('call 0x93EA6', 0x93B96), asm('call 0x%X' % csym['ctl_pad'], 0x93B96), 'pad update')
    build.ctl_sym = csym
    print('controls: %d bytes at 0x%X, %d at 0x%X' % (len(ctl), CTL_VA, len(ctl_vp), VP_VA))

    # ---- in-game cheat menu (cheats.c) ----
    cheats, cheats_far, muffle, cheats_exp, chsym = compile_cheats(dict(CTL_PAD=csym['ctl_pad'], SAVE_FN=A_['SAVE']))
    assert CHEAT_VA + len(cheats) <= CHEAT_END, len(cheats)
    place(CHEAT_VA, cheats, 'cheat menu')
    assert CHEAT_FAR + len(cheats_far) <= NEW_VA + NEW_SZ, len(cheats_far)
    place(CHEAT_FAR, cheats_far, 'cheat menu, far part')
    assert MUF_VA + len(muffle) <= HD_VA, len(muffle)
    place(MUF_VA, muffle, 'cheat menu, muffle')
    assert EXP_VA + len(cheats_exp) <= EXP_END, len(cheats_exp)
    place(EXP_VA, cheats_exp, 'cheat menu, experimental')
    for va in (0x11B526, 0x8D3D0):                          # package markers after the blips: HUD radar, pause map
        tpatch(va, asm('call 0x9F95E', va), asm('call 0x%X' % chsym['exp_blips_stub'], va), 'package markers')
    patch_pad = asm('call 0x%X' % csym['ctl_pad'], 0x93B96)
    tpatch(0x93B96, patch_pad, asm('call 0x%X' % chsym['cheat_pad_entry'], 0x93B96), 'cheat menu input')
    tpatch(0x8F85E, asm('call 0x113705', 0x8F85E), asm('call 0x%X' % chsym['cheat_draw_entry'], 0x8F85E), 'cheat menu draw')
    patch(0x5DBD2F, asm('call 0x5E5B7E', 0x5DBD2F), asm('call 0x%X' % chsym['cal_event'], 0x5DBD2F), 'calibration buttons')
    # screen calibration: White / Black put samples away, the cheat menu and counter samples go under the list window
    calls = [(0x5DBD77, 0x5E6225, 'cheat_list_entry'), (0x5E709F, 0x5DBC31, 'cheat_row_name'),
             (0x5E70D9, 0x5DBC31, 'cheat_row_mark'), (0x5E726F, 0x5DBC31, 'cheat_hint'), (0x5DB475, 0x5E5723, 'cheat_name')]
    calls += [(va, old, 'cheat_gate_' + name) for va, old, name in (
        (0x5E531B, 0x5DBC43, '15_rect'), (0x5E5347, 0x5DBC43, '15_rect'), (0x5E5382, 0x5DBC43, '15_rect'),
        (0x5E541C, 0x5DBC31, '15_text'), (0x5E5444, 0x5DBC31, '15_text'), (0x5E54FB, 0x5E0C01, '15_flush'),
        (0x5E5553, 0x5DBC31, '16_text'), (0x5E55DA, 0x5DBC43, '16_rect'), (0x5E5634, 0x5E0F6B, '16_quad'),
        (0x5E56AE, 0x5E0F6B, '17_quad'), (0x5E56E3, 0x5DBC31, '17_text'), (0x5E5714, 0x5DBC31, '18_text'))]
    for va, old, stub in calls:
        patch(va, asm('call 0x%X' % old, va), asm('call 0x%X' % chsym[stub], va), 'calibration toggles')
    # two more rows in the list: the cheat menu and the counter, before reset / Apply / Cancel
    patch(0x5E1333, bytes.fromhex('83f807761c'), jmp(0x5E1333, chsym['cheat_element']), 'calibration rows')
    patch(0x5E5F56, bytes.fromhex('85d2b915000000'), asm('call 0x%X' % chsym['cheat_step'], 0x5E5F56) + bytes.fromhex('eb31'),
          'calibration rows, up and down')
    patch(0x5D7F1D, bytes.fromhex('b827000000'), bytes.fromhex('b829000000'), 'calibration rows that take input')
    patch(0x5E627D, bytes.fromhex('c78578ffffff16000000'), bytes.fromhex('c78578ffffff18000000'), 'calibration row count')
    patch(0x5E6E60, bytes.fromhex('837d8812'), bytes.fromhex('837d8814'), 'calibration rows that open')
    for va in (0x5E6DDA, 0x5E6E67):
        patch(va, struct.pack('<I', 0x5E9F20), struct.pack('<I', chsym['row_names']), 'calibration row names')
    patch(0x5E6F7F, bytes.fromhex('83bd6cffffff0e89854cffffff'), asm('call 0x%X' % chsym['cheat_value'], 0x5E6F7F) + b'\x90' * 8,
          'calibration row values')
    patch(0x5DAC07, bytes.fromhex('bee4bc5d00'), asm('call 0x%X' % chsym['cheat_radar'], 0x5DAC07), 'calibration toggles')
    patch(0x5E3E25, bytes.fromhex('a10c092c00'), asm('call 0x%X' % chsym['cheat_hide_first'], 0x5E3E25), 'calibration toggles')
    patch(0x5E3FBA, bytes.fromhex('d98520feffff'), asm('call 0x%X' % chsym['cheat_hide_second'], 0x5E3FBA) + b'\x90',
          'calibration toggles')
    tpatch(0x1AB8FD, bytes.fromhex('891ef6470804'), asm('call 0x%X' % chsym['backdrop_stub'], 0x1AB8FD) + b'\x90',
           'menu backdrop to the screen edges')
    build.cheat_sym = chsym
    print('cheats: %d bytes at 0x%X, %d at 0x%X' % (len(cheats), CHEAT_VA, len(cheats_far), CHEAT_FAR))
    import json
    json.dump(dict(chsym, SAVE_FN=A_['SAVE'], FOLDERS=18), open('cheat_sym.json', 'w'))

    # ---- save lists (saves.c): 1.0 and 1.1 saves side by side, each kept as its own stock game keeps it ----
    saves, ssym = compile_saves()
    assert SAVE_VA + len(saves) <= NEW_VA + NEW_SZ, len(saves)
    place(SAVE_VA, saves, 'save lists')
    for va, stock, stub, what in (
            (0x1307E4, 0x67066, 'save_stub', 'load: saves from the other version'),
            (0x12FF2A, 0x66E74, 'write_stub', 'save: convert to the list being written'),
            (0x13096C, 0x1612DF, 'cranesload_stub', 'load: crane buildings'), (0x1309DD, 0x510C9, 'phonesload_stub', 'load: payphone buildings'),
            (0x130121, 0x161252, 'cranessave_stub', 'save: crane buildings'), (0x1301AC, 0x51069, 'phonessave_stub', 'save: payphone buildings'),
            (0x12FCF1, 0x1927B0, 'sign_stub', 'sign a written save'), (0x130EE6, 0x1927B0, 'sign_stub', 'check a save'),
            (0x1851B3, 0x182679, 'boot_stub', 'start-up: newest save of both lists'),
            (0x8E1A3, 0x569ED, 'newgame_stub', 'new game list'), (0x8E344, 0x569ED, 'newgame_stub', 'new game list'),
            (0x184BDB, 0x185B12, 'loadopen_stub', 'load page list'), (0x632A8, 0x186019, 'saveopen_stub', 'save screen list'),
            (0x131462, 0x130EBA, 'slotcheck_stub', 'slot list: note each save version'),
            (0x131501, 0x1995F8, 'date_stub', 'slot list: version and title ID'), (0x131548, 0x1995F8, 'date_stub', 'slot list: version and title ID'),
            (0x185DC3, 0x1311C1, 'savedir_stub', '1.1 save folder')):
        tpatch(va, asm('call 0x%X' % stock, va), asm('call 0x%X' % ssym[stub], va), what)
    tables = ((0x2B2694, 0x184ED7, 'loadkeys_stub'), (0x2B263C, 0x185D7C, 'savekeys_stub'),
              (0x2B26B4, 0x184FF4, 'loaddraw_stub'), (0x2B2640, 0x182E93, 'savedraw_stub'))
    for at, stock, stub in tables:
        o = rdata_off(at)
        assert struct.unpack_from('<I', d, o)[0] == stock, ('menu table', hex(at))
        struct.pack_into('<I', d, o, ssym[stub])
    # the certificate names 1.1 as an alternate title, with its key, so the XDK will sign for it
    c = struct.unpack_from('<I', d, 0x118)[0] - XBE_BASE
    assert struct.unpack_from('<I', d, c + 8)[0] == 0x5454000F and not any(d[c + 0x5C:c + 0x9C])
    struct.pack_into('<I', d, c + 0x5C, 0x54540073)
    d[c + 0xD0:c + 0xE0] = KEY11
    build.save_sym = ssym
    import json
    json.dump(dict(tables=tables, sym=ssym), open('save_sym.json', 'w'))
    print('save lists: %d bytes at 0x%X' % (len(saves), SAVE_VA))

    # ---- full-screen tabbed Crystal Config menu (crystal_menu.c): replaces the old popup's drawing and input ----
    menu, menu_far, sym = compile_menu(dict(SAVE_FN=A_['SAVE'], APPLY_FN=A_['APPLY'], TOGT_FN=A_['TOGT'], TOGS_FN=A_['TOGS'],
                                  TOGH_FN=A_['TOGH'], TOG2_FN=A_['TOG2'], TOG4_FN=A_['TOG4'], TOG8_FN=A_['TOG8'], MKDIR_FN=0x5E030A))
    assert not any(d[off(MENU_VA):off(MENU_VA) + len(menu)]) and MENU_VA + len(menu) <= CNT_VA
    place(MENU_VA, menu, 'crystal menu')
    assert MX_VA + len(menu_far) <= MX_END, len(menu_far)
    place(MX_VA, menu_far, 'crystal menu, far part')
    patch(0x5D95ED, jmp(0x5D95ED, 0x5DCCEA), jmp(0x5D95ED, sym['menu_draw_entry']), 'menu draw')
    patch(0x5D86AA, bytes.fromhex('837d0c01772d'), jmp(0x5D86AA, sym['menu_input_entry']) + b'\x90', 'menu input')
    patch(0x5D7EAE, bytes.fromhex('0fbae0087308'), jmp(0x5D7EAE, sym['menu_pad_entry']) + b'\x90', 'menu LT button')
    patch(0x5D5E90, b'\xe8' + struct.pack('<i', 0x5D8A72 - 0x5D5E95), b'\xe8' + struct.pack('<i', sym['menu_open_entry'] - 0x5D5E95), 'menu open')
    for va, old, name, what in ((0x185556, 'a258522c00', 'KTRL', 'small-page trails'), (0x1855B0, '880d7a0e4400', 'KHUD', 'HUD toggle'),
                                (0x18558F, 'a37c0e4400', 'KRAD', 'stock radar toggle'), (0x5D5F86, 'a3f44b5a00', 'KRADF', 'radar apply')):
        (tpatch if va < 0x200000 else patch)(va, bytes.fromhex(old), jmp(va, A_[name]) + b'\x90' * (len(old) // 2 - 5), 'keep ' + what)
    # D:\modpacks used to be created at every start. On Xbox 360 that may crash, so only Mod Hub creates it, on request.
    patch(0x5E8362, b'\xe8' + struct.pack('<i', 0x5E030A - 0x5E8367), b'\x90' * 5, 'no modpacks folder at start-up')
    # ---- Trails split into its parts (trails.c): lighting, colour boost and motion blur switch separately ----
    tpatch(0x12EFB1, bytes.fromhex('a058522c00'), asm('call 0x%X' % sym['trl_light'], 0x12EFB1), 'trails lighting')
    tpatch(0x11D760, bytes.fromhex('381d58522c00'), asm('call 0x%X' % sym['trl_pass'], 0x11D760) + b'\x90', 'trails pass')
    tpatch(0x11DB98, asm('call 0x278090', 0x11DB98), asm('call 0x%X' % sym['trl_const_stub'], 0x11DB98), 'trails blur colour')
    # ---- the game's Display page leads to Crystal Config and nowhere else (display_page.c) ----
    patch(0x5D50A2, jmp(0x5D50A2, 0x1A75A0), jmp(0x5D50A2, sym['dsp_text_entry']), 'display page text')
    patch(0x5D5033, asm('call 0x1AF920', 0x5D5033), asm('call 0x%X' % sym['dsp_draw'], 0x5D5033), 'display page draw')
    patch(0x5D69A9, asm('call 0x5D65E5', 0x5D69A9), asm('call 0x%X' % sym['popup_fill'], 0x5D69A9), 'display page: no backdrop for the A button')
    patch(0x5D512B, asm('call 0x5D5CAA', 0x5D512B), asm('call 0x%X' % sym['dsp_pad'], 0x5D512B), 'display page buttons')
    patch(0x5D50F6, asm('call 0x5D5D47', 0x5D50F6), asm('call 0x%X' % sym['dsp_auto'], 0x5D50F6), 'display page: one press in, one press out')
    # the row that opens Crystal Config is now the top one (menu keyframe 40; it was the fifth, 44), and the fourth
    # row (43) no longer switches the HUD
    patch(0x5D5CE8, bytes.fromhex('83eb2b09ce83fb01'), bytes.fromhex('83eb2809ce83fb00'), 'display page: A on the top row')
    patch(0x5D5D9C, bytes.fromhex('83f82b'), bytes.fromhex('83f87f'), 'display page: no HUD row')
    patch(0x5D5DB7, bytes.fromhex('83f82c'), bytes.fromhex('83f828'), 'display page: open from the top row')
    patch(0x5D5EB7, bytes.fromhex('83f82c'), bytes.fromhex('83f828'), 'display page: stays open on the top row')
    patch(0x5D584A, bytes.fromhex('837de42c'), bytes.fromhex('837de428'), 'display page: drawn on the top row')
    build.sym = sym
    print('menu: %d bytes at 0x%X' % (len(menu), MENU_VA))

    # ---- crystal radar: embedded ring and north crystal, unless the active pack ships its own models\hud.txd ----
    radar, rsym = compile_radar(A_['RES2'])
    assert RADAR_VA + len(radar) <= CTL_VA
    place(RADAR_VA, radar, 'crystal radar')
    assert SAVE_VA + len(saves) <= DEF_VA and WPN_VA + len(WPN_BYTES[0]) <= MUF_VA and MUF_VA + 0x1000 <= HD_VA, (len(saves), len(WPN_BYTES[0]))
    assert WPN_VA + len(WPN_BYTES[0]) <= HD_VA
    place(WPN_VA, WPN_BYTES[0], 'weapon icons')
    art = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hd_art.bin')   # drawn from the game's files: not in the repo
    if os.path.exists(art):
        hd = open(art, 'rb').read()
        assert HD_VA + len(hd) <= NEW_VA + NEW_SZ, len(hd)
        place(HD_VA, hd, 'weapon icon art')
    else:
        print('weapon icon art: no hd_art.bin, the stock icons stay')
    print('weapon icons: %d bytes at 0x%X' % (len(WPN_BYTES[0]), WPN_VA))
    for va, stub in ((0x11B3C1, 'radar_disc_stub'), (0x11B514, 'radar_disc_stub')):
        tpatch(va, asm('call 0x1259C0', va), asm('call 0x%X' % rsym[stub], va), 'radar ring')
    tpatch(0x9FADE, asm('call 0xA1AC2', 0x9FADE), asm('call 0x%X' % rsym['radar_north_stub'], 0x9FADE), 'radar north')
    patch(0x5E3C67, bytes.fromhex('ba209b5100'), asm('call 0x%X' % rsym['radar_cal_stub'], 0x5E3C67), 'calibration radar')
    # ---- HUD restyle (hud.c): font1 after load, weapon rim, crosshair, player arrow, help box rim ----
    for va, old, stub, tag in ((0x11319B, 0x124FAF, 'hud_font_stub', 'font1 load'),
                               (0x118DB5, 0x1CE490, 'hud_ras_stub', 'weapon icon raster'),
                               (0x118E99, 0x5ECDA0, 'hud_xlu_stub', 'weapon icon A'),
                               (0x118FB4, 0x5ECDD0, 'hud_rect_stub', 'weapon icon B'),
                               (0x118A1A, 0x5DC92B, 'hud_cross_stub', 'crosshair'),
                               (0x9FA7E, 0xA19B2, 'hud_arrow_stub', 'player arrow'),
                               (0x11BFB5, 0x5DC7AE, 'hud_help_stub', 'help text'),
                               (0x113E48, 0x1259D5, 'hud_box_stub', 'help box'),
                               (0x8F836, 0x118232, 'hud_draw_stub', 'shoulder crosshair')):
        tpatch(va, asm('call 0x%X' % old, va), asm('call 0x%X' % rsym[stub], va), tag)
    # cutscene bars (adaptive: even heights) and subtitles (inside the bottom bar, on a translucent backing)
    patch(0x5DCAF8, asm('call 0x5E3803', 0x5DCAF8), asm('call 0x%X' % rsym['hud_bars_stub'], 0x5DCAF8), 'even cutscene bars')
    for va in (0x11B9D3, 0x11BAF5):
        tpatch(va, asm('call 0x5DBB55', va), asm('call 0x%X' % rsym['hud_sub_stub'], va), 'subtitle backing')
    # helicopter rotor spin-up / wind-down were fixed steps per frame (twice as fast at 60 FPS): now per unit of time
    for va, old, stub in ((0x13A6D8, 'f30f5805ec382b00', 'hud_rotor_up_stub'), (0x444B8, 'f30f5805ec382b00', 'hud_rotor_up_stub'),
                          (0x13A6EA, 'f30f5805883e2b00', 'hud_rotor_rc_stub'), (0x13A601, 'f30f100530382b00', 'hud_rotor_down_stub')):
        tpatch(va, bytes.fromhex(old), asm('call 0x%X' % rsym[stub], va) + b'\x90' * 3, 'rotor timing')
    # calibration screen: the sample weapon gets the real frame in place of four hand-drawn box lines the HUD never had
    patch(0x5E49D8, bytes.fromhex('68f7c261ff536800000040'),
          asm('call 0x%X' % rsym['hud_cal_rim_stub'], 0x5E49D8) + jmp(0x5E49DD, 0x5E4A86) + b'\x90', 'calibration weapon frame')
    # calibration screen: the mission title sample is drawn like a real title, and the real title follows its handle
    # (it used to move with the "Mission Passed" handle, and the sample with a different message)
    for va, old, stub in ((0x5E4F5C, 0x5DBC31, 'hud_cal_title_stub'), (0x5E4712, 0x5E3A2D, 'hud_cal_mark_stub')):
        patch(va, asm('call 0x%X' % old, va), asm('call 0x%X' % rsym[stub], va), 'calibration mission title')
    tpatch(0x11CFBC, asm('call 0x5DBB5C', 0x11CFBC), asm('call 0x5DBB6A', 0x11CFBC), 'mission title handle')
    build.radar_sym = rsym
    print('radar: %d bytes at 0x%X' % (len(radar), RADAR_VA))

    # ---- region / media safety (same three edits as the RadMod XBE): certificate allowed-media = any, region = all,
    # certificate flag word 0x35C = 2, and the media check at VA 0x195AF7 (jge) becomes an unconditional jump.
    assert bytes(d[0x220:0x228]) == bytes.fromhex('0200000001000000'), 'unexpected certificate'
    d[0x220:0x228] = bytes.fromhex('ff010040') + struct.pack('<I', 7)
    assert d[0x35C] == 3; d[0x35C] = 2
    assert d[0x185AF7] == 0x7D; d[0x185AF7] = 0xEB
    patch(0x5D5302, bytes.fromhex('a358405d00'), jmp(0x5D5302, A_['HFA']), 'abort latch fix')
    patch(0x5E8139, bytes.fromhex('8b150cd05e00391508d05e00740f'), jmp(0x5E8139, A_['HGT']), 'mod hub empty gate')

    # ---- optional diagnostic trace of the Crystal Config / Mod Hub mode machine -> T:\CrystalHD.log ----
    if diag:
        CNT = 0x600F50
        LOGP = b'T:\\CrystalHD.log\0'
        def logfn(a):
            z = ZERO0.replace('0x5EC2D4', '0x%X' % a['LOGPATH'])
            return ('push ebp\nmov ebp,esp\npushfd\npushad\nmov esi,ebp\nsub esp,0x100\nmov ebp,esp\nadd ebp,0xC0\n' + z + open_call(0xC0100080, 0, 0x80, 3, 0x62).replace('L_fail', 'L_lf') + """
            cmp dword ptr [0x%(C)X],0x800
            jae L_lf
            mov eax,[0x%(C)X]
            inc dword ptr [0x%(C)X]
            mov [ebp-0x70],eax
            lea ecx,[eax+eax*2]
            shl ecx,3
            mov [ebp-0x8C],ecx
            mov edx,[esi+8]
            mov [ebp-0x88],edx
            mov edx,[esi+0xC]
            mov [ebp-0x84],edx
            mov edx,[esi+0x10]
            mov [ebp-0x80],edx
            mov edx,[esi+0x14]
            mov [ebp-0x7C],edx
            rdtsc
            mov [ebp-0x78],eax
            mov eax,[ebp-0x70]
            mov [ebp-0x74],eax
            push 1
            push 24
            mov eax,ebx
            mov ecx,[ebp-0x8C]
            lea edx,[ebp-0x88]
            call 0x5DECDB
            add esp,8
            push ebx
            call dword ptr [0x28DF6C]
          L_lf:
            add esp,0x100
            popad
            popfd
            pop ebp
            ret""" % dict(C=CNT))
        # record layout written: [ebp-0x50]=tag,[-0x4C]=a,[-0x48]=b,[-0x44]=c,[-0x60]? kept contiguous below
        def st_in(a):   # 0x5DCB6D: log event/mode/selected row, then the original cmp
            return ('pushfd\npushad\nxor eax,eax\ntest ebx,ebx\nje L_n\nmov eax,[ebx+4]\nL_n:\npush eax\npush dword ptr [0x5ED020]\n'
                    'push dword ptr [ebp+0xC]\npush 1\ncall 0x%X\nadd esp,16\npopad\npopfd\ncmp dword ptr [0x5ED020],0\njmp 0x5DCB74') % a['LOG']
        def st_exit(a):  # 0x5DE7F8: call 0x5E7CCB (root Back / exit)
            return ('pushfd\npushad\npush ebx\npush dword ptr [0x5ED020]\npush eax\npush 2\ncall 0x%X\nadd esp,16\npopad\npopfd\njmp 0x5E7CCB') % a['LOG']
        def st_m0(a):    # 0x5E8183: mode -> 0
            return ('mov [0x5ED020],edx\npushfd\npushad\npush dword ptr [ebp+0xC]\npush dword ptr [esi+4]\npush edx\npush 3\ncall 0x%X\nadd esp,16\npopad\npopfd\njmp 0x5E8189') % a['LOG']
        def st_m1(a):    # 0x5E8156: mode -> 1
            return ('mov dword ptr [0x5ED020],1\npushfd\npushad\npush dword ptr [ebp+0xC]\npush dword ptr [esi+4]\npush edx\npush 4\ncall 0x%X\nadd esp,16\npopad\npopfd\njmp 0x5E8160') % a['LOG']
        def st_ent(a):   # 0x5D8620: page input dispatcher entry: type | busy<<16, selection, event
            return ('pushfd\npushad\nmov ebx,[ebp+8]\nxor eax,eax\nxor ecx,ecx\nxor edx,edx\ntest ebx,ebx\nje L_e\nmov eax,[ebx]\nmov ecx,[ebx+8]\nshl ecx,16\nor eax,ecx\nmov edx,[ebx+4]\nL_e:\n'
                    'push dword ptr [ebp+0xC]\npush edx\npush eax\npush 6\ncall 0x%X\nadd esp,16\npopad\npopfd\nmov ebx,[ebp+8]\ntest ebx,ebx\njmp 0x5D8625') % a['LOG']
        def st_cnt(a):   # 0x5D8651: selection vs row count
            return ('pushfd\npushad\npush eax\npush dword ptr [ebx+4]\npush dword ptr [ebx]\npush 5\ncall 0x%X\nadd esp,16\npopad\npopfd\nmov edx,[ebx+4]\ncmp edx,eax\njmp 0x5D8656') % a['LOG']
        def st_abort(a):  # 0x5D52EB: session abort, eax = reason code
            return ('pushfd\npushad\npush dword ptr [esp+0x24]\npush dword ptr [0x5D4058]\npush eax\npush 9\ncall 0x%X\nadd esp,16\npopad\npopfd\n'
                    'push ebp\nmov [0x5D4050],eax\njmp 0x5D52F1') % a['LOG']
        def st_rnd(a):    # 0x5D95F9: render function entry (page, descriptor), only while Mod Hub mode != 0
            L = a['LOG']
            return ('mov ebx,[ebp+8]\nmov edi,[ebp+0xC]\ncmp dword ptr [0x5ED020],0\nje L_x\ntest ebx,ebx\nje L_x\ntest edi,edi\nje L_x\n'
                    'pushfd\npushad\n'
                    'push dword ptr [ebx+4]\npush dword ptr [ebx]\npush ebx\npush 10\ncall 0x%(L)X\nadd esp,16\n'
                    'push dword ptr [0x5ED020]\npush dword ptr [ebx+0xEC]\npush dword ptr [ebx+8]\npush 11\ncall 0x%(L)X\nadd esp,16\n'
                    'push dword ptr [edi+0xC]\npush dword ptr [edi+8]\npush dword ptr [edi+4]\npush 12\ncall 0x%(L)X\nadd esp,16\n'
                    'push dword ptr [0x5ED004]\npush dword ptr [edi+0x14]\npush dword ptr [edi+0x10]\npush 13\ncall 0x%(L)X\nadd esp,16\n'
                    'popad\npopfd\nL_x:\njmp 0x5D95FF') % dict(L=L)
        def st_bail(a):   # 0x5D9607: render returns 0
            return ('cmp dword ptr [0x5ED020],0\nje L_b\npushfd\npushad\npush edx\npush esi\npush eax\npush 14\ncall 0x%X\nadd esp,16\n'
                    'popad\npopfd\nL_b:\nxor eax,eax\njmp 0x5D9DBB') % a['LOG']
        def st_ok(a):     # 0x5D9DB6: render returns 1
            return ('cmp dword ptr [0x5ED020],0\nje L_o\npushfd\npushad\npush 0\npush 0\npush 0\npush 15\ncall 0x%X\nadd esp,16\n'
                    'popad\npopfd\nL_o:\nmov eax,1\njmp 0x5D9DBB') % a['LOG']
        def st_fin(a):    # 0x5D6A08: page draw wrapper final checks
            L = a['LOG']
            return ('cmp dword ptr [0x5ED020],0\nje L_f\npushfd\npushad\n'
                    'push dword ptr [ebp-0x128]\npush dword ptr [ebp-0x130]\npush ebx\npush 16\ncall 0x%(L)X\nadd esp,16\n'
                    'push dword ptr [ebp-0x124]\npush dword ptr [ebp-0x10]\npush dword ptr [ebp-0x118]\npush 17\ncall 0x%(L)X\nadd esp,16\n'
                    'popad\npopfd\nL_f:\ntest ebx,ebx\nje L_z\njmp 0x5D6A10\nL_z:\njmp 0x5D66D6') % dict(L=L)
        dit = [('DFN', st_fin, 4), ('DBL', st_bail, 4), ('DOK', st_ok, 4), ('DRN', st_rnd, 4), ('DAB', st_abort, 4), ('DEN', st_ent, 4), ('DCN', st_cnt, 4), ('LOGPATH', LOGP, 1), ('LOG', logfn, 4), ('DIN', st_in, 4), ('DEX', st_exit, 4), ('DM0', st_m0, 4), ('DM1', st_m1, 4)]
        dsz = {nm: (len(v) if isinstance(v, bytes) else len(asm(v(Dummy()), 0x601800))) for nm, v, al in dit}
        for nm, v, al in dit:
            A_[nm] = gap(dsz[nm], al); o = off(A_[nm]); d[o:o + dsz[nm]] = b'\xA5' * dsz[nm]
        for nm, v, al in dit:
            o = off(A_[nm]); d[o:o + dsz[nm]] = bytes(dsz[nm])
            blob = v if isinstance(v, bytes) else asm(v(A_), A_[nm])
            assert len(blob) == dsz[nm], nm
            place(A_[nm], blob, nm)
        patch(0x5DCB6D, bytes.fromhex('833d20d05e0000'), jmp(0x5DCB6D, A_['DIN']) + b'\x90\x90', 'diag in')
        patch(0x5DE7F8, bytes.fromhex('e8cee4ffff'.replace('cee4ffff', '')) if False else d[off(0x5DE7F8):off(0x5DE7F8) + 5], asm('call 0x%X' % A_['DEX'], 0x5DE7F8), 'diag exit')
        patch(0x5E8183, bytes.fromhex('89 15 20 d0 5e 00'.replace(' ', '')), jmp(0x5E8183, A_['DM0']) + b'\x90', 'diag m0')
        patch(0x5E8156, bytes.fromhex('c7 05 20 d0 5e 00 01 00 00 00'.replace(' ', '')), jmp(0x5E8156, A_['DM1']) + b'\x90' * 5, 'diag m1')
        patch(0x5D8620, bytes.fromhex('8b5d0885db'), jmp(0x5D8620, A_['DEN']), 'diag entry')
        patch(0x5D8651, bytes.fromhex('8b530439c2'), jmp(0x5D8651, A_['DCN']), 'diag count')
        patch(0x5D95F9, bytes.fromhex('8b5d088b7d0c'), jmp(0x5D95F9, A_['DRN']), 'diag render')
        patch(0x5D9607, bytes.fromhex('31c0e9ad070000'), jmp(0x5D9607, A_['DBL']), 'diag bail')
        patch(0x5D9DB6, bytes.fromhex('b801000000'), jmp(0x5D9DB6, A_['DOK']), 'diag ok')
        patch(0x5D6A08, bytes.fromhex('85db0f84c6fcffff'), jmp(0x5D6A08, A_['DFN']), 'diag final')
        patch(0x5D52EB, bytes.fromhex('55a350405d00'), jmp(0x5D52EB, A_['DAB']), 'diag abort')
        print('diag trace hooks installed')

    # ---- section digest for .crcode ----
    so = struct.unpack('<I', d[0x120:0x124])[0] - XBE_BASE
    n = struct.unpack('<I', d[0x11C:0x120])[0]
    fixed = 0
    for i in range(n):
        o = so + i * 56
        na = struct.unpack('<I', d[o + 20:o + 24])[0] - XBE_BASE
        if bytes(d[na:na + 8]) == b'.crcode\0' or bytes(d[na:na + 6]) == b'.text\0' or bytes(d[na:na + 5]) == b'.crx\0':
            ro, rs = struct.unpack('<II', d[o + 12:o + 20])
            d[o + 36:o + 56] = hashlib.sha1(struct.pack('<I', rs) + bytes(d[ro:ro + rs])).digest()
            fixed += 1
    assert fixed == 3, 'expected to re-digest .text, .crcode, .crx'


    build.map = A_
    return bytes(d)


def parse_parts(parts):
    return dict(case='case' in parts, ammo='ammo' in parts, accel='accel' in parts, stick='stick' in parts)


if __name__ == '__main__':
    src = open(sys.argv[1], 'rb').read()
    parts = sys.argv[3] if len(sys.argv) > 3 else 'case,ammo,accel,stick'
    out = build(src, diag='diag' in parts, **parse_parts(parts))
    open(sys.argv[2], 'wb').write(out)
    print('wrote', sys.argv[2], len(out), 'bytes')
