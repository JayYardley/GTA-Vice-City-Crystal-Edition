#!/usr/bin/env python3
"""Build a Rev0 stock-video gate smoke image, NOT an enabled Crystal menu.

The clean input is checked once at build time. No repeated research audit.
The writable page precedes the terminal RX reserve, so future reserve growth
can leave gate addresses unchanged. Original source/output are never overwritten.
"""
import argparse
import hashlib
import struct
import zlib
from pathlib import Path

BASE, PAGE, OLD, TABLE, COUNT, ENTRY = 0x10000, 0x1000, 0x370, 0xF00, 31, 56
RAW, RW, RX = 0x2ED000, 0x5D4000, 0x5D5000
NEW_COUNT = COUNT+2
NAMES = TABLE+NEW_COUNT*ENTRY
REFS = NAMES+16
END = REFS+8


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def u(b,p):
    return struct.unpack_from('<I',b,p)[0]


def put(b,p,v):
    struct.pack_into('<I',b,p,v)


def digest(b):
    return hashlib.sha1(struct.pack('<I',len(b))+b).digest()


def sections(b,table,count):
    need(0<=table<=0x2000-count*ENTRY,'section table outside headers')
    result=[]
    for i in range(count):
        p=table+i*ENTRY
        flags,va,vs,raw,n=struct.unpack_from('<5I',b,p)
        need(BASE+0x2000<=va and va+vs<=BASE+u(b,0x10C) and
             0x2000<=raw<=len(b) and raw+n<=len(b) and n<=vs,
             'section bounds: %d'%i)
        need(digest(b[raw:raw+n])==b[p+36:p+56],'section digest: %d'%i)
        result.append((p,flags,va,vs,raw,n))
    return result


def allocate(original,rx_kib=4):
    """Internal layout primitive. Public build checks immutable input CRC."""
    need(type(rx_kib) is int and 4<=rx_kib<=512 and rx_kib%4==0,
         'RX capacity must be 4..512 KiB in 4 KiB increments')
    cap=rx_kib*1024
    need(len(original)==RAW and original[:4]==b'XBEH' and
         tuple(u(original,x) for x in (0x104,0x108,0x10C,0x11C,0x120,0x18C))==
         (BASE,0x2000,0x5C3460,COUNT,BASE+OLD,0x5454000F),'Rev0 layout mismatch')
    need(END<=u(original,0x13C)-BASE and END<=0x2000 and
         not any(original[TABLE:END]),'new section-table header space unavailable')
    old=sections(original,OLD,COUNT)
    need(all(a+v<=RW and r+n<=RAW for _,_,a,v,r,n in old),
         'existing section overlaps new banks')
    # Reject existing section name/ref pointers into the new table area.
    for p,*_ in old:
        for field in (20,28,32):
            ptr=u(original,p+field)
            need(not BASE+TABLE<=ptr<BASE+END,'existing header reference overlaps new table')
    b=bytearray(original)
    b.extend(bytes(PAGE+cap))
    b[TABLE:TABLE+COUNT*ENTRY]=original[OLD:OLD+COUNT*ENTRY]
    for i,(name,flags,va,raw,size) in enumerate(((b'.crdata\0',3,RW,RAW,PAGE),
                                                (b'.crcode\0',6,RX,RAW+PAGE,cap))):
        p=TABLE+(COUNT+i)*ENTRY
        name_pos=NAMES+8*i
        ref=BASE+REFS+4*i
        b[name_pos:name_pos+8]=name
        struct.pack_into('<9I',b,p,flags,va,size,raw,size,BASE+name_pos,0,ref,ref)
        b[p+36:p+56]=digest(b[raw:raw+size])
    for p,v in ((0x10C,RX+cap-BASE),(0x11C,NEW_COUNT),(0x120,BASE+TABLE)):
        put(b,p,v)
    sections(b,TABLE,NEW_COUNT)
    return bytes(b)


def build(original,rx_kib=4):
    import link_neo_display_gates as gates
    need(len(original)==RAW and zlib.crc32(original)==0x83A9CDC8,'not clean Rev0')
    layout=allocate(original,rx_kib)
    mapped=sections(layout,TABLE,NEW_COUNT)
    manifest,text,data=gates.link(RX,RW)

    def offset(va,size):
        found=[(p,f,r+va-a) for p,f,a,v,r,n in mapped if a<=va and va+size<=a+min(v,n)]
        need(len(found)==1,'ambiguous or absent VA mapping')
        p,f,pos=found[0]
        if va==RW:
            need(p==TABLE+COUNT*ENTRY and f==3,'RW bank mismatch')
        else:
            need(f&4 and not f&1,'expected read-only executable mapping')
        return pos

    # stage_bundle validates all 16 replacements and three untouched calls.
    staged=gates.stage_bundle(layout,manifest,text,data,offset)
    b=bytearray(staged)
    changed=[]
    for p,_,_,_,r,n in mapped:
        if b[r:r+n]!=layout[r:r+n]:
            b[p+36:p+56]=digest(b[r:r+n])
            changed.append(p)
    sections(b,TABLE,NEW_COUNT)
    # Independently reconstruct the permitted output from the layout, rather
    # than trusting arbitrary changes from the staging helper.
    expected=bytearray(layout)
    expected[RAW+PAGE:RAW+PAGE+len(text)]=text
    for h in manifest['hooks']:
        at=offset(h['va'],5)
        expected[at:at+5]=bytes.fromhex(h['replacement'])
    for p,_,_,_,r,n in mapped:
        expected[p+36:p+56]=digest(expected[r:r+n])
    need(b==expected and b[RAW:RAW+PAGE]==bytes(PAGE),'unexpected staged change')
    manifest.update(status='stock-video-zero-state-smoke', install_ready=False,
                    output_crc32=f'{zlib.crc32(b):08X}',rx_capacity=rx_kib*1024,
                    rw_capacity=PAGE,changed_sections=len(changed))
    return bytes(b),manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--rx-kib',type=int,default=4)
    a=p.parse_args()
    b,m=build(a.source.read_bytes(),a.rx_kib)
    with a.output.open('xb') as f:
        f.write(b)
    print('Gate smoke only: CRC32 %s, %d RX bytes reserved, %d RW bytes; stock video/menu.'%
          (m['output_crc32'],m['rx_capacity'],m['rw_capacity']))
    print('No Crystal Config activation, no emulator/hardware qualification.')


if __name__=='__main__':
    main()
