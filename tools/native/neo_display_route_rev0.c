#include "neo_display_route_rev0.h"
#define MAIN 0x5a4b68u
#define SELECT 16u
#define HELD 0x3ffu
#define ACTIONS 0x1ffu
static int bound(const CE_NeoDisplayRoute *d)
{return d&&d->session&&d->owner&&d->actions;}
static int valid(const CE_NeoDisplayRouteProof *p)
{
    return p&&p->remap&&p->frame>=40&&p->frame<=44&&
        p->display.owner==MAIN&&p->display.top==MAIN&&p->display.resource&&
        p->display.generation&&p->display.layout&&p->display.page==CE_NEO_DISPLAY_PAGE&&
        p->display.width&&p->display.width<=1920&&p->display.height&&p->display.height<=1080&&
        p->display.mode>=CE_VIDEO_480I_60&&p->display.mode<=CE_VIDEO_1080I_60;
}
static int same(const CE_NeoDisplayRouteProof *a,const CE_NeoDisplayRouteProof *b)
{
    return valid(b)&&b->frame==44&&a->remap==b->remap&&
        a->display.resource==b->display.resource&&a->display.generation==b->display.generation&&
        a->display.layout==b->display.layout&&a->display.width==b->display.width&&
        a->display.height==b->display.height&&a->display.mode==b->display.mode;
}
static int busy(const CE_NeoDisplayRoute *d)
{return d->session->busy||d->session->ui.busy;}
static void publish(CE_NeoDisplayRoute *d)
{
    unsigned next=(d->opening||d->waiting||ce_neo_session_owner(d->session)==MAIN)?MAIN:0;
    if(*d->owner!=next){
        if(d->open&&*d->owner==MAIN)d->blocked=1;
        *d->owner=0;*d->actions=0;*d->owner=next;
    }
}
int ce_neo_display_route_bind(CE_NeoDisplayRoute *d,CE_NeoSession *s,
                              volatile unsigned *owner,volatile unsigned *actions)
{
    if(!d||d->session||!s||!owner||!actions||owner==actions||*owner||*actions||
       ce_neo_session_owner(s)||s->busy||s->ui.busy)return 0;
    d->session=s;d->owner=owner;d->actions=actions;return 1;
}
void ce_neo_display_route_sync(CE_NeoDisplayRoute *d,const CE_NeoDisplayRouteProof *p)
{
    if(!bound(d)||busy(d))return;
    if(*d->owner==MAIN&&!same(&d->entry,p)){
        d->opening=d->waiting=0;ce_neo_session_abort(d->session);
    }else if(ce_neo_session_owner(d->session)){
        ce_neo_session_sync(d->session,p?&p->display:0);
    }
    publish(d);
}
int ce_neo_display_route_begin(CE_NeoDisplayRoute *d,const CE_NeoDisplayRouteProof *p,
                               unsigned epoch,int fresh,unsigned held)
{
    unsigned delta;
    if(!bound(d)||busy(d)||d->open)return 0;
    ce_neo_display_route_sync(d,p);*d->actions=0;
    delta=epoch-d->epoch;
    d->fresh=fresh&&!(held&~HELD)&&(!d->seen||(delta&&delta<0x80000000u));
    if(!d->seen||(delta&&delta<0x80000000u)){d->seen=1;d->epoch=epoch;}
    d->held=d->fresh?held:HELD;d->open=1;d->forwarded=d->blocked=0;
    return 1;
}
int ce_neo_display_route_event(CE_NeoDisplayRoute *d,const CE_NeoDisplayRouteProof *p,
                               unsigned object,unsigned index,unsigned value)
{
    if(!bound(d)||busy(d)||!d->open||object!=MAIN)return 0;
    ce_neo_display_route_sync(d,p);
    if(d->blocked)return 1;
    if(*d->owner==MAIN){
        if(index>8||value!=0x80u){d->fresh=0;return 1;}
        return 0; /* existing gate captures the edge */
    }
    if(valid(p)&&p->frame==44&&index>=2&&index<=4){
        /* A command row has no Left/Right toggle. Even stale/mixed Select
         * cannot reach the old native HUD action. Only a lone fresh Select
         * as first forwarded main event may open the new page. */
        if(index==4&&value==0x80u&&!d->forwarded&&d->fresh&&d->held==SELECT&&
           !d->session->quarantined&&!d->session->ui.poisoned){
            d->entry=*p;d->opening=1;publish(d);
        }
        d->forwarded=1;return 1;
    }
    d->forwarded=1;return 0;
}
void ce_neo_display_route_end(CE_NeoDisplayRoute *d,const CE_NeoDisplayRouteProof *p,
                              const CE_Profile *active,const CE_NeoSessionOps *ops,
                              const CE_NeoRadarOps *radar)
{
    unsigned a;
    if(!bound(d)||busy(d)||!d->open)return;
    ce_neo_display_route_sync(d,p);a=*d->actions;*d->actions=0;d->open=0;
    if(d->blocked)return;
    if(d->opening){
        d->opening=0;d->waiting=1;
        if(d->fresh&&!(a&~ACTIONS)&&
           ce_neo_session_open_radar(d->session,&p->display,active,ops,radar))
            d->waiting=0;
        /* Never replay the opening poll, even if the open failed. */
    }else if(d->waiting){
        if(d->fresh&&!a&&!d->held)d->waiting=0;
    }else if(*d->owner==MAIN&&d->fresh&&!(a&~ACTIONS)){
        ce_neo_session_poll(d->session,&p->display,d->epoch,a,d->held,1);
    }
    publish(d);
}
int ce_neo_display_route_draw(CE_NeoDisplayRoute *d,const CE_NeoDisplayRouteProof *p,
                              const CE_NeoCameraSample *cam)
{
    int r;
    if(!bound(d)||busy(d)||d->open)return CE_SESSION_IDLE;
    ce_neo_display_route_sync(d,p);
    if(!ce_neo_session_owner(d->session))return d->session->quarantined?
        CE_SESSION_QUARANTINED:CE_SESSION_IDLE;
    r=ce_neo_session_draw(d->session,&p->display,cam);publish(d);return r;
}
