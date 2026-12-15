#include "neo_cursor_rev0.h"
#define MAIN 0x5a4b68u
#define NO_NEXT (~0u)
/* Native SList: data/count/element size at +0/+4/+0xc. */
static int span(unsigned a,unsigned count,unsigned stride)
{
    return a&&!(a&3u)&&count&&count<=0x7fffffffu&&
        count<=~0u/stride&&a<=~0u-(count*stride-1u);
}
static int eq(CE_NeoRead32 read,void *ctx,unsigned a,unsigned wanted)
{unsigned v;return read(ctx,a,&v)&&v==wanted;}
static int list(CE_NeoRead32 read,void *ctx,unsigned p,unsigned stride,
                unsigned *base,unsigned *count)
{
    return span(p,1,16)&&read(ctx,p,base)&&read(ctx,p+4,count)&&
        eq(read,ctx,p+0xc,stride)&&span(*base,*count,stride);
}
int ce_rev0_cursor_sample(CE_NeoRead32 read,void *ctx,const CE_NeoFocusLabels *p,
                          unsigned animation,CE_NeoCursor *out)
{
    CE_NeoCursor s;
    unsigned table,base,n,frames,cur,next,last,r;
    if(!read||!p||!out||!p->generation||!span(p->resource,1,16)||
       !span(p->table,1,16)||!span(p->records,151,16))return 0;
    if(!eq(read,ctx,MAIN+4,p->resource)||!eq(read,ctx,MAIN+0x6b0,6)||
       !eq(read,ctx,MAIN+0x6b4,6)||!eq(read,ctx,p->resource+0xc,p->table)||
       !eq(read,ctx,p->table,p->records)||!eq(read,ctx,p->table+4,151)||
       !eq(read,ctx,p->table+0xc,16)||!read(ctx,p->resource+8,&table)||
       !list(read,ctx,table,60,&base,&n)||animation>=n)return 0;
    r=base+animation*60;
    if(!read(ctx,r,&s.flags)||!read(ctx,r+4,&frames)||
       !list(read,ctx,frames,8,&s.keyframes,&s.count)||
       !read(ctx,r+0xc,&s.time_bits)||!read(ctx,r+0x14,&cur)||
       !read(ctx,r+0x18,&next)||!read(ctx,r+0x1c,&last))return 0;
    if(last!=s.keyframes+(s.count-1)*8||cur<s.keyframes||cur>last||
       ((cur-s.keyframes)&7u)||next!=(cur==last?0:cur+8))return 0;
    s.current=(cur-s.keyframes)/8;s.next=next?s.current+1:NO_NEXT;
    s.resource=p->resource;s.generation=p->generation;
    s.animation=animation;s.record=r;
    /* Recheck the captured cursor and its backing storage, then page and
     * owner. This is not a concurrency/lifetime barrier; caller owns both. */
    if(!eq(read,ctx,r,s.flags)||!eq(read,ctx,r+0xc,s.time_bits)||
       !eq(read,ctx,r+0x14,cur)||!eq(read,ctx,r+0x18,next)||
       !eq(read,ctx,r+0x1c,last)||!eq(read,ctx,r+4,frames)||
       !eq(read,ctx,frames,s.keyframes)||!eq(read,ctx,frames+4,s.count)||
       !eq(read,ctx,frames+0xc,8)||!eq(read,ctx,table,base)||
       !eq(read,ctx,table+4,n)||!eq(read,ctx,table+0xc,60)||
       !eq(read,ctx,p->resource+8,table)||!eq(read,ctx,p->resource+0xc,p->table)||
       !eq(read,ctx,p->table,p->records)||!eq(read,ctx,p->table+4,151)||
       !eq(read,ctx,p->table+0xc,16)||!eq(read,ctx,MAIN+0x6b0,6)||
       !eq(read,ctx,MAIN+0x6b4,6)||!eq(read,ctx,MAIN+4,p->resource))return 0;
    *out=s;return 1;
}
