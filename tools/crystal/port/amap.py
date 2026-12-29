"""Rev0 -> Rev1 address map, built from the instruction alignment (r1/align.pkl)."""
import pickle, struct, sys, collections, bisect, os
import capstone
from capstone.x86 import X86_OP_IMM, X86_OP_MEM

R0 = '/tmp/w/repo/source/Rev0/34903733.xbe'
R1 = os.environ.get('TARGET') or '/tmp/w/repo/source/Rev1/47A47B2B.xbe'
ALIGN = os.environ.get('ALIGN') or '/tmp/w/r1/align.pkl'      # 1.0 -> target instruction alignment
AMAP = os.environ.get('AMAP') or '/tmp/w/port/amap.pkl'

class XBE:
    def __init__(s, data):
        s.d = data
        n, sh = struct.unpack_from('<II', data, 0x11C)
        so = sh - 0x10000
        s.secs = []
        for i in range(n):
            f, va, vs, ra, rs, na = struct.unpack_from('<6I', data, so + i * 56)
            name = data[na - 0x10000:na - 0x10000 + 16].split(b'\0')[0].decode()
            s.secs.append(dict(name=name, va=va, vs=vs, ra=ra, rs=rs, flags=f, hdr=so + i * 56))
    def sec(s, va):
        for x in s.secs:
            if x['va'] <= va < x['va'] + max(x['vs'], x['rs']):
                return x
    def off(s, va):
        x = s.sec(va)
        if x and va - x['va'] < x['rs']:
            return x['ra'] + va - x['va']
    def bytes(s, va, n):
        o = s.off(va)
        return s.d[o:o + n]

x0 = XBE(open(R0, 'rb').read())
x1 = XBE(open(R1, 'rb').read())
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

def stock0(t):
    x = x0.sec(t)
    return bool(x)

def fields(ins):
    """address-sized operand fields of one instruction: (offset, size, kind, value)"""
    out = []
    ops = ins.operands
    if ins.group(capstone.CS_GRP_JUMP) or ins.group(capstone.CS_GRP_CALL):
        if ops and ops[0].type == X86_OP_IMM:
            out.append((ins.imm_offset, ins.imm_size, 'rel', ops[0].imm & 0xFFFFFFFF))
            return out
    if ins.disp_size == 4:
        out.append((ins.disp_offset, 4, 'disp', struct.unpack_from('<I', ins.bytes, ins.disp_offset)[0]))
    if ins.imm_size == 4:
        out.append((ins.imm_offset, 4, 'imm', struct.unpack_from('<I', ins.bytes, ins.imm_offset)[0]))
    return out

def build():
    res = pickle.load(open(ALIGN, 'rb'))
    code, data = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for sec, (A, B, pairs) in res.items():
        for i, j in pairs:
            a, b = A[i], B[j]
            code[a[0]][b[0]] += 1
            if a[1] == 'dd':
                data[int(a[2], 16)][int(b[2], 16)] += 1
                continue
            ia = next(md.disasm(x0.bytes(a[0], 16), a[0], 1), None)
            ib = next(md.disasm(x1.bytes(b[0], 16), b[0], 1), None)
            if not ia or not ib or ia.size != a[4]:
                continue
            fa, fb = fields(ia), fields(ib)
            if [f[2] for f in fa] != [f[2] for f in fb]:
                continue
            for p, q in zip(fa, fb):
                if stock0(p[3]) and x1.sec(q[3]):
                    data[p[3]][q[3]] += 1
    return code, data

if __name__ == '__main__':
    code, data = build()
    pickle.dump((dict(code), dict(data)), open(AMAP, 'wb'))
    multi = [(a, c) for a, c in data.items() if len(c) > 1]
    print('code addresses', len(code), 'data/target addresses', len(data), 'with disagreeing votes', len(multi))
