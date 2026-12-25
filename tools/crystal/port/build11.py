#!/usr/bin/env python3
"""Build the 1.1 Crystal XBE from a finished 1.0 Crystal XBE.   build11.py <crystal-1.0.xbe> <out.xbe>
With TARGET set (build_intl.sh) it builds a PAL or JPN revision instead."""
import sys, struct, hashlib, bisect, pickle, os
import keystone
from port import *                       # reads sys.argv[1]
from amap import XBE, x0, x1, md, fields

STOCK10 = x0.d; STOCK11 = x1.d
BASE = 0x10000
LO, HI_P, EXTRA = 0x5D4000, 0x632000, 0x632000      # P92's added sections are contiguous; one extra page for 1.1 stubs
SIZE = EXTRA + 0x1000 - LO
MOVE = 0x60000                                       # 1.1's language error screens and XTL ids go above Crystal
if os.environ.get('TARGET'):
    MOVE = 0x61000                                   # on some PAL builds 0x60000 lands a few bytes short
INTL = os.environ.get('TARGET')
if INTL:
    import intl
h = intl.h if INTL else lambda a: a          # a 1.1 address -> the same place in the build being made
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
    skip = any(lo <= x < hi for x in HUD_BY_HAND | MODE_DROPPED) if not INTL else lo not in code   # compiled differently
    if skip:
        by_hand.append((lo, hi)); continue
    n = code[lo].most_common(1)[0][0]
    old0 = list(md.disasm(x0.bytes(lo, hi - lo), lo)); old1 = list(md.disasm(x1.bytes(n, hi - lo), n))
    assert [norm(i) for i in old0] == [norm(i) for i in old1], ('target differs at %x -> %x' % (lo, n),
                                                              [(i.mnemonic, i.op_str) for i in old0], [(i.mnemonic, i.op_str) for i in old1])
    out, va = bytearray(), lo
    newins = list(md.disasm(P.bytes(lo, hi - lo), lo))
    assert sum(i.size for i in newins) == hi - lo, 'undecodable patch at %x' % lo
    for i in newins:
        here = n + (i.address - lo)
        inside = [f for f in fields(i) if f[2] == 'rel' and lo <= f[3] < hi]
        out += bytes(i.bytes) if inside else move(i, here)
    put(n, out); applied += 1
if INTL:
    print('done by hand (compiled differently):', [hex(lo) for lo, hi in by_hand])
def dropped(x): return any(lo <= x < hi for lo, hi in by_hand)

# ---- 3. the places 1.1 compiled differently ----------------------------------------------------------------------------
def call(at, to, n):  return asm('call 0x%X' % to, at) + b'\x90' * (n - 5)
def jmp(at, to, n=5): return b'\xe9' + struct.pack('<i', to - (at + 5)) + b'\x90' * (n - 5)
def stock(va, n): return x1.bytes(va, n)
SHAPE = struct.unpack('<I', x1.bytes(h(0x11AB24) + 4, 4))[0]

# HUD: the three calls Crystal wraps (where they were not carried over above), then the screen-shape divisions
for at, one0, to in ((0x118CC5, 0x11866F, 0x5DC92B), (0x11B095, 0x11AA81, 0x5DB13D), (0x11B63E, 0x11B028, 0x5DC8AA)):
    if INTL and not dropped(one0): continue
    a = h(at); old = stock(a, 5); assert old[0] == 0xE8, 'no call at %x' % a
    put(a, call(a, to, 5), old)
for at, reg, to in ((0x11AB24, 'xmm2', 0x5DCA17), (0x11ACAA, 'xmm1', 0x5DBC86)):
    a = h(at); put(a, call(a, to, 8), asm('divss %s, dword ptr [0x%X]' % (reg, SHAPE), a))
if INTL and dropped(0x11C5D8):                       # JPN: the same scale computed in xmm0, and a Japanese-only path
    for a in (h(0x11AB24) + (0x11C461 - 0x11A3A0), 0x11B731):
        put(a, call(a, 0x5DBC50, 8), asm('divss xmm0, dword ptr [0x%X]' % SHAPE, a))

# HUD: distance of the second right-hand item. 1.0: height/480/shape * (18 + 92*setting, or 110);
# 1.1 has no 18-unit indent on the first item and uses width/640 * 90, so keep that and apply the same two Crystal settings.
GAP = EXTRA
GAPAT = h(0x11B1A5)
INDENT = struct.unpack('<I', x1.bytes(GAPAT + 4, 4))[0]
def named(src, table):                               # game addresses written as 1.1 has them, moved to the target's
    for a, b in table.items(): src = src.replace('0x%X' % a, '0x%X' % b)
    return src
gap = asm(named("""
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
    ret""", {a: h(a) for a in (0x2C0EC8, 0x2B3EFC, 0x2B4050)}), GAP)
put(GAPAT, call(GAPAT, GAP, 8), asm('mulss xmm1, dword ptr [0x%X]' % INDENT, GAPAT))

# start-up screen-mode check: 1.1 has its own routine (and already copies the chosen size), so only the test changes
MODE = EXTRA + 0x100
if not INTL or intl.MODERN_MODE:
    AT = h(0x1757AF)
    MODEMAP = {a: h(a) for a in (0x2C0ECC, 0x1757D7, 0x1757D2, 0x175699, 0x1757B4)}
    mode = asm(named("""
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
    jmp 0x1757B4""", MODEMAP), MODE)
    put(AT, jmp(AT, MODE), asm('call 0x%X' % MODEMAP[0x175699], AT))
else:                                                # PAL on the 1.0 title ID: its own test, refresh rate in eax
    mode = asm("""
    pop eax
    cmp dword ptr [0x%X], 0x500
    jne sd
    cmp dword ptr [ebp - 0x1C], 0x500
    jne 0x%X
    cmp dword ptr [ebp - 0x18], 0x2D0
    jne 0x%X
    cmp dword ptr [ebp - 0x14], 0x20
    jne 0x%X
    test byte ptr [ebp - 0x10], 1
    je 0x%X
    jmp 0x%X
sd:
    cmp dword ptr [ebp - 0x1C], 0x280
    jne 0x%X
    jmp 0x%X""" % (tr(0x2C090C), intl.NEXT, intl.NEXT, intl.NEXT, intl.NEXT, intl.MATCHED, intl.NEXT, intl.TEST + 10), MODE)
    put(intl.TEST, jmp(intl.TEST, MODE, 8), asm('cmp dword ptr [ebp - 0x1C], 0x280\npop eax', intl.TEST))
body[GAP - LO:GAP - LO + len(gap)] = gap
body[MODE - LO:MODE - LO + len(mode)] = mode
if INTL:
    for at, val in intl.OWN.values():
        body[at - LO:at - LO + 4] = val
    if intl.OWN: print('constants brought along:', [hex(t) for t in intl.OWN])

# the game's own tables in .rdata that Crystal repoints (the save pages' virtual functions)
ssym = json.load(open('/tmp/w/save_sym.json'))
# (not every table address appears in code, so each is found by the routine it points to; the one shared routine
# sits right after the save screen's own)
rd = [q for q in x1.secs if q['name'] == '.rdata'][0]
blob = bytes(STOCK11[rd['ra']:rd['ra'] + rd['rs']])
def only(fn):
    hits = [rd['va'] + o for o in range(0, len(blob) - 3, 4) if u32(blob, o) == tr(fn, rel=True)]
    assert len(hits) == 1, ('table entry', hex(fn), hits)
    return hits[0]
for at, stock, stub in ssym['tables']:
    at11 = only(0x185D7C) + 4 if stock == 0x182E93 else only(stock)
    put(at11, struct.pack('<I', ssym['sym'][stub]), struct.pack('<I', tr(stock, rel=True)))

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

if INTL:
    title = struct.unpack_from('<I', x1.d, u32(x1.d, 0x118) - BASE + 8)[0]
    assert title in (0x5454000F, 0x54540073), hex(title)
    o = ssym['sym']['home_list'] - LO
    assert body[o] == 0
    body[o] = 1 if title == 0x5454000F else 2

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
