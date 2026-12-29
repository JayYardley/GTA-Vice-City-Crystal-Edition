# instruction-level alignment of the two builds' code; absolute addresses and call targets are masked
import struct,capstone,re,pickle,bisect,difflib,collections
from hdr import load
def code(p,names):
    d,u,base,secs=load(p); md=capstone.Cs(3,4); md.skipdata=True; out=[]
    for name,v,vs,ra,rs,fl in secs:
        if name in names:
            blob=d[ra:ra+min(vs,rs)]; n=len(blob); lo,hi=v,v+n
            tables=[]; k=0                               # switch tables sit in the code: 3 or more code pointers in a row
            while k+12<=n:
                c=0
                while k+4*c+4<=n and lo<=struct.unpack_from('<I',blob,k+4*c)[0]<hi: c+=1
                if c>=3: tables.append((k,c)); k+=4*c
                else: k+=1
            at=0
            for k,c in tables+[(n,0)]:
                for i in md.disasm_lite(blob[at:k],v+at):
                    out.append((i[0],i[2],i[3],name,i[1]))
                for t in range(c):
                    out.append((v+k+4*t,'dd','0x%x'%struct.unpack_from('<I',blob,k+4*t)[0],name,4))
                at=k+4*c
    return out
NUM=re.compile(r'0x[0-9a-f]+')
def norm(m,o):
    return m+' '+NUM.sub(lambda g:'A' if int(g.group(),16)>=0x10000 else g.group(),o)
def run(names):
    A=code('../repo/source/Rev0/34903733.xbe',names); B=code('../repo/source/Rev1/47A47B2B.xbe',names)
    a=[norm(x[1],x[2]) for x in A]; b=[norm(x[1],x[2]) for x in B]
    pairs=[]
    def solve(a0,a1,b0,b1,k):
        while a0<a1 and b0<b1 and a[a0]==b[b0]: pairs.append((a0,b0)); a0+=1; b0+=1
        tail=[]
        while a0<a1 and b0<b1 and a[a1-1]==b[b1-1]: a1-=1; b1-=1; tail.append((a1,b1))
        if a0<a1 and b0<b1:
            if (a1-a0)*(b1-b0)<=4_000_000 or k<3:
                sm=difflib.SequenceMatcher(None,a[a0:a1],b[b0:b1],autojunk=False)
                for i,j,n in sm.get_matching_blocks():
                    pairs.extend((a0+i+t,b0+j+t) for t in range(n))
            else:
                ca=collections.Counter(tuple(a[i:i+k]) for i in range(a0,a1-k+1))
                pb={}
                for j in range(b0,b1-k+1):
                    g=tuple(b[j:j+k]); pb[g]=None if g in pb else j
                c=[(i,pb[g]) for i in range(a0,a1-k+1) for g in [tuple(a[i:i+k])] if ca[g]==1 and pb.get(g) is not None]
                tails=[];idx=[];prev=[None]*len(c)
                for n,(i,j) in enumerate(c):
                    p=bisect.bisect_left(tails,j)
                    if p==len(tails): tails.append(j); idx.append(n)
                    else: tails[p]=j; idx[p]=n
                    prev[n]=idx[p-1] if p else None
                chain=[];n=idx[-1] if idx else None
                while n is not None: chain.append(c[n]); n=prev[n]
                chain.reverse()
                if not chain: solve(a0,a1,b0,b1,k//2)
                else:
                    la,lb=a0,b0
                    for i,j in chain:
                        if i<la or j<lb: continue
                        solve(la,i,lb,j,k)
                        while i<a1 and j<b1 and a[i]==b[j]: pairs.append((i,j)); i+=1; j+=1
                        la,lb=i,j
                    solve(la,a1,lb,b1,k)
        pairs.extend(reversed(tail))
    solve(0,len(a),0,len(b),12)
    pairs.sort()
    return A,B,a,b,pairs
if __name__=='__main__':
    res={}
    for names in (['.text'],['D3D'],['XPP'],['DSOUND'],['XGRPH'],['D3DX']):
        A,B,a,b,pairs=run(names)
        print(names[0],'instructions',len(a),len(b),'matched',len(pairs),'%.2f%% of 1.0, %.2f%% of 1.1'%(100*len(pairs)/len(a),100*len(pairs)/len(b)))
        res[names[0]]=(A,B,pairs)
    pickle.dump(res,open('align.pkl','wb'))
