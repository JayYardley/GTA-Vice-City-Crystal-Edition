#!/usr/bin/env python3
"""Carry a finished 1.0 Crystal XBE over to the 1.1 XBE.   port.py <crystal-1.0.xbe> <out.xbe>"""
import pickle, struct, sys, hashlib, re, collections, os
import capstone
from capstone.x86 import X86_OP_IMM, X86_OP_MEM
from amap import XBE, x0, x1, md, fields, AMAP

import scan                                   # reads sys.argv[1]
from scan import P, injected, NEW

code, data = pickle.load(open(AMAP, 'rb'))
if not os.environ.get('TARGET'):
    code[0x11AFAF] = collections.Counter({0x11B5D5: 1})   # three look-alike draw calls in a row: the aligner skipped one
seen, bad, covered, _ = scan.full_all()
SITES = scan.sites()
NUM = re.compile(r'0x[0-9a-f]{5,}')

def ni(x, va):
    i = next(md.disasm(x.bytes(va, 16), va, 1), None)
    return i

def norm(i): return (i.mnemonic, NUM.sub('A', i.op_str), i.size)

# ---- address translation -------------------------------------------------------------------------------------------
def thunks(x):
    r = next(s for s in x.secs if s['name'] == '.rdata')
    out = {}
    for va in range(r['va'], r['va'] + 0x200, 4):
        v = struct.unpack('<I', x.bytes(va, 4))[0]
        if v & 0x80000000: out[va] = v & 0x7FFFFFFF
    return out
T0, T1 = thunks(x0), {o: v for v, o in thunks(x1).items()}

FIXED = {0x193969: 0x19496C, 0x194D40: 0x196555,     # XDK save calls: whole bodies identical
         0x2B04C4: 0x2B09F8,                         # the "U:\" string (what the save-root pointer holds in 1.1)
         0x2B4A80: 0x2B5040,                         # float 111.0
         0x1750DB: 0x1757D2, 0x17510E: 0x1757D2, 0x1750E7: 0x1757D7,
         0x1937FD: 0x194800}              # XDK: identical body     # the old mode-check stubs, unused in 1.1 (see hd_mode)
# numbers that happen to look like addresses (sizes, struct offsets, string lengths, masks, call-site-free constants)
CONST = {0x13B90, 0x141F0, 0x14300, 0x14340, 0x14344, 0x14418, 0x14520, 0x14528, 0x14960, 0x14A70, 0x370E7, 0x57000, 0xF00F0, 0xF0000,
         0x110010, 0x130012, 0x1FFFFE, 0x140013, 0x100001, 0x186A0, 0x200000, 0x202020, 0x2353FE, 0x176A50, 0x176A60}
SCALED = {0x16AAD1: 4}                               # add eax, table/4 ; [eax*4]

class Unmapped(Exception): pass
if os.environ.get('TARGET'):
    import intl
    intl.apply(code, data, FIXED)

def is_stock(t): return not injected(t) and bool(x0.sec(t))

def neighbour(t):
    keys = neighbour.keys
    import bisect
    i = bisect.bisect_left(keys, t)
    lo, hi = keys[i - 1], keys[i]
    dl = data[lo].most_common(1)[0][0] - lo; dh = data[hi].most_common(1)[0][0] - hi
    if dl == dh and hi - lo < 0x800 and x0.sec(t)['name'] != '.text':
        return t + dl
    raise Unmapped(hex(t))
neighbour.keys = sorted(data)

USED = {}
def tr(t, rel=False):
    if t in SCALED:
        k = SCALED[t]; v = tr(t * k); assert v % k == 0
        return v // k
    if not is_stock(t): return t
    if not rel and t in CONST: return t
    if t in FIXED: n, how = FIXED[t], 'by hand'
    elif t in T0: n, how = T1[T0[t]], 'kernel ordinal'
    elif rel:
        if t not in code: raise Unmapped('branch target ' + hex(t))
        n, how = code[t].most_common(1)[0][0], 'code'
    elif t in data:
        n, how = data[t].most_common(1)[0][0], 'data'
    elif t in code:
        n, how = code[t].most_common(1)[0][0], 'code'
    else:
        try:
            n, how = neighbour(t), 'neighbours'
        except Unmapped:
            if not os.environ.get('TARGET'): raise
            import bisect
            k = neighbour.keys[bisect.bisect_left(neighbour.keys, t) - 1]
            n, how = intl.constant(t, data[k].most_common(1)[0][0] + t - k), 'same value'
    USED[t] = (n, how)
    return n

def move(i, new_va):
    """one decoded instruction, re-encoded to run at new_va against the 1.1 addresses"""
    b = bytearray(i.bytes)
    for off, size, kind, val in fields(i):
        if kind == 'rel':
            t = tr(val, rel=True)
            d = t - (new_va + i.size)
            assert -(1 << (8 * size - 1)) <= d < (1 << (8 * size - 1)), 'branch out of range at %x' % i.address
            b[off:off + size] = (d & ((1 << (8 * size)) - 1)).to_bytes(size, 'little')
        elif kind == 'disp' and val >= 0xF0000000 and is_stock(-val & 0xFFFFFFFF) and i.operands and any(
                o.type == X86_OP_MEM and o.mem.index for o in i.operands):
            a = -val & 0xFFFFFFFF                      # gcc loop trick: [frame + pointer - game_address - k]
            struct.pack_into('<I', b, off, (val - (tr(a) - a)) & 0xFFFFFFFF)
        else:
            struct.pack_into('<I', b, off, tr(val) & 0xFFFFFFFF)
    return bytes(b)

# code reachable only through the launcher that rewrote a pack's own XBE; it is switched off (pack XBE scan returns 0)
DEAD = [(0x5E05F4, 0x5E0A00), (0x5E2551, 0x5E2ADE), (0x5E2B25, 0x5E2C6B)]
def dead(v): return any(a <= v < b for a, b in DEAD)
