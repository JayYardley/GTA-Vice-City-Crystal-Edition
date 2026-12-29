#include "neo_display_root_rev0.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define MAIN 0x5a4b68u
#define RES 0x10000u
#define LABELS 0x20000u
#define RECORDS 0x30000u
#define TABLE 0x40000u
#define BASE 0x50000u
#define FRAMES 0x60000u
#define KEYS 0x70000u
#define QUEUE 0x80000u
static unsigned calls,fail_at,change_at,frame,frames,animations,flags,queue,head,tail,root_flags;
static int read32(void *ctx,unsigned a,unsigned *v)
{
    unsigned i=calls++;
    (void)ctx;
    if(i==fail_at)return 0;
    switch(a){
    case MAIN+4:*v=RES;break;
    case MAIN+0x6b0:case MAIN+0x6b4:*v=6;break;
    case RES:*v=flags;break;
    case RES+0x20:*v=queue;break;
    case QUEUE+0x400:*v=head;break;
    case QUEUE+0x404:*v=tail;break;
    case RES+0xc:*v=LABELS;break;
    case LABELS:*v=RECORDS;break;
    case LABELS+4:*v=151;break;
    case LABELS+0xc:*v=16;break;
    case RES+8:*v=TABLE;break;
    case TABLE:*v=BASE;break;
    case TABLE+4:*v=animations;break;
    case TABLE+0xc:*v=60;break;
    case BASE:*v=root_flags;break;
    case BASE+4:*v=FRAMES;break;
    case FRAMES:*v=KEYS;break;
    case FRAMES+4:*v=frames;break;
    case FRAMES+0xc:*v=8;break;
    case BASE+0xc:*v=0x3f800000;break;
    case BASE+0x14:*v=KEYS+frame*8;break;
    case BASE+0x18:*v=frame==frames-1?0:KEYS+(frame+1)*8;break;
    case BASE+0x1c:*v=KEYS+(frames-1)*8;break;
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
    fail_at=change_at=~0u;frames=45;animations=67;queue=QUEUE;
    for(frame=40;frame<=44;frame++){
        root_flags=1;assert(ce_rev0_display_root_sample(read32,0,&p,&out));
        assert(out.animation==0&&out.current==frame&&out.count==45&&out.record==BASE);
        root_flags=2;assert(ce_rev0_display_root_sample(read32,0,&p,&out));
    }
    frame=44;calls=0;assert(ce_rev0_display_root_sample(read32,0,&p,&out));
    assert(out.next==~0u);reads=calls;
    for(i=0;i<reads;i++){
        calls=0;fail_at=i;out=old;
        assert(!ce_rev0_display_root_sample(read32,0,&p,&out)&&!memcmp(&out,&old,sizeof(out)));
    }
    fail_at=~0u;
    for(i=0;i<reads;i++){
        calls=0;change_at=i;out=old;
        assert(!ce_rev0_display_root_sample(read32,0,&p,&out)&&!memcmp(&out,&old,sizeof(out)));
    }
    change_at=~0u;
#define REJECT() do {out=old;assert(!ce_rev0_display_root_sample(read32,0,&p,&out)&&!memcmp(&out,&old,sizeof(out)));} while(0)
    for(frame=0;frame<40;frame++)REJECT();
    frame=44;frames=46;REJECT();frames=45;animations=68;REJECT();animations=67;
    flags=2;REJECT();flags=0;head=1;REJECT();tail=1;REJECT();head=0;REJECT();tail=0;
    queue=0;REJECT();queue=QUEUE+1;REJECT();queue=0xffffff00u;REJECT();queue=QUEUE;
    assert(ce_rev0_display_root_sample(read32,0,&p,&out));
    printf("PASS: five authored rows, 40 excluded frames, %u read failures and %u single-read mismatches, busy/pending queue and bounds\n",reads,reads);
    return 0;
}
