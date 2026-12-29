#include "neo_shape_backing_rev0.h"
static int span(unsigned p,unsigned n)
{return p&&!(p&3u)&&n&&p<=~0u-(n-1u);}
static int eq(CE_NeoRead32 r,void *ctx,unsigned a,unsigned want)
{unsigned v;return r(ctx,a,&v)&&v==want;}
static int capture(CE_NeoRead32 r,void *ctx,const CE_NeoDisplayObject *o,unsigned index,CE_NeoShapeBacking *s)
{
    unsigned i,capacity,stride;
    s->object=o->object;s->flags=o->flags;s->index=index;
    if(!span(o->object,0xbc)||!eq(r,ctx,o->object,2)||!eq(r,ctx,o->object+8,o->flags))return 0;
    for(i=0;i<16;i++)if(!eq(r,ctx,o->object+0x10+4*i,o->matrix[i]))return 0;
    if(!r(ctx,o->object+0xb8,&s->cache))return 0;
    for(i=0;i<16;i++)if(!r(ctx,o->object+0x50+4*i,&s->composed[i]))return 0;
    if(s->cache){
        s->path=CE_NEO_SHAPE_CACHED;
        return !index&&span(s->cache,0x4c)&&r(ctx,s->cache+4,&s->frame)&&span(s->frame,4)&&
            r(ctx,s->cache+0x48,&s->callback)&&s->callback;
    }
    s->path=CE_NEO_SHAPE_RECORDS;
    if(!r(ctx,o->object+0xb0,&s->owner)||!span(s->owner,4)||
       !r(ctx,s->owner,&s->list)||!span(s->list,16)||
       !r(ctx,s->list+4,&s->count)||!s->count||s->count>4096||index>=s->count||
       !r(ctx,s->list+8,&capacity)||capacity<s->count||capacity>~0u/12u||
       !r(ctx,s->list+12,&stride)||stride!=12||!r(ctx,s->list,&s->base)||!span(s->base,s->count*12))return 0;
    s->record=s->base+12*index;
    return r(ctx,s->record,&s->record_flags)&&r(ctx,s->record+4,&s->brush)&&span(s->brush,4)&&
        r(ctx,s->record+8,&s->geometry)&&span(s->geometry,0x6c);
}
static int same(const CE_NeoShapeBacking *a,const CE_NeoShapeBacking *b)
{
    unsigned i;
    if(a->path!=b->path||a->object!=b->object||a->flags!=b->flags||a->cache!=b->cache||
       a->frame!=b->frame||a->callback!=b->callback||a->owner!=b->owner||a->list!=b->list||
       a->base!=b->base||a->count!=b->count||a->index!=b->index||a->record!=b->record||
       a->record_flags!=b->record_flags||a->brush!=b->brush||a->geometry!=b->geometry)return 0;
    for(i=0;i<16;i++)if(a->composed[i]!=b->composed[i])return 0;
    return 1;
}
int ce_rev0_shape_backing(CE_NeoRead32 r,void *ctx,const CE_NeoDisplayObject *o,unsigned index,CE_NeoShapeBacking *out)
{
    CE_NeoShapeBacking a={0},b={0};
    if(!r||!o||!out||o->type_word!=2||o->draw_gate!=CE_NEO_GATE_OPEN||!(o->flags&4)||
       !capture(r,ctx,o,index,&a)||!capture(r,ctx,o,index,&b)||!same(&a,&b))return 0;
    *out=a;return 1;
}
