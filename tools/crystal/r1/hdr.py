import struct,hashlib,datetime,sys
def load(p):
    d=open(p,'rb').read(); u=lambda o:struct.unpack_from('<I',d,o)[0]
    base=u(0x104); n=u(0x11C); sh=u(0x120)-base; secs=[]
    for i in range(n):
        fl,v,vs,ra,rs,nm=struct.unpack_from('<6I',d,sh+i*0x38)
        o=nm-base; name=d[o:d.find(b'\0',o)].decode()
        secs.append((name,v,vs,ra,rs,fl))
    return d,u,base,secs
for p in [] and ('../repo/source/Rev0/34903733.xbe','../repo/source/Rev1/47A47B2B.xbe'):
    d,u,base,secs=load(p); c=u(0x118)-base
    if 0: print(p,len(d))
    0 and print(' time',datetime.datetime.utcfromtimestamp(u(0x114)),'entry',hex(u(0x128)),'initflags',hex(u(0x124)),'image',hex(u(0x10C)),'headers',hex(u(0x108)))
    0 and print(' cert time',datetime.datetime.utcfromtimestamp(u(c+4)),'titleid',hex(u(c+8)),'name',d[c+0xC:c+0x5C].decode('utf-16le').rstrip('\0'),
          'media',hex(u(c+0x9C)),'region',hex(u(c+0xA0)),'ratings',hex(u(c+0xA4)),'disc',u(c+0xA8),'version',hex(u(c+0xAC)))
    nlib=u(0x160); lv=u(0x164)-base
    0 and print(' libs',' '.join('%s %d.%d.%d'%(d[lv+i*16:lv+i*16+8].rstrip(b'\0').decode(),*struct.unpack_from('<3H',d,lv+i*16+8)) for i in range(nlib)))
    pass
