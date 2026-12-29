#include "neo_font_guard_rev0.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define FONT 0x10000u
typedef struct {unsigned depth,matrix,offset,batch,dispatch,reads,fail,change;} Mock;
static int rd(void *ctx,unsigned a,unsigned *v)
{
    Mock *m=ctx;
    if(++m->reads==m->fail)return 0;
    if(m->reads==m->change)m->depth++;
    if(a==FONT+0x12c)*v=m->dispatch;
    else if(a==0x5aabc0)*v=m->depth;
    else if(a==0x5aab40+4*m->depth)*v=m->matrix;
    else if(a==0x5ab478)*v=m->offset;
    else if(a==0x5ac2fc+m->offset)*v=m->batch;
    else return 0;
    return 1;
}
static Mock good(void){Mock m={1,0x20000,0x40,0,0x1a76f0,0,0,0};return m;}
int main(void)
{
    CE_NeoFontGuard g,old;Mock m;unsigned i;unsigned short out[CE_NEO_FONT_CAP];char s[65];
    for(i=0;i<CE_NEO_FONT_CAP;i++)out[i]=0xbeef;
    assert(!ce_rev0_font_encode("bad\n",out)&&out[0]==0xbeef);
    assert(!ce_rev0_font_encode("\xc3\xa9",out)&&out[0]==0xbeef);
    assert(!ce_rev0_font_encode("",out)&&out[0]==0xbeef);
    memset(s,'X',64);s[64]=0;assert(!ce_rev0_font_encode(s,out)&&out[0]==0xbeef);
    s[63]=0;assert(ce_rev0_font_encode(s,out)&&out[62]=='X'&&!out[63]);
    assert(ce_rev0_font_encode("Crystal Config",out)&&out[0]=='C'&&!out[14]);
    m=good();assert(ce_rev0_font_preflight(rd,&m,FONT,&g));old=g;
    assert(ce_rev0_font_postflight(rd,&m,&g));
    for(i=1;i<=10;i++){m=good();m.fail=i;assert(!ce_rev0_font_preflight(rd,&m,FONT,&g));assert(!memcmp(&g,&old,sizeof g));}
    m=good();m.dispatch=0x1a5e10;assert(!ce_rev0_font_preflight(rd,&m,FONT,&g));
    m=good();m.depth=31;assert(!ce_rev0_font_preflight(rd,&m,FONT,&g));
    m=good();m.depth=0;assert(!ce_rev0_font_preflight(rd,&m,FONT,&g));
    m=good();m.depth=30;assert(ce_rev0_font_preflight(rd,&m,FONT,&g));
    m=good();m.batch=0x40000;assert(!ce_rev0_font_preflight(rd,&m,FONT,&g));
    m=good();m.offset=0xfffffffc;assert(!ce_rev0_font_preflight(rd,&m,FONT,&g));
    m=good();m.matrix=3;assert(!ce_rev0_font_preflight(rd,&m,FONT,&g));
    m=good();m.change=6;assert(!ce_rev0_font_preflight(rd,&m,FONT,&g));
    g=old;m=good();m.depth=2;assert(!ce_rev0_font_postflight(rd,&m,&g));
    m=good();m.matrix+=4;assert(!ce_rev0_font_postflight(rd,&m,&g));
    m=good();m.offset+=4;assert(!ce_rev0_font_postflight(rd,&m,&g));
    m=good();m.batch=1;assert(!ce_rev0_font_postflight(rd,&m,&g));
    assert(!ce_rev0_font_preflight(rd,&m,0xffffffffu,&g));
    puts("PASS: ASCII bounds, atlas dispatch, stack headroom, idle workspace, stale context and unchanged output");return 0;
}
