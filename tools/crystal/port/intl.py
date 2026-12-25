"""PAL and JPN builds as porting targets (TARGET, ALIGN, AMAP, AMAP11 in the environment; see build_intl.sh).
The 1.1 port's hand-made work is written against 1.1 addresses: h() finds the same place in the target."""
import os, pickle, struct, re
import capstone
from amap import XBE, x0, x1 as xt, md, fields

x11 = XBE(open('/tmp/w/repo/source/Rev1/47A47B2B.xbe', 'rb').read())
code11, data11 = pickle.load(open(os.environ['AMAP11'], 'rb'))     # 1.1 -> target
TEXT = [s for s in xt.secs if s['name'] == '.text'][0]

def h(a):
    maps = (code11, data11) if x11.sec(a)['name'] != '.rdata' and x11.sec(a)['name'] != '.data' else (data11, code11)
    for m in maps:
        if a in m: return m[a].most_common(1)[0][0]
    raise KeyError('no counterpart for 1.1 address %x' % a)

def find(pattern):
    blob = xt.d[TEXT['ra']:TEXT['ra'] + TEXT['rs']]
    i = blob.find(pattern)
    assert i >= 0 and blob.find(pattern, i + 1) < 0, ('not exactly one match', pattern.hex())
    return TEXT['va'] + i

# PAL builds on the 1.0 title ID have a start-up screen-mode test of their own; the others share 1.1's routine
MODERN_MODE = 0x1757AF in code11
if not MODERN_MODE:
    TEST = find(bytes.fromhex('817de48002000058 75'.replace(' ', '')))   # cmp [ebp-1Ch],640; pop eax; jne next
    NEXT = TEST + 10 + struct.unpack('<b', xt.bytes(TEST + 9, 1))[0]     # inc ebx
    JE = NEXT - 2
    assert xt.bytes(JE, 1) == b'\x74' and xt.bytes(NEXT, 1) == b'\x43', 'unexpected mode test'
    MATCHED = JE + 2 + struct.unpack('<b', xt.bytes(JE + 1, 1))[0]       # push ebx; store 640, 480; call set mode
    assert xt.bytes(MATCHED, 1) == b'\x53' and xt.bytes(MATCHED + 21, 1) == b'\xe8', 'unexpected mode match'

def same_code(a):
    """the one place in the target with the body of the 1.0 routine at a (addresses inside it left open)"""
    pat, va = b'', a
    for _ in range(40):
        i = next(md.disasm(x0.bytes(va, 16), va, 1))
        open_ = set()
        for off, size, kind, val in fields(i):
            if size == 4 and (kind == 'rel' or x0.sec(val)): open_.update(range(off, off + size))
        pat += b''.join(b'.' if k in open_ else re.escape(bytes([i.bytes[k]])) for k in range(i.size))
        va += i.size
        if i.mnemonic == 'ret': break
    hits = [m.start() for m in re.finditer(b'(?=' + pat + b')', xt.d[TEXT['ra']:TEXT['ra'] + TEXT['rs']], re.S)]
    assert len(hits) == 1, ('routine not found once', hex(a), len(hits))
    return TEXT['va'] + hits[0]

OWN, OWN_AT = {}, 0x632800            # free space in the port's extra page

def constant(t, near):
    """a read-only value the alignment never saw used: the copy of it closest to where it ought to be"""
    a, b = x0.sec(t), [s for s in xt.secs if s['name'] == '.rdata'][0]
    assert a['name'] == '.rdata', ('no counterpart for', hex(t))
    val, blob = x0.bytes(t, 4), xt.d[b['ra']:b['ra'] + b['rs']]
    hits = [b['va'] + o for o in range(0, len(blob) - 3, 4) if blob[o:o + 4] == val]
    if not hits:                        # the target never needed this number: bring our own copy (build11 writes it)
        return OWN.setdefault(t, (OWN_AT + 4 * len(OWN), val))[0]
    return min(hits, key=lambda v: abs(v - near))

def apply(code, data, FIXED):
    """adjust port.py's hand-made address choices for this target"""
    for k in list(FIXED):
        if k not in (0x1750DB, 0x17510E, 0x1750E7):
            FIXED[k] = same_code(k) if x0.sec(k)['name'] == '.text' else constant(k, FIXED[k])
    if MODERN_MODE:
        FIXED[0x1750DB] = FIXED[0x17510E] = h(0x1757D2); FIXED[0x1750E7] = h(0x1757D7)
    else:
        FIXED[0x1750DB], FIXED[0x17510E], FIXED[0x1750E7] = MATCHED, MATCHED + 21, NEXT
    # three look-alike draw calls in a row: the aligner can pick the wrong one
    a = code[0x11AFAA].most_common(1)[0][0] + 5 if 0x11AFAA in code else None
    if a is None or xt.bytes(a, 1) != b'\xe8': a = h(0x11B5D5)
    assert xt.bytes(a, 1) == b'\xe8', 'draw call not found'
    import collections
    code[0x11AFAF] = collections.Counter({a: 1})
    # the eight slot dates: a couple of misaligned pairs can outvote the table's start, so take it from its second word
    data[0x3C6F60] = collections.Counter({data[0x3C6F62].most_common(1)[0][0] - 2: 1})
