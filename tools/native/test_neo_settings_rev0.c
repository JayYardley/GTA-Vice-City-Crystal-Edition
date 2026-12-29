#include "neo_settings_rev0.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned addresses[]={0x5a4b68,0x5a4b6c,0x5a4bb4,0x5a5218,0x5a521c,
                            0x2c090c,0x2c0908,0x5a5218,0x5a521c,0x5a4b6c,0x5a4bb4};
static unsigned values[]={0x2b2690,0x1234,1,6,6,1280,720,6,6,0x1234,1};
static unsigned cursor,fail_at,change_at;
static int read32(void *ctx,unsigned a,unsigned *v)
{
    unsigned i=cursor++;
    (void)ctx;
    assert(i<sizeof(addresses)/sizeof(addresses[0])&&addresses[i]==a);
    if(i==fail_at)return 0;
    *v=values[i]^(i==change_at?1u:0u);return 1;
}
int main(void)
{
    CE_NeoSessionProof in={0x5a4b68,0x5a4b68,0x1234,1,1,1280,720,CE_VIDEO_720P_60,0},out,old;
    unsigned i;
    memset(&old,0xa5,sizeof(old));
    fail_at=change_at=~0u;cursor=0;
    assert(ce_rev0_settings_capture(read32,0,&in,&out)&&out.page==6&&cursor==11);
    for(i=0;i<11;i++){
        cursor=0;fail_at=i;out=old;
        assert(!ce_rev0_settings_capture(read32,0,&in,&out)&&!memcmp(&out,&old,sizeof(out)));
    }
    fail_at=~0u;
    for(i=0;i<11;i++){
        cursor=0;change_at=i;out=old;
        assert(!ce_rev0_settings_capture(read32,0,&in,&out)&&!memcmp(&out,&old,sizeof(out)));
    }
    change_at=~0u;cursor=0;in.top=0;out=old;
    assert(!ce_rev0_settings_capture(read32,0,&in,&out)&&cursor==0&&!memcmp(&out,&old,sizeof(out)));
    puts("PASS: settled Display page, exact resource/raster, all read failures and mismatches");
    return 0;
}
