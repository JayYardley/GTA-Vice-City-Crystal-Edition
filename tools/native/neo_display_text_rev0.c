#include "neo_display_text_rev0.h"
#define MAIN 0x5a4b68u
#define HUD 0x440e7au
#define STRIDE 0x110u
static const unsigned short hud_label[]={ 'H','U','D',' ','M','O','D','E',0 };
static const unsigned short config_label[]={ 'C','R','Y','S','T','A','L',' ','C','O','N','F','I','G',0 };
static const unsigned short on[]={ 'O','N',0 }, off[]={ 'O','F','F',0 }, blank[]={0};
static CE_NeoTextMap active;
static unsigned live,seen,bad,hud_on;
static int span(unsigned p,unsigned n)
{return p&&!(p&3u)&&n&&p<=~0u-(n-1u);}
static int eq(CE_NeoRead32 r,void *c,unsigned a,unsigned expected)
{unsigned v;return r(c,a,&v)&&v==expected;}
static int children(CE_NeoRead32 r,void *c,unsigned scene,unsigned count,unsigned *base)
{
    unsigned list,cap;
    return span(scene,STRIDE)&&eq(r,c,scene,1)&&eq(r,c,scene+0xb4,count)&&
        r(c,scene+0xb0,&list)&&span(list,16)&&eq(r,c,list+4,count)&&
        r(c,list+8,&cap)&&cap>=count&&cap<=~0u/STRIDE&&
        eq(r,c,list+12,STRIDE)&&r(c,list,base)&&span(*base,count*STRIDE);
}
static unsigned lower(unsigned ch)
{return ch>='A'&&ch<='Z'?ch+('a'-'A'):ch;}
static int string_is(CE_NeoRead32 r,void *c,unsigned ptr,const char *s)
{
    unsigned i,v,ch;
    if(!ptr||(ptr&1u)||ptr>~0u-64u)return 0;
    /* Reader uses aligned DWORDs; UTF-16 strings may be 2-byte aligned. */
    for(i=0;i<32;i++){
        unsigned a=ptr+2*i;
        if(!r(c,a&~3u,&v))return 0;
        ch=(v>>((a&2u)*8u))&0xffffu;
        if(lower(ch)!=(unsigned char)s[i])return 0;
        if(!ch)return 1;
    }
    return 0;
}
static int slot(CE_NeoRead32 r,void *c,CE_NeoTextSlot *s,unsigned obj,
                unsigned role,const char *expected)
{
    unsigned ptr,brush,font;
    if(!span(obj,STRIDE)||!eq(r,c,obj,4)||!r(c,obj+0xb0,&ptr)||
       !r(c,obj+0xb4,&brush)||!span(brush,4)||!r(c,obj+0xc0,&font)||
       !span(font,8)||!r(c,font+4,&font)||!span(font,4)||
       !string_is(r,c,ptr,expected))return 0;
    s->object=obj;s->original=ptr;s->role=role;return 1;
}
int ce_rev0_display_text_prepare(CE_NeoRead32 r,void *c,unsigned resource,
                                 unsigned generation,CE_NeoTextMap *out)
{
    static const unsigned idx[]={303,304,310,311};
    static const char *const names[]={"radar mode","hud mode","radar mode","hud mode"};
    static const char *const hud[]={"on","on","off","off"};
    static const char *const radar[]={"map & blips","map & blips","blips only","blips only","off","off"};
    CE_NeoTextMap m;unsigned hb,rb,i,j;
    if(!r||!out||!generation||!span(resource,0x28)||
       !eq(r,c,MAIN+0x6b0,6)||!eq(r,c,MAIN+0x6b4,6)||
       !r(c,resource+0x24,&m.scene)||!children(r,c,m.scene,344,&m.base)||
       !children(r,c,m.base+305*STRIDE,4,&hb)||
       !children(r,c,m.base+306*STRIDE,6,&rb))return 0;
    for(i=0;i<4;i++)if(!slot(r,c,&m.slot[i],m.base+idx[i]*STRIDE,
                         (i&1)?CE_TEXT_CONFIG_LABEL:CE_TEXT_HUD_LABEL,names[i]))return 0;
    for(i=0;i<4;i++)if(!slot(r,c,&m.slot[4+i],hb+i*STRIDE,CE_TEXT_CONFIG_VALUE,hud[i]))return 0;
    for(i=0;i<6;i++)if(!slot(r,c,&m.slot[8+i],rb+i*STRIDE,CE_TEXT_HUD_VALUE,radar[i]))return 0;
    for(i=0;i<14;i++)for(j=0;j<i;j++)if(m.slot[i].object==m.slot[j].object)return 0;
    m.resource=resource;m.generation=generation;*out=m;return 1;
}
int ce_rev0_display_text_begin(CE_NeoRead32 r,void *c,const CE_NeoTextMap *m,
                              unsigned resource,unsigned generation)
{
    CE_NeoTextMap now;unsigned i,v;
    if(live||!m||resource!=m->resource||generation!=m->generation||
       !ce_rev0_display_text_prepare(r,c,resource,generation,&now)||
       now.scene!=m->scene||now.base!=m->base||!r(c,HUD&~3u,&v))return 0;
    v=(v>>((HUD&3u)*8u))&255u;if(v>1)return 0;
    for(i=0;i<14;i++)if(now.slot[i].object!=m->slot[i].object||
       now.slot[i].original!=m->slot[i].original||now.slot[i].role!=m->slot[i].role)return 0;
    active=now;seen=bad=0;hud_on=v;live=1;return 1;
}
const unsigned short *ce_rev0_display_text_substitute(unsigned object,const unsigned short *original)
{
    unsigned i;
    if(!live)return original;
    for(i=0;i<14;i++)if(active.slot[i].object==object){
        const CE_NeoTextSlot *s=&active.slot[i];
        /* Use unsigned long for a pointer-sized cast in host fixtures and
         * the 32-bit native build; no dereference of the incoming string. */
        if((unsigned long)original!=(unsigned long)s->original){bad=1;return original;}
        seen|=s->role;
        switch(s->role){
        case CE_TEXT_HUD_LABEL:return hud_label;
        case CE_TEXT_CONFIG_LABEL:return config_label;
        case CE_TEXT_HUD_VALUE:return hud_on?on:off;
        case CE_TEXT_CONFIG_VALUE:return blank;
        default:bad=1;return original;
        }
    }
    return original;
}
unsigned ce_rev0_display_text_end(void)
{
    unsigned result=live&&!bad?seen:0;
    live=seen=bad=hud_on=0;return result;
}
