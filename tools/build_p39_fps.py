#!/usr/bin/env python3
"""Build Crystal P39 (60 FPS toggle) from Crystal-P38-HUD.xbe.

Usage: build_p39_fps.py <P38.xbe> <out.xbe> [parts]   parts = boot,menu,heal (default both; 'boot' or 'menu' alone for bisecting)

What it does (all inside the existing .crcode section; .text is untouched):
  * Stock Rev0 limits to 30 FPS via D3DPRESENT_INTERVAL_TWO_OR_IMMEDIATE
    (0x80000002) in the present-parameters struct built at 0x1751FA. The
    P38 hook at 0x175201 -> 0x5DA8D0 is extended to store 0x80000001
    (ONE_OR_IMMEDIATE) when CrystalHD.ini says 60 FPS.
  * The setting lives in the existing Resolution digit of [Config]:
      bit0 = Auto SD (stock meaning), bit1 = 60 FPS.
    Resolution=0/1 (all existing INIs) therefore stay valid = 30 FPS.
  * New Crystal Config row "Frame Rate" (action id 7) before Back.
Every original byte is asserted before patching.
"""
import hashlib, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

XBE_BASE, CR_VA, CR_RAW, CR_SZ = 0x10000, 0x5D5000, 0x2EE000, 0x18000
ks = Ks(KS_ARCH_X86, KS_MODE_32)


def asm(code, addr):
    enc, _ = ks.asm(code, addr)
    return bytes(enc)


# ---- layout of new code in the free tail of .crcode (0x5EC460..0x5ED000) ----
A = dict(STR=0x5EC470, MAP=0x5EC4A0, LBL=0x5EC4E0, VAL=0x5EC520, HND=0x5EC570,
         TOG=0x5EC5B0, VLD=0x5EC5F0, PK1=0x5EC610, PK2=0x5EC620, BOOT=0x5EC630,
         PEEK=0x5EC680)
S_NAME, S_30, S_60 = A['STR'], A['STR'] + 11, A['STR'] + 18
RES = 0x5D4017  # Resolution byte: bit0 = Auto SD, bit1 = 60 FPS


def build(src, boot=True, menu=True, heal=False):
    d = bytearray(src)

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

    def jmp(va, target): return asm('jmp 0x%X' % target, va)

    if menu:
        # ---- strings ----
        place(A['STR'], b'Frame Rate\0' + b'30 FPS\0' + b'60 FPS\0', 'strings')

        # ---- row -> action mapper (rows after Calibration[/Radar]: 4,5,6,7,2) ----
        m = '''
            cmp edx,1 ; je r4
            cmp edx,2 ; je r5
            cmp edx,3 ; je r6
            cmp edx,4 ; je r7
            cmp edx,5 ; je r2
            xor eax,eax ; ret
          r4: mov eax,4 ; ret
          r5: mov eax,5 ; ret
          r6: mov eax,6 ; ret
          r7: mov eax,7 ; ret
          r2: mov eax,2 ; ret'''
        place(A['MAP'], asm(m, A['MAP']), 'mapper')
        patch(0x5DCB32, bytes.fromhex('83fa01741e'), jmp(0x5DCB32, A['MAP']), 'mapper hook')

        # ---- row count: 5 + radar  ->  6 + radar ----
        patch(0x5DE814, bytes.fromhex('83c005'), bytes.fromhex('83c006'), 'row count')

        # ---- row label ----
        l = '''
            cmp eax,7 ; jne n7
            mov eax,0x%X ; jmp 0x5D8615
          n7: cmp eax,6 ; jne 0x5DCBFB
            jmp 0x5DCBF1''' % S_NAME
        place(A['LBL'], asm(l, A['LBL']), 'label')
        patch(0x5DCBEC, bytes.fromhex('83f806750a'), jmp(0x5DCBEC, A['LBL']), 'label hook')

        # ---- value label ----
        v = '''
            cmp eax,7 ; jne n7
            mov eax,0x%X
            test byte ptr [0x%X],2
            je 0x5D9BD3
            mov eax,0x%X ; jmp 0x5D9BD3
          n7: cmp eax,6 ; je 0x5DE7A0
            jmp 0x5DCC4B''' % (S_30, RES, S_60)
        place(A['VAL'], asm(v, A['VAL']), 'value')
        patch(0x5DCC42, bytes.fromhex('83f806' '0f84551b0000'), jmp(0x5DCC42, A['VAL']), 'value hook')

        # ---- input: events 2/3/4 on the Frame Rate row toggle it ----
        h = '''
            cmp eax,7 ; jne n7
            cmp dword ptr [ebp+0xC],4 ; ja 0x5D86D6
            call 0x%X
            jmp 0x5D86D6
          n7: cmp eax,2 ; jne 0x5DCB93
            jmp 0x5DCB89''' % A['TOG']
        place(A['HND'], asm(h, A['HND']), 'handler')
        patch(0x5DCB84, bytes.fromhex('83f802750a'), jmp(0x5DCB84, A['HND']), 'handler hook')

        # ---- toggle: flip bit1 of RES, save through the Resolution save id (3) ----
        t = '''
            push ebp ; mov ebp,esp
            xor byte ptr [0x%X],2
            mov eax,3
            call 0x5E1426
            mov dword ptr [0x5D4FF4],eax
            test eax,eax ; jne ok
            xor byte ptr [0x%X],2
          ok: pop ebp ; ret''' % (RES, RES)
        place(A['TOG'], asm(t, A['TOG']), 'toggle')

    # ---- keep the Resolution row/toggle on bit0 only ----
    patch(0x5DCC67, bytes.fromhex('803d17405d0000'), bytes.fromhex('f605' '17405d00' '01'), 'res label bit0')
    patch(0x5E3977, bytes.fromhex('0f940517405d00'), bytes.fromhex('8035' '17405d00' '01'), 'res toggle')
    patch(0x5E3993, bytes.fromhex('0f940517405d00'), bytes.fromhex('8035' '17405d00' '01'), 'res revert')

    # ---- INI validators: Resolution digit may be 0..3 ----
    vd = '''
        mov ebx,1
        cmp eax,0x2D ; jne k
        mov ebx,3
      k: cmp eax,0x1F
        jmp 0x5DED57'''
    place(A['VLD'], asm(vd, A['VLD']), 'validator')
    patch(0x5DED52, bytes.fromhex('bb01000000'), jmp(0x5DED52, A['VLD']), 'validator hook')
    patch(0x5DEDC6, b'\x01', b'\x03', 'legacy validator bound')

    # ---- early INI peek (720p decision): Auto SD is bit0 of the digit ----
    place(A['PK1'], asm('mov al,[ebp-0xB] ; and al,1 ; jmp 0x5E391A', A['PK1']), 'peek1')
    place(A['PK2'], asm('mov al,[ebp-0x13] ; and al,1 ; jmp 0x5E391A', A['PK2']), 'peek2')
    if boot:
        # copy of the peek that returns bit1 (60 FPS) -- build from ORIGINAL bytes first
        fo, fl = off(0x5E385B), 0x5E3924 - 0x5E385B
        fn = bytearray(d[fo:fo + fl])

        def rel(at, tgt_old, new_base):
            i = at - 0x5E385B
            assert fn[i] == 0xE8
            old = struct.unpack('<i', fn[i + 1:i + 5])[0]
            assert (at + 5 + old) == tgt_old
            fn[i + 1:i + 5] = struct.pack('<i', tgt_old - (new_base + i + 5))
        assert bytes(fn[0x0A:0x12]) == bytes.fromhex('8b4508' 'a21f405d00')
        fn[0x0A:0x12] = b'\x90' * 8                                   # drop video-flags store
        for at, tg in ((0x5E38D7, 0x5DECDB), (0x5E38F4, 0x5DED31), (0x5E390A, 0x5DED7F)):
            rel(at, tg, A['PEEK'])
        for at, old, new in ((0x5E38FD, '807df531', 'f645f502'), (0x5E3913, '807ded31', 'f645ed02'),
                             (0x5E3917, '0f94c0', '0f95c0')):
            i = at - 0x5E385B
            assert bytes(fn[i:i + len(old) // 2]) == bytes.fromhex(old), hex(at)
            fn[i:i + len(new) // 2] = bytes.fromhex(new)
        assert len(fn) == 201 and A['PEEK'] + len(fn) < CR_VA + CR_SZ

    # now apply the SD-decode patches to the original peek
    patch(0x5E38FD, bytes.fromhex('807df531eb14'), jmp(0x5E38FD, A['PK1']), 'peek new-format')
    patch(0x5E3913, bytes.fromhex('807ded31' '0f94c0'), jmp(0x5E3913, A['PK2']), 'peek legacy')
    if boot:
        place(A['PEEK'], bytes(fn), 'fps peek')

        # ---- boot: store ONE_OR_IMMEDIATE when 60 FPS is requested ----
        b = '''
            push eax ; push ecx ; push edx
            call 0x%X
            test eax,eax
            pop edx ; pop ecx ; pop eax
            je skip
            mov dword ptr [ebp-0x24],0x80000001
          skip: jmp 0x175208''' % A['PEEK']
        place(A['BOOT'], asm(b, A['BOOT']), 'boot stub')
        patch(0x5DA8E1, bytes.fromhex('0f8521a9b9ff'), asm('jne 0x%X' % A['BOOT'], 0x5DA8E1), 'boot jne')
        patch(0x5DA8EE, bytes.fromhex('e915a9b9ff'), jmp(0x5DA8EE, A['BOOT']), 'boot jmp')

    # ---- optional experiment: re-arm the Crystal Config hook on every hover frame ----
    if heal:
        hs = '''
            xor eax,eax
            mov dword ptr [0x5D4058],eax
            mov dword ptr [0x5D4060],eax
            jmp 0x5D5790'''
        place(0x5EC780, asm(hs, 0x5EC780), 'heal stub')
        patch(0x5D5789, bytes.fromhex('31c0a358405d00'), jmp(0x5D5789, 0x5EC780), 'heal hook')

    # ---- section digest for .crcode ----
    so = struct.unpack('<I', d[0x120:0x124])[0] - XBE_BASE
    n = struct.unpack('<I', d[0x11C:0x120])[0]
    for i in range(n):
        o = so + i * 56
        na = struct.unpack('<I', d[o + 20:o + 24])[0] - XBE_BASE
        if bytes(d[na:na + 8]) == b'.crcode\0':
            ro, rs = struct.unpack('<II', d[o + 12:o + 20])
            d[o + 36:o + 56] = hashlib.sha1(struct.pack('<I', rs) + bytes(d[ro:ro + rs])).digest()
            break
    else:
        raise SystemExit('.crcode section not found')
    return bytes(d)


if __name__ == '__main__':
    src = open(sys.argv[1], 'rb').read()
    parts = sys.argv[3] if len(sys.argv) > 3 else 'boot,menu'
    out = build(src, boot='boot' in parts, menu='menu' in parts, heal='heal' in parts)
    open(sys.argv[2], 'wb').write(out)
    print('wrote', sys.argv[2], len(out), 'bytes')
