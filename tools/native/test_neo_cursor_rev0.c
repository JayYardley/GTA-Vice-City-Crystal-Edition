#include "neo_cursor_rev0.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define MAIN 0x5a4b68u
#define RES 0x10000u
#define LABELS 0x20000u
#define RECORDS 0x30000u
#define TABLE 0x40000u
#define BASE 0x50000u
#define R (BASE+60)
#define FRAMES 0x60000u
#define KEYS 0x70000u
static unsigned calls,fail_at,change_at,current,next,last,count,base;
static int read32(void *ctx,unsigned a,unsigned *v)
{
    unsigned i=calls++;
    (void)ctx;
    if(i==fail_at)return 0;
    switch(a){
    case MAIN+4:*v=RES;break;
    case MAIN+0x6b0:case MAIN+0x6b4:*v=6;break;
    case RES+0xc:*v=LABELS;break;
    case LABELS:*v=RECORDS;break;
    case LABELS+4:*v=151;break;
    case LABELS+0xc:*v=16;break;
    case RES+8:*v=TABLE;break;
    case TABLE:*v=BASE;break;
    case TABLE+4:*v=2;break;
    case TABLE+0xc:*v=60;break;
    case R:*v=2;break;
    case R+4:*v=FRAMES;break;
    case FRAMES:*v=base;break;
    case FRAMES+4:*v=count;break;
    case FRAMES+0xc:*v=8;break;
    case R+0xc:*v=0x3f800000;break;
    case R+0x14:*v=current;break;
    case R+0x18:*v=next;break;
    case R+0x1c:*v=last;break;
    default:return 0;
    }
    if(i==change_at)*v^=1;
    return 1;
}
int main(void)
{
    const CE_NeoFocusLabels p={RES,42,LABELS,RECORDS};
    CE_NeoCursor out,old;
    unsigned i,reads;
    memset(&old,0xa5,sizeof(old));
    fail_at=change_at=~0u;calls=0;base=KEYS;count=64;
    current=KEYS+44*8;next=current+8;last=KEYS+63*8;
    assert(ce_rev0_cursor_sample(read32,0,&p,1,&out));
    assert(out.resource==RES&&out.generation==42&&out.animation==1&&out.record==R);
    assert(out.current==44&&out.next==45&&out.count==64&&out.flags==2&&out.time_bits==0x3f800000);
    reads=calls;
    for(i=0;i<reads;i++){
        calls=0;fail_at=i;out=old;
        assert(!ce_rev0_cursor_sample(read32,0,&p,1,&out)&&!memcmp(&out,&old,sizeof(out)));
    }
    fail_at=~0u;
    for(i=0;i<reads;i++){
        calls=0;change_at=i;out=old;
        assert(!ce_rev0_cursor_sample(read32,0,&p,1,&out)&&!memcmp(&out,&old,sizeof(out)));
    }
    change_at=~0u;out=old;
    assert(!ce_rev0_cursor_sample(read32,0,&p,2,&out));
    current=0;assert(!ce_rev0_cursor_sample(read32,0,&p,1,&out));
    current=KEYS+44*8+4;assert(!ce_rev0_cursor_sample(read32,0,&p,1,&out));
    current=KEYS+44*8;next=current+16;assert(!ce_rev0_cursor_sample(read32,0,&p,1,&out));
    next=current+8;last-=8;assert(!ce_rev0_cursor_sample(read32,0,&p,1,&out));
    last+=8;base=0xfffffff8u;assert(!ce_rev0_cursor_sample(read32,0,&p,1,&out));
    base=KEYS;count=0;assert(!ce_rev0_cursor_sample(read32,0,&p,1,&out));
    assert(!memcmp(&out,&old,sizeof(out)));
    count=64;current=last;next=0;
    assert(ce_rev0_cursor_sample(read32,0,&p,1,&out)&&out.current==63&&out.next==~0u);
    printf("PASS: %u individual read failures and %u single-read mismatches, bounds, last frame\n",reads,reads);
    return 0;
}
