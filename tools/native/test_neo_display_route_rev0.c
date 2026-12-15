/* Boundary test: real new route, mock session and assembly gate.
 * This does not exercise retail XBE, rendering or settings persistence. */
#include "neo_display_route_rev0.h"
#include <assert.h>
#include <stdio.h>
#define MAIN 0x5a4b68u
static CE_NeoDisplayRoute d;
static CE_NeoSession s;
static CE_NeoDisplayRouteProof p;
static CE_Profile profile;
static CE_NeoSessionOps ops;
static CE_NeoRadarOps radar;
static volatile unsigned owner,actions,policy;
static unsigned opens,polls,native,draws,fail_open;
unsigned ce_neo_session_owner(const CE_NeoSession *x)
{return x->router.phase==CE_NEO_FREE?0:MAIN;}
void ce_neo_session_abort(CE_NeoSession *x){x->router.phase=CE_NEO_FREE;}
int ce_neo_session_sync(CE_NeoSession *x,const CE_NeoSessionProof *q)
{assert(q);return ce_neo_session_owner(x)?CE_SESSION_OWNED:CE_SESSION_IDLE;}
int ce_neo_session_open_radar(CE_NeoSession *x,const CE_NeoSessionProof *q,const CE_Profile *a,
                              const CE_NeoSessionOps *o,const CE_NeoRadarOps *r)
{
    assert(x==&s&&q&&a==&profile&&o==&ops&&r==&radar);
    opens++;if(fail_open)return 0;x->router.phase=CE_NEO_ENTER_RELEASE;return 1;
}
int ce_neo_session_poll(CE_NeoSession *x,const CE_NeoSessionProof *q,unsigned e,
                         unsigned a,unsigned h,int fresh)
{
    (void)e;assert(q&&fresh);polls++;
    if(x->router.phase==CE_NEO_ENTER_RELEASE&&!a&&!h)x->router.phase=CE_NEO_ACTIVE;
    else if(x->router.phase==CE_NEO_ACTIVE&&a==32)x->router.phase=CE_NEO_EXIT_RELEASE;
    else if(x->router.phase==CE_NEO_EXIT_RELEASE&&!a&&!h)x->router.phase=CE_NEO_FREE;
    return ce_neo_session_owner(x)?CE_SESSION_OWNED:CE_SESSION_RELEASED;
}
int ce_neo_session_draw(CE_NeoSession *x,const CE_NeoSessionProof *q,const CE_NeoCameraSample *c)
{assert(x==&s&&q);(void)c;draws++;return CE_SESSION_OWNED;}
static void reset(void)
{
    d=(CE_NeoDisplayRoute){0};s=(CE_NeoSession){0};
    p=(CE_NeoDisplayRouteProof){{MAIN,MAIN,1,2,3,640,480,CE_VIDEO_480P_60,6},4,44};
    owner=actions=policy=opens=polls=native=draws=fail_open=0;
    assert(!ce_neo_display_route_bind(&d,&s,&owner,&actions,&owner));
    assert(ce_neo_display_route_bind(&d,&s,&owner,&actions,&policy));
    assert(!ce_neo_display_route_bind(&d,&s,&owner,&actions,&policy));
    assert(!ce_neo_display_route_commit(&d,&p));
    assert(ce_neo_display_route_prepare(&d)&&policy==2);
    assert(!ce_neo_display_route_restore_finish(&d));
    assert(ce_neo_display_route_commit(&d,&p)&&policy==2);
    assert(!ce_neo_display_route_prepare(&d));
}
static void begin(unsigned e,int fresh,unsigned h)
{assert(ce_neo_display_route_begin(&d,&p,e,fresh,h));}
static void event(const CE_NeoDisplayRouteProof *q,unsigned obj,unsigned i,unsigned v)
{
    if(ce_neo_display_route_event(&d,q,obj,i,v))return;
    if(owner==obj&&obj==MAIN){if(i<=8)actions|=1u<<i;return;}native++;
}
static void end(void){ce_neo_display_route_end(&d,&p,&profile,&ops,&radar);}
static void open(unsigned e)
{
    begin(e,1,16);event(&p,MAIN,4,0x80);assert(owner==MAIN&&!opens);
    event(&p,MAIN,4,0x80);end();assert(opens==1&&!polls&&!actions&&owner==MAIN);
}
int main(void)
{
    reset();
    assert(ce_neo_display_route_restore_begin(&d)&&policy==2);
    ce_neo_display_route_sync(&d,0);assert(policy==2);
    assert(ce_neo_display_route_restore_finish(&d)&&!policy);
    p.remap=0;begin(1,1,16);event(&p,MAIN,4,0x80);end();assert(native==1&&!opens&&!policy);
    p.remap=4;p.frame=43;
    assert(ce_neo_display_route_prepare(&d)&&policy==2);
    assert(ce_neo_display_route_commit(&d,&p)&&policy==1);
    begin(2,1,8);event(&p,MAIN,3,0x80);end();assert(native==2&&!opens&&policy==1);
    p.frame=44;begin(3,1,8);event(&p,MAIN,3,0x80);event(&p,MAIN,2,0x80);end();
    assert(native==2&&!owner&&policy==2);
    begin(4,0,16);event(&p,MAIN,4,0x80);end();assert(native==2&&!opens);
    begin(5,1,18);event(&p,MAIN,4,0x80);event(&p,MAIN,1,0x80);end();assert(native==3&&!opens);
    begin(6,1,16);event(&p,MAIN,0,0x80);event(&p,MAIN,4,0x80);end();assert(native==4&&!opens);
    open(7);assert(ce_neo_display_route_draw(&d,&p,0)==CE_SESSION_OWNED&&draws==1);
    begin(7,1,0);end();assert(!polls);begin(8,1,0);end();assert(polls==1&&s.router.phase==CE_NEO_ACTIVE);
    begin(9,1,32);event(&p,MAIN,5,0x80);end();assert(s.router.phase==CE_NEO_EXIT_RELEASE&&owner==MAIN);
    begin(10,0,0);end();assert(owner==MAIN);begin(11,1,0);end();assert(!owner&&!actions&&p.frame==44);
    begin(12,1,2);event(&p,MAIN,1,0x80);end();assert(native==5);
    reset();fail_open=1;open(1);assert(d.waiting&&!ce_neo_session_owner(&s));
    begin(2,1,16);event(&p,MAIN,4,0x80);end();assert(opens==1&&owner==MAIN);
    begin(3,1,0);end();assert(!owner);
    reset();open(0xffffffffu);begin(0,1,0);end();assert(polls==1);
    begin(1,1,16);event(&p,MAIN,4,0x80);event(0,MAIN,5,0x80);
    assert(!owner&&!actions);event(&p,MAIN,1,0x80);event(&p,123,1,0x80);end();
    assert(native==1&&polls==1&&!owner);
    reset();begin(1,1,16);event(&p,MAIN,4,0x80);p.remap++;
    end();assert(!opens&&!owner);
    reset();open(1);p.display.generation++;ce_neo_display_route_sync(&d,&p);
    assert(!owner&&!ce_neo_session_owner(&s));
    reset();s.quarantined=1;begin(1,1,16);event(&p,MAIN,4,0x80);end();assert(!opens&&!native&&!owner);
    reset();p.frame=43;ce_neo_display_route_sync(&d,&p);assert(policy==1);
    ce_neo_display_route_sync(&d,0);assert(policy==2);
    p.remap++;ce_neo_display_route_sync(&d,&p);assert(policy==2);
    begin(1,1,8);event(&p,MAIN,3,0x80);end();assert(!native);
    assert(ce_neo_display_route_restore_begin(&d)&&policy==2);
    assert(ce_neo_display_route_restore_finish(&d)&&policy==0);
    reset();open(1);p.display.generation++;p.frame=43;
    begin(2,1,16);assert(d.blocked&&policy==2&&!owner);
    event(&p,MAIN,4,0x80);event(&p,MAIN,1,0x80);end();assert(!native&&!polls);
    reset();open(1);assert(ce_neo_display_route_restore_begin(&d)&&policy==2&&!owner);
    assert(ce_neo_display_route_restore_finish(&d)&&!policy);
    reset();assert(ce_neo_display_route_restore_begin(&d));
    assert(ce_neo_display_route_restore_finish(&d));
    assert(ce_neo_display_route_prepare(&d));p.remap=0;
    assert(!ce_neo_display_route_commit(&d,&p)&&policy==2);
    assert(ce_neo_display_route_restore_begin(&d)&&policy==2);
    assert(ce_neo_display_route_restore_finish(&d)&&!policy);
    puts("PASS: five-slot route, native event policy lifecycle and proof-loss barriers");
    return 0;
}
