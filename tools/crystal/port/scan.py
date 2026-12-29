"""Find the code in Crystal's added sections and every reference it (and the patched .text) makes."""
import pickle, struct, sys, collections
import capstone
from capstone.x86 import X86_OP_IMM
from amap import XBE, x0, md, fields

P = XBE(open(sys.argv[1] if len(sys.argv) > 1 else '/tmp/w/P92.xbe', 'rb').read())
NEW = [s for s in P.secs if s['name'].startswith('.cr')]
DATA = (0x637000, 0x661000)       # the weapon icon art: packed bytes, never to be read as code or as addresses
def injected(t):
    return not DATA[0] <= t < DATA[1] and any(s['va'] <= t < s['va'] + s['vs'] for s in NEW)

# ---- patched bytes of the stock sections
patched = []
for s in x0.secs:
    q = [p for p in P.secs if p['name'] == s['name'] and p['va'] == s['va']]
    if not q or s['name'].startswith('$$') or s['name'] == '.rdata': continue       # .rdata: build11 does it by hand
    a = x0.d[s['ra']:s['ra'] + s['rs']]; b = P.d[q[0]['ra']:q[0]['ra'] + s['rs']]
    i = 0
    while i < len(a):
        if a[i] != b[i]:
            j = i + 1
            while j < len(a) and any(a[k] != b[k] for k in range(j, min(j + 4, len(a)))): j += 1
            while a[j - 1] == b[j - 1]: j -= 1
            patched.append((s['name'], s['va'] + i, j - i)); i = j
        else: i += 1

# ---- stock instruction boundaries (from the alignment, which decodes each section)
res = pickle.load(open('/tmp/w/r1/align.pkl', 'rb'))
bounds = {sec: [(a[0], a[4]) for a in A] for sec, (A, B, pairs) in res.items()}
import bisect
starts = {sec: [b[0] for b in v] for sec, v in bounds.items()}

def sites():
    """whole-instruction ranges [lo, hi) of stock code that differ, merged"""
    out = []
    for name, va, ln in patched:
        st = starts[name]
        i = bisect.bisect_right(st, va) - 1
        lo = st[i]; e = bisect.bisect_left(st, va + ln)
        hi = bounds[name][e - 1][0] + bounds[name][e - 1][1]
        if out and out[-1][0] == name and lo <= out[-1][2]:
            out[-1][2] = max(out[-1][2], hi)
        else:
            out.append([name, lo, hi])
    return out

def decode(va):
    o = P.off(va)
    return next(md.disasm(P.d[o:o + 16], va, 1), None) if o is not None else None

TABLES = {}

def descend(roots):
    seen, work, bad = {}, list(roots), []
    while work:
        va = work.pop()
        while va not in seen and injected(va):
            i = decode(va)
            if i is None or i.mnemonic in ('int3',) or P.bytes(va, 2) == b'\0\0' or 0x5DA3A0 <= va < 0x5DA600:     # pointer tables and labels
                bad.append(va); break
            seen[va] = i
            is_j, is_c = i.group(capstone.CS_GRP_JUMP), i.group(capstone.CS_GRP_CALL)
            if (is_j or is_c) and i.operands[0].type == X86_OP_IMM:
                work.append(i.operands[0].imm)
            elif i.mnemonic == 'jmp' and i.operands[0].type == capstone.x86.X86_OP_MEM:
                t = i.operands[0].mem.disp & 0xFFFFFFFF          # switch table
                if i.operands[0].mem.scale == 4 and injected(t):
                    TABLES[t] = 0
                    n = 1000                             # "cmp x, last; ja" ahead of the jump says how long it is
                    for back in range(va - 1, va - 24, -1):
                        c = seen.get(back)
                        if c is not None and c.mnemonic == 'cmp' and c.operands[1].type == X86_OP_IMM:
                            n = c.operands[1].imm + 1
                            break
                    while TABLES[t] < n:
                        e = struct.unpack('<I', P.bytes(t + 4 * TABLES[t], 4))[0]
                        if not injected(e) or abs(e - va) > 0xC00: break
                        work.append(e); TABLES[t] += 1
            elif not (is_j or is_c):
                for f in fields(i):
                    if f[2] == 'imm' and f[3] in SYMS: work.append(f[3])
            if i.mnemonic in ('ret', 'jmp', 'retf'):
                break
            va += i.size
    return seen, bad

syms = pickle.load(open('/tmp/w/r1/syms.pkl', 'rb'))
FUNCS = {v for v in pickle.load(open('/tmp/w/port/funcs.pkl', 'rb')) if injected(v) and not 0x60A838 <= v < 0x60A844}
DATA_NAMES = {'DEFIMG', 'STKC', 'BARK', 'BARS', 'TPL', 'NUMSTR', 'SPDSTR', 'CAND', 'KEYS'}
SYMS = FUNCS | {v for k, v in syms['map'].items() if isinstance(v, int) and injected(v)
                and not k.startswith('S_') and k not in DATA_NAMES}

ASM = pickle.load(open('/tmp/w/port/asm.pkl', 'rb'))      # every keystone-assembled blob the builder placed
roots = set(FUNCS) | {a for a in ASM if injected(a) and P.bytes(a, 2) != b'\0\0'}
for name, lo, hi in sites():
    o = P.off(lo)
    for i in md.disasm(P.d[o:o + hi - lo], lo):
        for f in fields(i):
            if injected(f[3]): roots.add(f[3])
if __name__ == '__main__':
    seen, bad = descend(roots)
    print('patched sites', len(sites()), 'roots', len(roots), 'instructions reached', len(seen), 'dead ends', len(bad), [hex(b) for b in bad][:12])
    print('symbols not reached', len(SYMS - set(seen)), [hex(v) for v in sorted(SYMS - set(seen))][:80])

def looks_like_entry(t):
    b = P.bytes(t, 24)
    if b[:2] in (b'\x60\x9c', b'\x9c\x60'): return True
    if b[:1] != b'\x55': return False
    return any(x.mnemonic == 'mov' and x.op_str == 'ebp, esp' for x in list(md.disasm(b, t))[:4])

def full():
    """trace, then follow callbacks named by immediates or data tables until nothing new appears"""
    r = set(roots)
    for s in NEW:                       # functions nothing names directly (old popup handlers, switch targets)
        raw = P.d[s['ra']:s['ra'] + s['rs']]
        r |= {s['va'] + k for k in range(len(raw) - 3) if raw[k:k + 3] == b'\x55\x89\xe5' and injected(s['va'] + k)}
    while True:
        seen, bad = descend(r)
        covered = set()
        for v, i in seen.items(): covered.update(range(v, v + i.size))
        more = set()
        for i in seen.values():
            for f in fields(i):
                if f[2] == 'imm' and injected(f[3]) and f[3] not in covered and looks_like_entry(f[3]): more.add(f[3])
        for s in NEW:
            raw = P.d[s['ra']:s['ra'] + s['rs']]
            for k in range(len(raw) - 3):
                t = struct.unpack_from('<I', raw, k)[0]
                if injected(t) and injected(s['va'] + k) and s['va'] + k not in covered and t not in covered and looks_like_entry(t): more.add(t)
        if not more - r:
            return seen, bad, covered
        r |= more

def full_all():
    """full(), plus stretches nothing points at that are nevertheless plainly code, followed until nothing new appears"""
    global roots
    extra_roots = set()
    base = set(roots)
    while True:
        roots = base | extra_roots
        seen, bad, covered = full()
        new = set()
        for s in NEW:
            if s['name'] not in ('.crcode', '.crx'): continue
            v = s['va']
            while v < s['va'] + s['vs']:
                if v == DATA[0]: v = DATA[1]; continue
                if v in covered or P.bytes(v, 1) == b'\0': v += 1; continue
                e = v
                while e < s['va'] + s['vs'] and e not in covered and e != DATA[0]: e += 1
                blob = P.bytes(v, e - v)
                ins = list(md.disasm(blob, v))
                if sum(i.size for i in ins) != len(blob):
                    blob = blob.rstrip(b'\0')
                    ins = list(md.disasm(blob, v))
                text = sum(32 <= c < 127 for c in blob) / len(blob)
                junk = sum(i.mnemonic == 'add' and i.bytes == b'\0\0' for i in ins)
                if ins and sum(i.size for i in ins) == len(blob) and text < 0.4 and not junk and len(blob) > 2:
                    k = 0
                    while k < len(ins) and ins[k].mnemonic in ('nop',): k += 1
                    if k < len(ins): new.add(ins[k].address)
                v = e
        new -= extra_roots
        if not new:
            roots = base
            return seen, bad, covered, sorted(extra_roots)
        extra_roots |= new
