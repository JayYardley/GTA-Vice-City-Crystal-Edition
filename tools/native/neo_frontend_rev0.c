#include "neo_frontend_rev0.h"
#define MAIN 0x5a4b68u

static int same(const CE_NeoSessionProof *a,const CE_NeoSessionProof *b)
{
    return a->owner==b->owner&&a->top==b->top&&a->resource==b->resource&&
        a->generation==b->generation&&a->layout==b->layout&&a->width==b->width&&
        a->height==b->height&&a->mode==b->mode&&a->page==b->page;
}
static int clean(int r){return r==CE_NEO_FAILED||r==CE_NEO_ABSENT;}
static int ready(const CE_NeoFrontend *f)
{return f&&f->ops&&!f->busy;}
static int sample(CE_NeoFrontend *f,const CE_NeoSessionProof *expected,
                  CE_NeoDisplayRouteProof *p)
{
    CE_NeoSessionProof live;
    int r;
    if(f->fault)return 0;
    *p=(CE_NeoDisplayRouteProof){0};
    r=f->ops->capture(f->ops->ctx,p);
    if(r!=CE_NEO_OK){if(!clean(r))f->fault=1;return 0;}
    if(!p->remap||p->frame<40||p->frame>44||!same(expected,&p->display)||
       !ce_rev0_settings_capture(f->ops->read,f->ops->ctx,&p->display,&live)||
       !same(&live,&p->display))return 0;
    if(f->route.phase==CE_DISPLAY_REMAPPED&&p->remap!=f->route.entry.remap)return 0;
    return 1;
}
static int profile(CE_NeoFrontend *f,const CE_NeoSessionProof *p,CE_Profile *out)
{
    CE_Geometry geometry;
    int r=f->ops->profile(f->ops->ctx,p,out);
    if(r!=CE_NEO_OK){if(!clean(r))f->fault=1;return 0;}
    return out->width==p->width&&out->height==p->height&&ce_geometry(out,&geometry);
}
static int restore(CE_NeoFrontend *f)
{
    if(f->route.phase==CE_DISPLAY_STOCK)return CE_NEO_OK;
    if(f->route.phase!=CE_DISPLAY_RESTORING&&
       !ce_neo_display_route_restore_begin(&f->route))return CE_NEO_FAILED;
    /* No stock event is permitted until the actual visual adapter certifies
     * full restoration, including on a partially failed installation. */
    if(f->ops->restore(f->ops->ctx)!=CE_NEO_OK||
       !ce_neo_display_route_restore_finish(&f->route)){
        f->fault=1;return CE_NEO_DIRTY;
    }
    return CE_NEO_OK;
}
int ce_neo_frontend_bind(CE_NeoFrontend *f,const CE_NeoFrontendOps *ops,
                         volatile unsigned *owner,volatile unsigned *actions,volatile unsigned *policy)
{
    const CE_NeoBackend *b;
    if(!f||f->ops||f->busy||f->fault||!ops||!ops->read||!ops->install||
       !ops->capture||!ops->restore||!ops->profile||!ops->session||
       !ops->session->commit)return 0;
    b=ops->session->backend;
    if(!b||!b->im||!b->im->get||!b->im->set||!b->im->primitive||
       !b->im->line||!b->text)return 0;
    if(!ce_neo_display_route_bind(&f->route,&f->session,owner,actions,policy))return 0;
    f->ops=ops;return 1;
}
int ce_neo_frontend_enter(CE_NeoFrontend *f,const CE_NeoSessionProof *candidate)
{
    CE_NeoSessionProof live;
    CE_NeoDisplayRouteProof p;
    CE_Profile active;
    int r=CE_NEO_FAILED;
    if(!ready(f)||f->fault||f->session.quarantined||f->session.ui.poisoned||
       f->session.ui.im.dirty||f->session.ui.im.live||f->route.phase!=CE_DISPLAY_STOCK)return r;
    f->busy=1;
    if(ce_rev0_settings_capture(f->ops->read,f->ops->ctx,candidate,&live)&&
       profile(f,&live,&active)&&ce_neo_display_route_prepare(&f->route)){
        int installed=f->ops->install(f->ops->ctx,&live);
        if(installed==CE_NEO_OK&&sample(f,&live,&p)&&ce_neo_display_route_commit(&f->route,&p))
            r=CE_NEO_OK;
        else{
            if(installed!=CE_NEO_OK&&!clean(installed))f->fault=1;
            if(restore(f)!=CE_NEO_OK)f->fault=1;
        }
    }
    f->busy=0;
    return f->fault?CE_NEO_DIRTY:r;
}
int ce_neo_frontend_leave(CE_NeoFrontend *f)
{
    int r;
    if(!ready(f)||f->route.open)return CE_NEO_FAILED;
    f->busy=1;r=restore(f);f->busy=0;return r;
}
int ce_neo_frontend_begin(CE_NeoFrontend *f,unsigned epoch,int fresh,unsigned held)
{
    CE_NeoDisplayRouteProof p;
    int r,q;
    if(!ready(f)||f->route.phase!=CE_DISPLAY_REMAPPED||f->route.open)return 0;
    f->busy=1;q=sample(f,&f->route.entry.display,&p);
    r=ce_neo_display_route_begin(&f->route,q?&p:0,epoch,fresh&&!f->fault,held);
    f->busy=0;return r;
}
int ce_neo_frontend_event(CE_NeoFrontend *f,unsigned object,unsigned index,unsigned value)
{
    CE_NeoDisplayRouteProof p;
    int r,q;
    if(object!=MAIN||!f||!f->ops||f->route.phase==CE_DISPLAY_STOCK)return 0;
    if(!ready(f)||f->fault||!f->route.open||f->route.phase!=CE_DISPLAY_REMAPPED)return 1;
    f->busy=1;q=sample(f,&f->route.entry.display,&p);
    r=ce_neo_display_route_event(&f->route,q?&p:0,object,index,value);
    f->busy=0;return f->fault?1:r;
}
void ce_neo_frontend_end(CE_NeoFrontend *f)
{
    CE_NeoDisplayRouteProof p;
    CE_Profile active;
    int q,a=0;
    if(!ready(f)||!f->route.open)return;
    f->busy=1;q=sample(f,&f->route.entry.display,&p);
    if(q&&f->route.opening)a=profile(f,&p.display,&active);
    if(f->fault)q=0;
    ce_neo_display_route_end(&f->route,q?&p:0,a?&active:0,f->ops->session,f->ops->radar);
    f->busy=0;
}
int ce_neo_frontend_draw(CE_NeoFrontend *f)
{
    CE_NeoDisplayRouteProof p;
    CE_NeoCameraProof cp;
    CE_NeoCameraSample camera;
    int q,c=0,r;
    if(!ready(f)||f->route.open||f->route.phase!=CE_DISPLAY_REMAPPED)return CE_SESSION_IDLE;
    f->busy=1;q=sample(f,&f->route.entry.display,&p);
    if(q&&ce_neo_session_owner(&f->session)){
        cp=(CE_NeoCameraProof){p.display.owner,p.display.top,p.display.resource,
                               p.display.width,p.display.height};
        c=ce_rev0_camera_capture(f->ops->read,f->ops->ctx,&cp,&camera);
    }
    r=ce_neo_display_route_draw(&f->route,q?&p:0,c?&camera:0);
    f->busy=0;return f->fault?CE_SESSION_QUARANTINED:r;
}
