#include "neo_session_rev0.h"
#define MAIN 0x5a4b68u
static int valid(const CE_NeoSessionProof *p)
{
    return p&&p->owner==MAIN&&p->top==MAIN&&p->resource&&
        p->generation&&p->layout&&p->width&&p->height&&p->page==CE_NEO_DISPLAY_PAGE&&
        p->mode>=CE_VIDEO_480I_60&&p->mode<=CE_VIDEO_1080I_60;
}
static int same(const CE_NeoSessionProof *a,const CE_NeoSessionProof *b)
{
    return valid(b)&&a->owner==b->owner&&a->resource==b->resource&&
        a->generation==b->generation&&a->layout==b->layout&&
        a->width==b->width&&a->height==b->height&&a->mode==b->mode;
}
unsigned ce_neo_session_owner(const CE_NeoSession *s)
{return s&&s->router.phase!=CE_NEO_FREE?s->proof.owner:0;}
void ce_neo_session_abort(CE_NeoSession *s)
{
    if(!s||s->busy)return;
    ce_config_abort(&s->config);
    ce_neo_abort(&s->router);
    s->drawn=s->seen_epoch=0;s->radar=0;
}
static int state(const CE_NeoSession *s)
{
    if(s->quarantined)return CE_SESSION_QUARANTINED;
    return ce_neo_session_owner(s)?CE_SESSION_OWNED:CE_SESSION_IDLE;
}
static int leave(CE_NeoSession *s,int dirty)
{
    s->drawn=0;
    ce_config_abort(&s->config);
    /* An input edge must not fall through to the parent during handoff.
     * Even if entry release was not reached, wait for a fresh neutral sample.
     * Actual native owner loss instead takes the immediate abort path. */
    s->router.phase=CE_NEO_EXIT_RELEASE;s->radar=0;
    if(dirty)s->quarantined=1;
    return state(s);
}
int ce_neo_session_open_radar(CE_NeoSession *s,const CE_NeoSessionProof *p,
                        const CE_Profile *active,const CE_NeoSessionOps *ops,const CE_NeoRadarOps *radar)
{
    unsigned mode=~0u;
    int read_result;
    if(!s||s->busy||s->quarantined||s->ui.poisoned||s->ui.im.dirty||
       s->ui.im.live||s->ui.busy||s->router.phase!=CE_NEO_FREE||
       !valid(p)||!active||active->width!=p->width||active->height!=p->height||
       !ops||!ops->commit||!ops->backend||!ops->backend->im||!ops->backend->text)
        return 0;
    if(!ce_config_open(&s->config,p->mode,active))return 0;
    if(!ce_neo_begin(&s->router)){ce_config_abort(&s->config);return 0;}
    s->proof=*p;s->ops=ops;s->drawn=s->seen_epoch=0;s->radar=0;
    if(radar&&radar->read&&radar->commit){
        s->busy=1;
        read_result=radar->read(radar->ctx,&s->proof,&mode);
        s->busy=0;
        if(read_result==CE_NEO_OK&&ce_config_enable_radar(&s->config,mode))s->radar=radar;
        else if(read_result!=CE_NEO_OK&&read_result!=CE_NEO_FAILED&&read_result!=CE_NEO_ABSENT){
            ce_neo_session_abort(s);s->quarantined=1;return 0;
        }
    }
    return 1;
}
int ce_neo_session_open(CE_NeoSession *s,const CE_NeoSessionProof *p,
                        const CE_Profile *active,const CE_NeoSessionOps *ops)
{return ce_neo_session_open_radar(s,p,active,ops,0);}
int ce_neo_session_sync(CE_NeoSession *s,const CE_NeoSessionProof *p)
{
    if(!s||s->busy)return CE_SESSION_IDLE;
    if(ce_neo_session_owner(s)&&!same(&s->proof,p)){
        ce_neo_session_abort(s);
        return s->quarantined?CE_SESSION_QUARANTINED:CE_SESSION_RELEASED;
    }
    return state(s);
}
int ce_neo_session_poll(CE_NeoSession *s,const CE_NeoSessionProof *p,
                        unsigned epoch,unsigned captured,unsigned held,int fresh)
{
    CE_Input input;
    CE_Result action;
    CE_NeoResult event;
    int r;
    if(!s||s->busy)return CE_SESSION_IDLE;
    r=ce_neo_session_sync(s,p);
    if(!ce_neo_session_owner(s))return r;
    if(!fresh||(s->seen_epoch&&s->epoch==epoch))return state(s);
    s->seen_epoch=1;s->epoch=epoch;
    if(s->router.phase==CE_NEO_ACTIVE&&(!s->drawn||s->quarantined))
        return state(s);
    event=ce_neo_poll(&s->router,captured,held,1,&input);
    if(event==CE_NEO_RELEASE_OWNER)
        return s->quarantined?CE_SESSION_QUARANTINED:CE_SESSION_RELEASED;
    if(event!=CE_NEO_ACTION)return state(s);
    s->drawn=0; /* new input requires a successfully rendered current page */
    action=ce_config_step(&s->config,input);
    if(action==CE_EXIT)return leave(s,0);
    if(action==CE_RADAR_REQUEST){
        if(!s->radar||!s->radar->commit)return leave(s,1);
        s->busy=1;
        r=s->radar->commit(s->radar->ctx,&s->proof,s->config.radar_mode,s->config.radar_next);
        s->busy=0;
        if(r!=CE_NEO_OK&&r!=CE_NEO_FAILED)return leave(s,1);
        if(!ce_config_radar_ack(&s->config,r==CE_NEO_OK))return leave(s,1);
    }
    if(action==CE_APPLY_REQUEST){
        s->busy=1;
        r=s->ops->commit(s->ops->ctx,&s->proof,&s->config.entry,
                         &s->config.preview,&s->config.geometry,&s->config.menu);
        s->busy=0;
        if(r!=CE_NEO_OK&&r!=CE_NEO_FAILED)return leave(s,1);
        if(!ce_config_ack(&s->config,r==CE_NEO_OK))return leave(s,1);
    }
    /* Preview and Restore only alter editor-owned geometry. Ordinary
     * gameplay/render caches are untouched until the commit succeeds. */
    return state(s);
}
int ce_neo_session_draw(CE_NeoSession *s,const CE_NeoSessionProof *p,
                        const CE_NeoCameraSample *cam)
{
    int r;
    if(!s||s->busy)return CE_SESSION_IDLE;
    r=ce_neo_session_sync(s,p);
    if(r!=CE_SESSION_OWNED||s->router.phase==CE_NEO_EXIT_RELEASE)return r;
    s->drawn=0;
    if(!cam||cam->width!=p->width||cam->height!=p->height)return leave(s,0);
    s->busy=1;
    r=ce_neo_ui_draw(&s->ui,s->ops->backend,&s->config,cam->width,cam->height,
                     cam->z,cam->rhw);
    s->busy=0;
    if(r!=CE_NEO_OK)return leave(s,r==CE_NEO_DIRTY||s->ui.poisoned||
                                  s->ui.im.dirty||s->ui.im.live);
    s->drawn=1;return CE_SESSION_OWNED;
}
