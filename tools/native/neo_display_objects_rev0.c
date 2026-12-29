#include "neo_display_objects_rev0.h"
static int span(unsigned p,unsigned n)
{return p&&!(p&3u)&&n&&p<=~0u-(n-1u);}
static int eq(CE_NeoRead32 r,void *ctx,unsigned a,unsigned want)
{unsigned v;return r(ctx,a,&v)&&v==want;}
static int list(CE_NeoRead32 r,void *ctx,unsigned p,unsigned count,unsigned stride,unsigned *base)
{
    unsigned capacity;
    return span(p,16)&&eq(r,ctx,p+4,count)&&r(ctx,p+8,&capacity)&&
        capacity>=count&&capacity<=~0u/stride&&eq(r,ctx,p+12,stride)&&
        r(ctx,p,base)&&span(*base,count*stride);
}
/* These are the early gates of the retail draw dispatch, not a guarantee
 * of submission, nonzero alpha, projected bounds or an authored selection. */
static unsigned gate(unsigned parent_flags,unsigned type,unsigned flags)
{
    if(type<1||type>4)return CE_NEO_GATE_UNKNOWN;
    if(!(parent_flags&4u)||!(flags&4u)||(type==4&&(flags&0x01000000u)))
        return CE_NEO_GATE_BLOCKED;
    return CE_NEO_GATE_OPEN;
}
static int capture(CE_NeoRead32 r,void *ctx,const CE_NeoFocusLabels *proof,CE_NeoDisplayObjects *s)
{
    unsigned root,i,j;
    if(!ce_rev0_display_root_sample(r,ctx,proof,&s->cursor)||
       s->cursor.resource!=proof->resource||s->cursor.generation!=proof->generation||
       s->cursor.animation!=0||!span(proof->resource,0x28))return 0;
    root=s->cursor.record;
    if(!span(root,60)||!eq(r,ctx,root+0x34,~0u)||!eq(r,ctx,root+0x38,~0u)||
       !r(ctx,root+0x20,&s->scene)||!span(s->scene,0x110)||
       !eq(r,ctx,proof->resource+0x24,s->scene)||!r(ctx,s->scene,&s->scene_type)||s->scene_type!=1u||
       !r(ctx,s->scene+8,&s->scene_flags)||(s->scene_flags&1u)||
       !r(ctx,s->scene+0xb4,&s->count)||s->count<9||s->count>4096||
       !r(ctx,s->scene+0xb0,&s->children)||!list(r,ctx,s->children,s->count,0x110,&s->child_base)||
       !r(ctx,root+0x24,&s->pointers)||!list(r,ctx,s->pointers,s->count,4,&s->pointer_base)||
       !r(ctx,root+0x2c,&s->states)||!list(r,ctx,s->states,s->count,0xa0,&s->state_base)||
       s->children==s->pointers||s->children==s->states||s->pointers==s->states||
       s->child_base==s->pointer_base||s->child_base==s->state_base||s->pointer_base==s->state_base)return 0;
    for(j=0;j<16;j++)if(!r(ctx,s->scene+0x10+j*4,&s->scene_matrix[j]))return 0;
    for(i=0;i<2;i++){
        CE_NeoDisplayObject *o=&s->pair[i];
        unsigned index=7+i;
        o->object=s->child_base+index*0x110;
        o->state=s->state_base+index*0xa0;
        if(!eq(r,ctx,s->pointer_base+index*4,o->object)||!eq(r,ctx,o->state+4,o->object)||
           !r(ctx,o->state,&o->dirty)||!r(ctx,o->state+8,&o->matrix_pending)||
           !r(ctx,o->object,&o->type_word)||!r(ctx,o->object+8,&o->flags))return 0;
        o->draw_gate=gate(s->scene_flags,o->type_word,o->flags);
        for(j=0;j<16;j++)if(!r(ctx,o->object+0x10+j*4,&o->matrix[j]))return 0;
    }
    return 1;
}
static int same(const CE_NeoDisplayObjects *a,const CE_NeoDisplayObjects *b)
{
    unsigned i,j;
    const CE_NeoCursor *x=&a->cursor,*y=&b->cursor;
    if(x->resource!=y->resource||x->generation!=y->generation||x->animation!=y->animation||
       x->record!=y->record||x->keyframes!=y->keyframes||x->count!=y->count||
       x->current!=y->current||x->next!=y->next||x->flags!=y->flags||x->time_bits!=y->time_bits||
       a->scene!=b->scene||a->children!=b->children||a->child_base!=b->child_base||
       a->pointers!=b->pointers||a->pointer_base!=b->pointer_base||a->states!=b->states||
       a->state_base!=b->state_base||a->count!=b->count||
       a->scene_type!=b->scene_type||a->scene_flags!=b->scene_flags)return 0;
    for(j=0;j<16;j++)if(a->scene_matrix[j]!=b->scene_matrix[j])return 0;
    for(i=0;i<2;i++){
        const CE_NeoDisplayObject *p=&a->pair[i],*q=&b->pair[i];
        if(p->object!=q->object||p->state!=q->state||p->type_word!=q->type_word||
           p->flags!=q->flags||p->dirty!=q->dirty||p->matrix_pending!=q->matrix_pending||
           p->draw_gate!=q->draw_gate)return 0;
        for(j=0;j<16;j++)if(p->matrix[j]!=q->matrix[j])return 0;
    }
    return 1;
}
int ce_rev0_display_objects(CE_NeoRead32 r,void *ctx,const CE_NeoFocusLabels *proof,CE_NeoDisplayObjects *out)
{
    CE_NeoDisplayObjects a,b;
    if(!r||!proof||!out||!proof->generation||!capture(r,ctx,proof,&a)||
       !capture(r,ctx,proof,&b)||!same(&a,&b))return 0;
    *out=a;return 1;
}
