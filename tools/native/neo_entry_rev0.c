#include "neo_entry_rev0.h"
#define MAIN 0x5a4b68u
#define DOWN 2u
#define UP 1u
#define SELECT 16u
#define BACK 32u
static int live(const CE_NeoEntryProof *p)
{
    return p&&p->display.owner==MAIN&&p->display.top==MAIN&&p->display.resource&&
        p->display.generation&&p->display.layout&&p->display.width&&p->display.width<=1920&&
        p->display.height&&p->display.height<=1080&&p->display.page==CE_NEO_DISPLAY_PAGE&&
        p->display.mode>=CE_VIDEO_480I_60&&p->display.mode<=CE_VIDEO_1080I_60&&
        p->focus&&p->terminal<=1;
}
static int same(const CE_NeoEntryProof *a,const CE_NeoEntryProof *b)
{
    return live(b)&&a->display.resource==b->display.resource&&
        a->display.generation==b->display.generation&&a->display.layout==b->display.layout&&
        a->display.width==b->display.width&&a->display.height==b->display.height&&
        a->display.mode==b->display.mode&&a->focus==b->focus&&a->terminal==b->terminal;
}
static int fit(const CE_NeoEntryProof *p)
{
    return live(p)&&p->row.left>=0&&p->row.top>=0&&
        p->row.right<=p->display.width&&p->row.bottom<=p->display.height&&
        p->font_x>0&&p->font_y>0&&
        p->row.right-p->row.left>=15*p->font_x&&p->row.bottom-p->row.top>=1.5f*p->font_y;
}
static int same_row(const CE_NeoEntryProof *a,const CE_NeoEntryProof *b)
{
    return same(a,b)&&fit(b)&&a->row.left==b->row.left&&a->row.top==b->row.top&&
        a->row.right==b->row.right&&a->row.bottom==b->row.bottom&&
        a->font_x==b->font_x&&a->font_y==b->font_y;
}
static int busy(const CE_NeoEntry *e)
{return e->session.busy||e->session.ui.busy;}
unsigned ce_neo_entry_owner(const CE_NeoEntry *e)
{
    if(!e||e->phase==CE_ENTRY_NATIVE)return 0;
    if(e->phase==CE_ENTRY_SESSION)return ce_neo_session_owner(&e->session);
    return MAIN;
}
void ce_neo_entry_sync(CE_NeoEntry *e,const CE_NeoEntryProof *p)
{
    if(!e||busy(e))return;
    if(e->phase!=CE_ENTRY_NATIVE&&!same(&e->proof,p)){
        ce_neo_session_abort(&e->session);e->phase=CE_ENTRY_NATIVE;e->drawn=0;
    }else if(e->phase==CE_ENTRY_SESSION){
        ce_neo_session_sync(&e->session,&p->display);
        if(!ce_neo_session_owner(&e->session)){e->phase=CE_ENTRY_NATIVE;e->drawn=0;}
    }else if(!same_row(&e->proof,p)){
        e->drawn=0;
        if(e->phase!=CE_ENTRY_NATIVE&&!fit(p))e->phase=CE_ENTRY_EXIT_RELEASE;
    }
}
static int row_draw(CE_NeoUI *u,const CE_NeoEntryProof *p,
                    const CE_NeoCameraSample *c,const CE_NeoBackend *b,int selected)
{
    int r=CE_NEO_FAILED;
    if(u->poisoned||u->im.dirty||u->im.live)return CE_NEO_DIRTY;
    if(!fit(p)||!c||c->width!=p->display.width||c->height!=p->display.height||
       !(c->z>=0&&c->z<=1&&c->rhw>=0.000001f&&c->rhw<=1000000)||!b||!b->im||!b->text)
        return r;
    u->busy=1;
    if(selected){
        if(!ce_im_begin(&u->im,b->im,(float)c->width,(float)c->height,c->z,c->rhw))goto out;
        r=ce_im_rect(&u->im,p->row.left,p->row.top,p->row.right,p->row.bottom,0xe0733d61u)?CE_NEO_OK:CE_NEO_FAILED;
        if(!ce_im_end(&u->im)||r!=CE_NEO_OK)goto out;
    }
    r=b->text(b->ctx,p->row.left+.5f*p->font_x,p->row.bottom-.35f*p->font_y,
              p->font_x,p->font_y,selected?0xffffffffu:0xffdbe4edu,0,ce_settings_extension_label());
out:
    u->busy=0;
    if(u->im.dirty||u->im.live||(r!=CE_NEO_OK&&r!=CE_NEO_FAILED&&r!=CE_NEO_ABSENT)){
        u->poisoned=1;return CE_NEO_DIRTY;
    }
    return r==CE_NEO_OK?CE_NEO_OK:CE_NEO_FAILED;
}
int ce_neo_entry_draw(CE_NeoEntry *e,const CE_NeoEntryProof *p,
                      const CE_NeoCameraSample *c,const CE_NeoBackend *b)
{
    int r;
    if(!e||busy(e))return CE_NEO_FAILED;
    ce_neo_entry_sync(e,p);
    if(e->session.quarantined)return CE_NEO_DIRTY;
    if(e->phase==CE_ENTRY_SESSION){
        r=ce_neo_session_draw(&e->session,&p->display,c);
        return r==CE_SESSION_QUARANTINED?CE_NEO_DIRTY:
            r==CE_SESSION_OWNED&&e->session.drawn?CE_NEO_OK:CE_NEO_FAILED;
    }
    e->drawn=0;
    if(!live(p)||e->phase==CE_ENTRY_EXIT_RELEASE)return CE_NEO_ABSENT;
    r=row_draw(&e->session.ui,p,c,b,e->phase!=CE_ENTRY_NATIVE);
    if(r==CE_NEO_OK){e->proof=*p;e->backend=b;e->drawn=1;}
    else{
        if(r==CE_NEO_DIRTY)e->session.quarantined=1;
        if(e->phase!=CE_ENTRY_NATIVE)e->phase=CE_ENTRY_EXIT_RELEASE;
    }
    return r;
}
int ce_neo_entry_take_down(CE_NeoEntry *e,const CE_NeoEntryProof *p,
                           unsigned epoch,unsigned captured,unsigned held,int fresh)
{
    if(!e||busy(e)||e->phase!=CE_ENTRY_NATIVE||e->session.quarantined||
       !e->drawn||!fresh||(e->seen_epoch&&e->epoch==epoch)||captured!=DOWN||held!=DOWN||
       !same_row(&e->proof,p)||!p->terminal)return 0;
    e->phase=CE_ENTRY_ENTER_RELEASE;e->drawn=0;e->seen_epoch=1;e->epoch=epoch;
    return 1;
}
void ce_neo_entry_poll(CE_NeoEntry *e,const CE_NeoEntryProof *p,unsigned epoch,
                       unsigned captured,unsigned held,int fresh,
                       const CE_Profile *active,const CE_NeoSessionOps *ops)
{
    if(!e||busy(e))return;
    ce_neo_entry_sync(e,p);
    if(!ce_neo_entry_owner(e)||!fresh||(e->seen_epoch&&e->epoch==epoch)||
       (captured&~0x1ffu)||(held&~0x3ffu))return;
    e->seen_epoch=1;e->epoch=epoch;
    if(e->phase==CE_ENTRY_SESSION){
        ce_neo_session_poll(&e->session,&p->display,epoch,captured,held,1);
        if(!ce_neo_session_owner(&e->session)){
            e->phase=e->session.quarantined?CE_ENTRY_NATIVE:CE_ENTRY_FOCUSED;e->drawn=0;
        }
    }else if(e->phase==CE_ENTRY_ENTER_RELEASE||e->phase==CE_ENTRY_EXIT_RELEASE){
        if(!captured&&!held)e->phase=e->phase==CE_ENTRY_ENTER_RELEASE?CE_ENTRY_FOCUSED:CE_ENTRY_NATIVE;
    }else if(e->phase==CE_ENTRY_FOCUSED){
        if(captured&(UP|BACK)){e->phase=CE_ENTRY_EXIT_RELEASE;e->drawn=0;}
        else if(captured==SELECT&&held==SELECT&&e->drawn&&same_row(&e->proof,p)&&
                ops&&ops->backend==e->backend&&ce_neo_session_open(&e->session,&p->display,active,ops)){
            e->phase=CE_ENTRY_SESSION;e->drawn=0;
        }
    }
}
