import sys, pickle, struct
sys.path.insert(0, '/tmp/w/port')
from amap import x0, x1, md, fields, ALIGN, AMAP, stock0
res = pickle.load(open(ALIGN, 'rb')); want = int(sys.argv[1], 16); n = 0
for sec, (A, B, pairs) in res.items():
    for i, j in pairs:
        a, b = A[i], B[j]
        if a[1] == 'dd': continue
        ia = next(md.disasm(x0.bytes(a[0], 16), a[0], 1), None); ib = next(md.disasm(x1.bytes(b[0], 16), b[0], 1), None)
        if not ia or not ib: continue
        for p, q in zip(fields(ia), fields(ib)):
            if p[3] == want and n < 5:
                n += 1; print('  %x %s %-40s | %x %s %s' % (a[0], ia.mnemonic, ia.op_str, b[0], ib.mnemonic, ib.op_str))
