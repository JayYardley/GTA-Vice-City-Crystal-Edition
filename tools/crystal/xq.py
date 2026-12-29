"""stock XBE helpers: sections, constants, disasm, xrefs"""
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
d=open('/tmp/w/repo/source/Rev0/34903733.xbe','rb').read()
base=struct.unpack_from('<I',d,0x104)[0]; n=struct.unpack_from('<I',d,0x11c)[0]; hh=struct.unpack_from('<I',d,0x120)[0]-base
SEC=[struct.unpack_from('<5I',d,hh+i*56) for i in range(n)]
def fo(va):
    for f,v,vs,raw,rs in SEC:
        if v<=va<v+rs: return raw+va-v
def rd(va,n): o=fo(va); return d[o:o+n] if o is not None else b''
def f32(va):
    b=rd(va,4)
    return struct.unpack('<f',b)[0] if len(b)==4 else None
md=Cs(CS_ARCH_X86,CS_MODE_32)
TEXT=[s for s in SEC if s[1]<=0x12000<s[1]+s[2]][0]
def refs(va):
    t=rd(TEXT[1],TEXT[4]); p=struct.pack('<I',va); out=[]; i=t.find(p)
    while i>=0: out.append(TEXT[1]+i); i=t.find(p,i+1)
    return out
def dis(a,b,note=True):
    for i in md.disasm(rd(a,b-a),a):
        s=''
        if note and '[0x2' in i.op_str:
            v=int(i.op_str.split('[0x')[1].split(']')[0],16)
            if 0x2a0000<=v<0x2e0000 and f32(v) is not None: s=' ; =%g'%f32(v)
        print('%06x %s %s%s'%(i.address,i.mnemonic,i.op_str,s))

def find(val):
    p=struct.pack('<f',val); out=[]
    for f,v,vs,raw,rs in SEC:
        if v<0x28d000: continue
        blob=d[raw:raw+rs]; i=blob.find(p)
        while i>=0:
            if (v+i)%4==0: out.append(v+i)
            i=blob.find(p,i+1)
    return out
def frefs(val):
    r=[]
    for a in find(val): r+=refs(a)
    return sorted(r)
