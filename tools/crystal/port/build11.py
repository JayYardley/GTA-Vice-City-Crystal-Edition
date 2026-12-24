#!/usr/bin/env python3
"""Build the 1.1 Crystal XBE from a finished 1.0 Crystal XBE.   build11.py <crystal-1.0.xbe> <out.xbe>"""
import sys, struct, hashlib, bisect, pickle
import keystone
from port import *                       # reads sys.argv[1]
from amap import XBE, x0, x1, md, fields

STOCK10 = x0.d; STOCK11 = x1.d
BASE = 0x10000
LO, HI_P, EXTRA = 0x5D4000, 0x62E000, 0x62E000      # P92's added sections are contiguous; one extra page for 1.1 stubs
SIZE = EXTRA + 0x1000 - LO
MOVE = 0x5C000                                       # 1.1's language error screens and XTL ids go above Crystal
u32 = lambda d, o: struct.unpack_from('<I', d, o)[0]
ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
def asm(s, va): return bytes(ks.asm(s, va)[0])

# ---- 1. the added section's contents, with every game address rewritten ---------------------------------------------
body = bytearray(SIZE)
for s in NEW:
    body[s['va'] - LO:s['va'] - LO + s['rs']] = P.d[s['ra']:s['ra'] + s['rs']]
skipped = []
for a in sorted(seen):
    i = seen[a]
    try:
        new = move(i, a)
        assert len(new) == i.size, 'moved instruction changes size: %s %s -> %s' % (i.mnemonic, i.op_str, new.hex())
        body[a - LO:a - LO + i.size] = new
    except (Unmapped, AssertionError) as e:
        if not dead(a): skipped.append((hex(a), i.mnemonic, i.op_str, str(e)))
assert not skipped, skipped
assert len(body) == SIZE

# the cheat menu's tables hold game addresses as data: folder {title, items, count, parent}, item {label, .., fn, flag}
import json
cs_ = json.load(open('/tmp/w/cheat_sym.json'))
for k in range(cs_['FOLDERS']):
    items, n = struct.unpack_from('<IB', body, cs_['FOLDER'] + 12 * k + 4 - LO)
    for j in range(n):
        o = items + 16 * j - LO
        fn, flag = struct.unpack_from('<II', body, o + 8)
        struct.pack_into('<II', body, o + 8, tr(fn, rel=True) if fn else 0, tr(flag) if flag else 0)

# ---- 2. the patched places in the game itself -------------------------------------------------------------------------
d = bytearray(STOCK11)
HUD_BY_HAND = {0x11866F, 0x11AA81, 0x11B028, 0x11A4E5, 0x11A510, 0x11A69E, 0x11AAA9, 0x11AB7D, 0x11ADD6, 0x11C09C}
MODE_DROPPED = {0x1750C7, 0x175114}
def put(va, new, expect=None):
    o = x1.off(va)
    if expect is not None:
        assert bytes(d[o:o + len(expect)]) == expect, ('unexpected 1.1 bytes at %x' % va, bytes(d[o:o + len(expect)]).hex())
    d[o:o + len(new)] = new

applied, by_hand = 0, []
for name, lo, hi in SITES:
    if any(lo <= h < hi for h in HUD_BY_HAND | MODE_DROPPED):
        by_hand.append((lo, hi)); continue
    n = code[lo].most_common(1)[0][0]
    old0 = list(md.disasm(x0.bytes(lo, hi - lo), lo)); old1 = list(md.disasm(x1.bytes(n, hi - lo), n))
    assert [norm(i) for i in old0] == [norm(i) for i in old1], ('1.1 differs at %x -> %x' % (lo, n),
                                                              [(i.mnemonic, i.op_str) for i in old0], [(i.mnemonic, i.op_str) for i in old1])
    out, va = bytearray(), lo
    newins = list(md.disasm(P.bytes(lo, hi - lo), lo))
    assert sum(i.size for i in newins) == hi - lo, 'undecodable patch at %x' % lo
    for i in newins:
        here = n + (i.address - lo)
        inside = [f for f in fields(i) if f[2] == 'rel' and lo <= f[3] < hi]
        out += bytes(i.bytes) if inside else move(i, here)
    put(n, out); applied += 1

# ---- 3. the places 1.1 compiled differently ----------------------------------------------------------------------------
def call(at, to, n):  return asm('call 0x%X' % to, at) + b'\x90' * (n - 5)
def jmp(at, to, n=5): return b'\xe9' + struct.pack('<i', to - (at + 5)) + b'\x90' * (n - 5)
def stock(va, n): return x1.bytes(va, n)

# HUD: the three calls Crystal wraps, then the screen-shape divisions that still exist in 1.1
for at, was, to in ((0x118CC5, 0x1257AD, 0x5DC92B), (0x11B095, 0x180F3C, 0x5DB13D), (0x11B63E, 0x125FEF, 0x5DC8AA)):
    put(at, call(at, to, 5), asm('call 0x%X' % was, at))
for at, reg, to in ((0x11AB24, 'xmm2', 0x5DCA17), (0x11ACAA, 'xmm1', 0x5DBC86)):
    put(at, call(at, to, 8), asm('divss %s, dword ptr [0x52B53C]' % reg, at))

# HUD: distance of the second right-hand item. 1.0: height/480/shape * (18 + 92*setting, or 110);
# 1.1 has no 18-unit indent on the first item and uses width/640 * 90, so keep that and apply the same two Crystal settings.
GAP = EXTRA
gap = asm("""
    pushfd
    push ecx
    cmp dword ptr [0x5D4438], 0
    je keep
    cvtsi2ss xmm1, dword ptr [0x2C0EC8]
    mulss xmm1, dword ptr [0x2B3EFC]
    divss xmm1, dword ptr [0x5D4438]
keep:
    mov ecx, dword ptr [0x5D408C]
    cmp ecx, 7
    ja stockgap
    mov ecx, dword ptr [ecx*4 + 0x5DA980]
    cmp dword ptr [0x5D4FF0], 0
    je have
    mov ecx, 0x5D4C78
have:
    movzx ecx, byte ptr [ecx + 1]
    and ecx, 0xF
    jz stockgap
    sub esp, 16
    movups [esp], xmm0
    movss xmm0, dword ptr [ecx*4 + 0x5DA940]
    mulss xmm0, dword ptr [0x5DC68F]
    mulss xmm1, xmm0
    movups xmm0, [esp]
    add esp, 16
    jmp done
stockgap:
    mulss xmm1, dword ptr [0x2B4050]
done:
    pop ecx
    popfd
    ret""", GAP)
put(0x11B1A5, call(0x11B1A5, GAP, 8), asm('mulss xmm1, dword ptr [0x2B4050]', 0x11B1A5))

# start-up screen-mode check: 1.1 has its own routine (and already copies the chosen size), so only the test changes
MODE = EXTRA + 0x100
mode = asm("""
    cmp dword ptr [0x2C0ECC], 0x500
    jne original
    cmp dword ptr [esi], 0x500
    jne 0x1757D7
    cmp dword ptr [esi + 4], 0x2D0
    jne 0x1757D7
    cmp dword ptr [esi + 8], 0x20
    jne 0x1757D7
    test byte ptr [esi + 0xC], 1
    je 0x1757D7
    jmp 0x1757D2
original:
    call 0x175699
    jmp 0x1757B4""", MODE)
put(0x1757AF, jmp(0x1757AF, MODE), asm('call 0x175699', 0x1757AF))
body[GAP - LO:GAP - LO + len(gap)] = gap
body[MODE - LO:MODE - LO + len(mode)] = mode

# ---- 4. header: Crystal's certificate (same save folder and signing key as 1.0), section table, sizes -----------------
P92 = P.d
assert u32(P92, 0x184) == u32(d, 0x184), 'certificate sizes differ'
d[0x184:0x184 + u32(d, 0x184)] = P92[0x184:0x184 + u32(P92, 0x184)]
d[0x124:0x128] = P92[0x124:0x128]                    # initialisation flags
n, so = u32(d, 0x11C), u32(d, 0x120) - BASE
table = bytearray(d[so:so + 56 * n])
NEWTAB, REFS = 0x1080, 0x1080 + 56 * (n + 1) + 0x10
NAME = REFS + 8
assert not any(d[NEWTAB:NAME + 16]), 'header space in use'
def name_of(h): o = u32(h, 20) - BASE; return bytes(d[o:o + 16]).split(b'\0')[0]
moved = []
for k in range(n):
    h = table[56 * k:56 * k + 56]
    nm = name_of(h)
    if nm.startswith(b'BADFILE_') or nm == b'.XTLID':
        struct.pack_into('<I', h, 4, u32(h, 4) + MOVE); moved.append(nm.decode())
        if not moved[1:]:                            # first one shared its first page with BADFILE: own counter now
            struct.pack_into('<I', h, 28, REFS + BASE)
        table[56 * k:56 * k + 56] = h
assert len(moved) == 7, moved

raw = len(d)
assert raw % 0x1000 == 0
d += body
hdr = struct.pack('<IIIIIIIII', 7, LO, SIZE, raw, SIZE, NAME + BASE, 0, REFS + 2 + BASE, REFS + 2 + BASE)
table += hdr + hashlib.sha1(struct.pack('<I', SIZE) + bytes(body)).digest()
d[NEWTAB:NEWTAB + len(table)] = table
d[NAME:NAME + 9] = b'.crystal\0'
struct.pack_into('<I', d, 0x11C, n + 1)
struct.pack_into('<I', d, 0x120, NEWTAB + BASE)

# size of the loaded image, and digests of the sections that changed
end = 0
for k in range(n + 1):
    o = NEWTAB + 56 * k
    end = max(end, u32(d, o + 4) + u32(d, o + 8))
    nm = bytes(d[u32(d, o + 20) - BASE:][:8])
    if nm.startswith(b'.text\0'):
        ro, rs = u32(d, o + 12), u32(d, o + 16)
        d[o + 36:o + 56] = hashlib.sha1(struct.pack('<I', rs) + bytes(d[ro:ro + rs])).digest()
struct.pack_into('<I', d, 0x10C, end - BASE)

# no two loaded sections may overlap
spans = sorted((u32(d, NEWTAB + 56 * k + 4), u32(d, NEWTAB + 56 * k + 8)) for k in range(n + 1))
assert all(a + s <= b for (a, s), (b, _) in zip(spans, spans[1:])), 'sections overlap'

open(sys.argv[2], 'wb').write(d)
print('wrote', sys.argv[2], len(d), 'bytes;', applied, 'patch sites carried over,', len(by_hand), 'done by hand; md5', hashlib.md5(d).hexdigest())
