#include "neo_focus_labels_rev0.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define MAIN 0x5a4b68u
#define RES 0x10000u
#define TABLE 0x20000u
#define RECORDS 0x30000u
static unsigned cursor,fail_at,change_at;
static int read32(void *ctx,unsigned a,unsigned *v)
{
    unsigned i=cursor++,n;
    (void)ctx;
    if(i==fail_at)return 0;
    switch(a){
    case MAIN+4:*v=RES;break;
    case MAIN+0x6b0:case MAIN+0x6b4:*v=6;break;
    case MAIN+0x10:*v=77;break;
    case MAIN+0x14:*v=74;break;
    case MAIN+0x20:*v=72;break;
    case MAIN+0x24:*v=73;break;
    case MAIN+0x48:*v=82;break;
    case RES+0xc:*v=TABLE;break;
    case TABLE:*v=RECORDS;break;
    case TABLE+4:*v=151;break;
    case TABLE+0xc:*v=16;break;
    default:
        assert(a>=RECORDS&&a<RECORDS+151*16);
        n=(a-RECORDS)/16;
        assert((a-RECORDS)%16==0||(a-RECORDS)%16==8);
        if((a-RECORDS)%16==0)*v=n>=129&&n<=134?2:3;
        else if(n>=129&&n<=134)*v=n-90;
        else switch(n){
            case 77:*v=190;break;case 74:*v=187;break;
            case 72:*v=186;break;case 73:*v=164;break;
            case 82:*v=10;break;default:assert(0);
        }
    }
    if(i==change_at)*v^=1;
    return 1;
}
int main(void)
{
    CE_NeoFocusLabels out,old;
    unsigned i,reads,payload;
    memset(&old,0xa5,sizeof(old));
    fail_at=change_at=~0u;cursor=0;
    assert(ce_rev0_focus_labels(read32,0,RES,42,&out));
    assert(out.resource==RES&&out.generation==42&&out.table==TABLE&&out.records==RECORDS);
    reads=cursor;
    for(i=0;i<reads;i++){
        cursor=0;fail_at=i;out=old;
        assert(!ce_rev0_focus_labels(read32,0,RES,42,&out)&&!memcmp(&out,&old,sizeof(out)));
    }
    fail_at=~0u;
    for(i=0;i<reads;i++){
        cursor=0;change_at=i;out=old;
        assert(!ce_rev0_focus_labels(read32,0,RES,42,&out)&&!memcmp(&out,&old,sizeof(out)));
    }
    change_at=~0u;cursor=0;
    assert(!ce_rev0_focus_labels(read32,0,0,42,&out));
    assert(!ce_rev0_focus_labels(read32,0,RES,0,&out));
    assert(!ce_rev0_focus_labels(read32,0,0xfffffffcu,42,&out));
    assert(!cursor);
    for(i=129;i<=134;i++)assert(ce_rev0_display_label(i,&payload)&&payload==i-90);
    assert(!ce_rev0_display_label(128,&payload)&&payload==44);
    assert(!ce_rev0_display_label(135,&payload)&&payload==44);
    printf("PASS: typed labels, native button registration, %u read failures and mismatches\n",reads);
    return 0;
}
