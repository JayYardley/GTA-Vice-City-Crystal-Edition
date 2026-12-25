# screen-shape divisions: stock vs patched, per build, stated as 1.1 addresses
import struct, sys, pickle, capstone
sys.argv = ['x']; sys.path.insert(0, '/tmp/w/port')
from amap import XBE
md = capstone.Cs(3, 4)
S11 = XBE(open('/tmp/w/repo/source/Rev1/47A47B2B.xbe', 'rb').read())
A = pickle.load(open('/tmp/w/intl/al/4E4D7ADC.11.pkl', 'rb'))['.text'][0]
shape11 = 0x52B53C
def shape_of(n):
    if n == '1.1': return shape11
    c, d = pickle.load(open('intl/al/%s.amap11' % n, 'rb')); return d[shape11].most_common(1)[0][0]
for n in ['1.1', '4E4D7ADC', 'DB3DA117', '2D7CAFEF', '17401073', '27A5FAA4', 'DD14F681']:
    stock = S11 if n == '1.1' else XBE(open('intl/%s.xbe' % n, 'rb').read())
    pat = XBE(open('port/P103-rev1.xbe' if n == '1.1' else 'intl/out/%s.xbe' % n, 'rb').read())
    sh = struct.pack('<I', shape_of(n))
    t = [s for s in stock.secs if s['name'] == '.text'][0]
    blob = stock.d[t['ra']:t['ra'] + t['rs']]
    i = blob.find(sh); left = []; total = 0
    back = {}
    if n != '1.1':
        c, d = pickle.load(open('intl/al/%s.amap11' % n, 'rb'))
        back = {v.most_common(1)[0][0]: k for k, v in c.items()}
    while i >= 0:
        va = t['va'] + i - 4
        ins = next(md.disasm(stock.bytes(va, 8), va), None)
        if ins and ins.mnemonic == 'divss':
            total += 1
            if pat.bytes(va, 8) == stock.bytes(va, 8): left.append((back.get(va, va), va) if n != "1.1" else va)
        i = blob.find(sh, i + 1)
    print(n, "left", left if n != "1.1" else len(left)) if n in ("1.1", "DD14F681") else None
