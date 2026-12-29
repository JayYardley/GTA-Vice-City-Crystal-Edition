#include "neo_display_root_rev0.h"
#define MAIN 0x5a4b68u
#define ANIMATIONS 67u
#define ROOT_FRAMES 45u

typedef struct { unsigned flags,queue,table,base; } RootBacking;
static int span(unsigned a,unsigned n)
{return a&&!(a&3u)&&a<=~0u-(n-1u);}
static int eq(CE_NeoRead32 read,void *ctx,unsigned a,unsigned wanted)
{unsigned v;return read(ctx,a,&v)&&v==wanted;}
static int backing(CE_NeoRead32 read,void *ctx,unsigned r,RootBacking *b)
{
    return span(r,0x24)&&eq(read,ctx,MAIN+4,r)&&
        eq(read,ctx,MAIN+0x6b0,6)&&eq(read,ctx,MAIN+0x6b4,6)&&
        read(ctx,r,&b->flags)&&!(b->flags&2u)&&
        read(ctx,r+0x20,&b->queue)&&span(b->queue,0x408)&&
        eq(read,ctx,b->queue+0x400,0)&&eq(read,ctx,b->queue+0x404,0)&&
        read(ctx,r+8,&b->table)&&span(b->table,16)&&
        eq(read,ctx,b->table+4,ANIMATIONS)&&eq(read,ctx,b->table+0xc,60)&&
        read(ctx,b->table,&b->base)&&span(b->base,ANIMATIONS*60);
}
int ce_rev0_display_root_sample(CE_NeoRead32 read,void *ctx,
                                const CE_NeoFocusLabels *p,CE_NeoCursor *out)
{
    RootBacking before,after;
    CE_NeoCursor s;
    if(!read||!p||!out||!p->generation||!backing(read,ctx,p->resource,&before)||
       !ce_rev0_cursor_sample(read,ctx,p,0,&s)||s.record!=before.base||
       s.count!=ROOT_FRAMES||s.current<40||s.current>44||
       !backing(read,ctx,p->resource,&after)||
       before.flags!=after.flags||before.queue!=after.queue||
       before.table!=after.table||before.base!=after.base)return 0;
    *out=s;return 1;
}
