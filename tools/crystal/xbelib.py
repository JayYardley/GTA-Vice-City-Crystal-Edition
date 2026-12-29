import struct
def load(p):
    d=open(p,'rb').read()
    base=struct.unpack('<I',d[0x104:0x108])[0]
    n=struct.unpack('<I',d[0x11C:0x120])[0]; so=struct.unpack('<I',d[0x120:0x124])[0]-base
    S=[]
    for i in range(n):
        o=so+i*56
        fl,va,vs,ro,rs,na=struct.unpack('<6I',d[o:o+24])
        name=d[na-base:na-base+16].split(b'\0')[0].decode('latin1')
        S.append((name,va,vs,ro,rs,fl))
    return d,S
def at(x,va,n):
    d,S=x
    for name,v,vs,ro,rs,fl in S:
        if v<=va<v+max(vs,rs):
            off=va-v
            b=d[ro+off:ro+min(off+n,rs)]
            return b+bytes(n-len(b))
    return None
def diffs(a,b,gap=4):
    out=[];i=0;n=min(len(a),len(b))
    while i<n:
        if a[i]!=b[i]:
            j=i;last=i
            while j<n and j-last<=gap:
                if a[j]!=b[j]: last=j
                j+=1
            out.append((i,last+1-i)); i=last+1
        else: i+=1
    return out
