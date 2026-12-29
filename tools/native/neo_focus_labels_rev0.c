#include "neo_focus_labels_rev0.h"
#define MAIN 0x5a4b68u
#define COUNT 151u
#define STRIDE 16u
#define FIRST 129u
#define LAST 134u
static int address(unsigned a,unsigned span)
{return a&&!(a&3u)&&a<=~0u-span;}
static int expect(CE_NeoRead32 read,void *ctx,unsigned a,unsigned wanted)
{
    unsigned v;
    return read(ctx,a,&v)&&v==wanted;
}
int ce_rev0_display_label(unsigned ordinal,unsigned *payload)
{
    if(!payload||ordinal<FIRST||ordinal>LAST)return 0;
    *payload=39u+ordinal-FIRST;return 1;
}
int ce_rev0_focus_labels(CE_NeoRead32 read,void *ctx,unsigned resource,
                         unsigned generation,CE_NeoFocusLabels *out)
{
    CE_NeoFocusLabels p;
    unsigned i,a,payload;
    /* btUp, btDown, btSelect, btCancel, btVirtualDisplay. The native
     * register writes table ordinals, not the label's data word. */
    static const unsigned char buttons[][3]={
        {0x10,77,190},{0x14,74,187},{0x20,72,186},
        {0x24,73,164},{0x48,82,10}
    };
    if(!read||!out||!generation||!address(resource,0x10))return 0;
    if(!expect(read,ctx,MAIN+4,resource)||
       !expect(read,ctx,MAIN+0x6b0,6)||!expect(read,ctx,MAIN+0x6b4,6))return 0;
    p.resource=resource;p.generation=generation;
    if(!read(ctx,resource+0xc,&p.table)||!address(p.table,0x10)||
       !expect(read,ctx,p.table+4,COUNT)||!expect(read,ctx,p.table+0xc,STRIDE)||
       !read(ctx,p.table,&p.records)||!address(p.records,COUNT*STRIDE))return 0;
    for(i=0;i<sizeof(buttons)/sizeof(buttons[0]);i++){
        a=p.records+buttons[i][1]*STRIDE;
        if(!expect(read,ctx,MAIN+buttons[i][0],buttons[i][1])||
           !expect(read,ctx,a,3)||!expect(read,ctx,a+8,buttons[i][2]))return 0;
    }
    for(i=FIRST;i<=LAST;i++){
        a=p.records+i*STRIDE;
        if(!ce_rev0_display_label(i,&payload)||!expect(read,ctx,a,2)||
           !expect(read,ctx,a+8,payload))return 0;
    }
    /* Fail closed on replaced backing storage or a page/owner change. */
    if(!expect(read,ctx,p.table,p.records)||!expect(read,ctx,p.table+4,COUNT)||
       !expect(read,ctx,p.table+0xc,STRIDE)||!expect(read,ctx,resource+0xc,p.table)||
       !expect(read,ctx,MAIN+0x6b0,6)||!expect(read,ctx,MAIN+0x6b4,6)||
       !expect(read,ctx,MAIN+4,resource))return 0;
    *out=p;return 1;
}
