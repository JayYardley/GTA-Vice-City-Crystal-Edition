/* Boundary fixture: actual dispatch bridge, mocked entry and assembly gate. */
#include "neo_dispatch_rev0.h"
#include <assert.h>
#include <stdio.h>
#define MAIN 0x5a4b68u
static CE_NeoDispatch d;
static CE_NeoEntry e;
static CE_NeoEntryProof p;
static volatile unsigned owner,actions;
static unsigned live,drawn,takes,polls,native,last,held_last,release;
unsigned ce_neo_entry_owner(const CE_NeoEntry *x){assert(x==&e);return live?MAIN:0;}
void ce_neo_entry_sync(CE_NeoEntry *x,const CE_NeoEntryProof *q)
{assert(x==&e);if(!q){live=drawn=0;}}
int ce_neo_entry_draw(CE_NeoEntry *x,const CE_NeoEntryProof *q,const CE_NeoCameraSample *c,const CE_NeoBackend *b)
{assert(x==&e);(void)c;(void)b;drawn=q!=0;return drawn?CE_NEO_OK:CE_NEO_ABSENT;}
int ce_neo_entry_take_down(CE_NeoEntry *x,const CE_NeoEntryProof *q,unsigned ep,unsigned a,unsigned h,int fresh)
{assert(x==&e&&a==2&&h==2&&fresh);(void)ep;takes++;if(!drawn||!q||!q->terminal)return 0;live=1;return 1;}
void ce_neo_entry_poll(CE_NeoEntry *x,const CE_NeoEntryProof *q,unsigned ep,unsigned a,unsigned h,int fresh,const CE_Profile *v,const CE_NeoSessionOps *o)
{assert(x==&e&&q&&live&&fresh);(void)ep;(void)v;(void)o;polls++;last=a;held_last=h;if(release&&!a&&!h)live=0;}
static void event(const CE_NeoEntryProof *q,unsigned object,unsigned i,unsigned v)
{
    if(ce_neo_dispatch_event(&d,q,object,i,v))return;
    if(owner&&owner==object){if(i<=8)actions|=1u<<i;return;}
    native++;
}
static void begin(unsigned ep,int fresh,unsigned h){assert(ce_neo_dispatch_begin(&d,&p,ep,fresh,h));}
static void end(void){ce_neo_dispatch_end(&d,&p,0,0);}
static void reset(void)
{
    d=(CE_NeoDispatch){0};e=(CE_NeoEntry){0};p=(CE_NeoEntryProof){0};p.terminal=1;
    owner=actions=live=drawn=takes=polls=native=last=held_last=release=0;
    assert(ce_neo_dispatch_bind(&d,&e,&owner,&actions));
    assert(!ce_neo_dispatch_bind(&d,&e,&owner,&actions));
}
static void enter(unsigned ep)
{
    assert(ce_neo_dispatch_draw(&d,&p,0,0)==CE_NEO_OK);
    begin(ep,1,2);event(&p,MAIN,1,0x80);assert(owner==MAIN&&live);
    event(&p,MAIN,4,0x80);end();assert(!polls&&!actions);
}
int main(void)
{
    reset();begin(1,1,2);event(&p,MAIN,1,0x80);end();assert(native==1&&!owner);
    assert(ce_neo_dispatch_draw(&d,&p,0,0)==CE_NEO_OK);
    begin(2,0,2);event(&p,MAIN,1,0x80);end();assert(native==2&&!owner);
    begin(3,1,2);event(&p,MAIN,0,0x80);event(&p,MAIN,1,0x80);end();assert(native==4&&!owner);
    begin(4,1,2);event(&p,MAIN,1,0x81);end();assert(native==5&&!owner);
    enter(5);assert(native==5);end();assert(!polls);
    begin(5,1,0);event(&p,MAIN,4,0x80);end();assert(!polls&&!actions);
    begin(4,1,0);end();assert(!polls);
    begin(6,1,0);assert(!ce_neo_dispatch_begin(&d,&p,7,1,0));assert(ce_neo_dispatch_draw(&d,&p,0,0)==CE_NEO_FAILED);end();assert(polls==1&&!last&&!held_last);
    begin(7,1,16);event(&p,MAIN,4,0x80);event(&p,MAIN,4,0x80);event(&p,123,4,0x80);end();assert(polls==2&&last==16&&held_last==16&&native==6);
    begin(8,1,0);event(&p,MAIN,10,0x80);end();assert(polls==2&&!actions);
    begin(9,1,0);actions=0x800;end();assert(polls==2&&!actions);
    release=1;begin(10,0,0);end();assert(owner==MAIN);begin(11,1,0);end();assert(!owner&&polls==3);
    reset();enter(0xffffffffu);begin(0,1,0);end();assert(polls==1);
    begin(1,1,16);event(&p,MAIN,4,0x80);event(0,MAIN,5,0x80);assert(!owner&&!actions);
    event(&p,MAIN,1,0x80);event(&p,123,1,0x80);end();assert(native==1&&polls==1&&!owner);
    reset();enter(1);ce_neo_dispatch_sync(&d,0);assert(!owner&&!actions);begin(2,1,0);end();assert(!polls);
    puts("PASS: dispatch handoff, fresh epochs, edge isolation, drain and proof-loss barriers");return 0;
}
