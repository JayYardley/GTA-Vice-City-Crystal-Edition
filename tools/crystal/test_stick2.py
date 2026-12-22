import sys, math, struct as st
from test_legacy import *
x = open(sys.argv[1],'rb').read(); CMN=0x5EC749; PAD=STACK+0x50000
def b(xv,yv,fl=8):
    e=new(x); e.w8(0x600F40,fl); e.uc.mem_write(PAD,st.pack('<hh',xv,yv)); e.uc.mem_write(STACK+0x60000,b'\0'*64)
    e.call(CMN,eax=PAD,ecx=0x1111,edx=0x2222,ebx=0x3333)
    assert (e.reg(UC_X86_REG_ECX),e.reg(UC_X86_REG_EDX),e.reg(UC_X86_REG_EBX))==(0x1111,0x2222,0x3333)
    return st.unpack('<hh',bytes(e.uc.mem_read(PAD,4)))
n=0
def ck(nm,c,d=''):
    global n; print(('PASS ' if c else 'FAIL ')+nm+' '+d); assert c; n+=1
for v in (86,88,90,92,95): 
    r=b(v,-v); ck('DS4 circular diagonal (%d,%d) -> both axes 127'%(v,v), r==(127,-127), str(r))
r=b(-90,90); ck('other quadrant',r==(-127,127),str(r))
r=b(100,30); a0=math.atan2(30,100); ck('rim-ish non-diagonal keeps direction and dominant axis full', r[0]==127 and abs(math.atan2(r[1],r[0])-a0)<0.03,str(r))
r=b(60,-60); ck('mid push (m=85) not squared (stays walk-capable)',r!=(127,-127) and abs(r[0])<=127,str(r))
r=b(30,10); ck('light push untouched',r==(30,10))
r=b(0,-128); ck('-128 cardinal untouched',r==(0,-128))
r=b(127,0); ck('127 cardinal untouched',r==(127,0))
r=b(127,-127); ck('square gate diagonal untouched',r==(127,-127))
r=b(90,-90,0); ck('flag off untouched',r==(90,-90))
r=b(80,0); ck('cardinal 80 stretched along axis only',r[1]==0 and 80<r[0]<=127,str(r))
sweep=[b(int(127*math.cos(t)),int(127*math.sin(t))) for t in [i*math.pi/36 for i in range(72)]]
ck('rim sweep: every angle ends with dominant axis >=126 and no wrap',all(max(abs(p[0]),abs(p[1]))>=126 for p in sweep))
print(n,'ok')
