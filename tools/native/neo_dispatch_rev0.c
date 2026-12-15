#include "neo_dispatch_rev0.h"
#define MAIN 0x5a4b68u
#define DOWN 2u
#define HELD 0x3ffu
#define ACTIONS 0x1ffu
static int bound(const CE_NeoDispatch *d)
{return d&&d->entry&&d->owner&&d->actions;}
static void publish(CE_NeoDispatch *d)
{
    unsigned next=ce_neo_entry_owner(d->entry);
    if(next!=MAIN)next=0;
    if(*d->owner!=next){
        if(d->open&&*d->owner==MAIN)d->blocked=1;
        *d->owner=0;
        *d->actions=0;
        *d->owner=next;
    }
}
int ce_neo_dispatch_bind(CE_NeoDispatch *d,CE_NeoEntry *e,
                         volatile unsigned *owner,volatile unsigned *actions)
{
    if(!d||d->entry||!e||!owner||!actions||owner==actions||*owner||
       *actions||ce_neo_entry_owner(e))return 0;
    d->entry=e;d->owner=owner;d->actions=actions;return 1;
}
void ce_neo_dispatch_sync(CE_NeoDispatch *d,const CE_NeoEntryProof *p)
{
    if(!bound(d))return;
    ce_neo_entry_sync(d->entry,p);publish(d);
}
int ce_neo_dispatch_begin(CE_NeoDispatch *d,const CE_NeoEntryProof *p,
                          unsigned epoch,int fresh,unsigned held)
{
    unsigned delta;
    if(!bound(d)||d->open)return 0;
    ce_neo_dispatch_sync(d,p);
    *d->actions=0;
    delta=epoch-d->epoch;
    d->fresh=fresh&&!(held&~HELD)&&(!d->seen||(delta&&delta<0x80000000u));
    if(!d->seen||(delta&&delta<0x80000000u)){d->seen=1;d->epoch=epoch;}
    d->held=d->fresh?held:HELD;
    d->open=1;d->blocked=d->entered=d->forwarded=0;
    return 1;
}
int ce_neo_dispatch_event(CE_NeoDispatch *d,const CE_NeoEntryProof *p,
                          unsigned object,unsigned index,unsigned value)
{
    if(!bound(d)||!d->open||object!=MAIN)return 0;
    ce_neo_dispatch_sync(d,p);
    if(d->blocked)return 1; /* proof lost: no same-poll edge leakage */
    if(*d->owner==MAIN){
        if(index>8||value!=0x80u){d->fresh=0;return 1;}
        return 0; /* assembly gate captures the qualified event */
    }
    if(!d->forwarded&&d->fresh&&d->held==DOWN&&index==1&&value==0x80u&&
       ce_neo_entry_take_down(d->entry,p,d->epoch,DOWN,d->held,1)){
        d->entered=1;publish(d);return 1; /* consume opening edge once */
    }
    d->forwarded=1;return 0;
}
void ce_neo_dispatch_end(CE_NeoDispatch *d,const CE_NeoEntryProof *p,
                         const CE_Profile *active,const CE_NeoSessionOps *ops)
{
    unsigned a;
    if(!bound(d)||!d->open)return;
    ce_neo_dispatch_sync(d,p);
    a=*d->actions;*d->actions=0;
    d->open=0;
    if(*d->owner==MAIN&&!d->blocked&&!d->entered&&d->fresh&&!(a&~ACTIONS))
        ce_neo_entry_poll(d->entry,p,d->epoch,a,d->held,1,active,ops);
    publish(d);
}
int ce_neo_dispatch_draw(CE_NeoDispatch *d,const CE_NeoEntryProof *p,
                         const CE_NeoCameraSample *cam,const CE_NeoBackend *backend)
{
    int r;
    if(!bound(d)||d->open)return CE_NEO_FAILED;
    ce_neo_dispatch_sync(d,p);
    r=ce_neo_entry_draw(d->entry,p,cam,backend);
    publish(d);return r;
}
