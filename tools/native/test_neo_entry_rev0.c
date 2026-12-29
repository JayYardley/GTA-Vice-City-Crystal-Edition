/* Host fixture: real entry/primitive source, mocked session and retail draw. */
#include "neo_entry_rev0.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static CE_NeoEntry e;
static CE_NeoEntryProof p;
static CE_NeoCameraSample cam;
static CE_Profile profile;
static unsigned state[32],texts,rects,opens,polls,epoch;
static int text_result,fail_restore,fail_open;
static int get(unsigned k,unsigned *v){*v=state[k];return 1;}
static int set(unsigned k,unsigned v){if(fail_restore&&k==12&&v==112)return 0;state[k]=v;return 1;}
static int prim(unsigned k,const CE_ImVertex *v,unsigned n)
{assert(k==4&&n==4&&v[0].argb==0xe0733d61u&&state[12]==1);rects++;return 1;}
static int line(const CE_ImVertex *v,unsigned n,unsigned a,unsigned b)
{(void)v;(void)n;(void)a;(void)b;return 1;}
static int text(void *ctx,float x,float y,float ux,float uy,unsigned color,int right,const char *s)
{
    unsigned i;(void)ctx;(void)x;(void)y;(void)ux;(void)uy;(void)color;(void)right;
    assert(!strcmp(s,"Crystal Config"));for(i=0;i<32;i++)assert(state[i]==100+i);
    assert(ce_neo_entry_draw(&e,&p,&cam,0)==CE_NEO_FAILED);texts++;return text_result;
}
static const CE_ImOps im={get,set,prim,line};
static const CE_NeoBackend backend={&im,0,text,0};
static const CE_NeoSessionOps ops={&backend,0,0};
const char *ce_settings_extension_label(void){return "Crystal Config";}
unsigned ce_neo_session_owner(const CE_NeoSession *s){return s->router.phase==CE_NEO_FREE?0:0x5a4b68u;}
void ce_neo_session_abort(CE_NeoSession *s){s->router.phase=CE_NEO_FREE;}
int ce_neo_session_sync(CE_NeoSession *s,const CE_NeoSessionProof *q)
{(void)q;return ce_neo_session_owner(s)?CE_SESSION_OWNED:CE_SESSION_IDLE;}
int ce_neo_session_open(CE_NeoSession *s,const CE_NeoSessionProof *q,const CE_Profile *a,const CE_NeoSessionOps *o)
{assert(q&&a==&profile&&o==&ops);if(fail_open)return 0;opens++;s->router.phase=CE_NEO_ENTER_RELEASE;return 1;}
int ce_neo_session_draw(CE_NeoSession *s,const CE_NeoSessionProof *q,const CE_NeoCameraSample *c)
{assert(q&&c);s->drawn=1;return CE_SESSION_OWNED;}
int ce_neo_session_poll(CE_NeoSession *s,const CE_NeoSessionProof *q,unsigned ep,unsigned a,unsigned h,int fresh)
{(void)ep;assert(q&&fresh);polls++;if(s->router.phase==CE_NEO_ENTER_RELEASE&&!a&&!h)s->router.phase=CE_NEO_ACTIVE;
 if(s->router.phase==CE_NEO_ACTIVE&&a==32)s->router.phase=CE_NEO_EXIT_RELEASE;
 if(s->router.phase==CE_NEO_EXIT_RELEASE&&!a&&!h){s->router.phase=CE_NEO_FREE;return CE_SESSION_RELEASED;}
 return CE_SESSION_OWNED;}
static void reset(void)
{
    unsigned i;e=(CE_NeoEntry){0};p=(CE_NeoEntryProof){{0x5a4b68,0x5a4b68,1,1,1,640,480,CE_VIDEO_480P_60,6},7,1,{100,350,330,375},10,11};
    cam=(CE_NeoCameraSample){640,480,.25f,1};
    for(i=0;i<32;i++)state[i]=100+i;
    texts=rects=opens=polls=epoch=0;text_result=CE_NEO_OK;fail_restore=fail_open=0;
}
static int draw(void){return ce_neo_entry_draw(&e,&p,&cam,&backend);}
static int take(void){return ce_neo_entry_take_down(&e,&p,++epoch,2,2,1);}
static void poll(unsigned a,unsigned h,int fresh){ce_neo_entry_poll(&e,&p,++epoch,a,h,fresh,&profile,&ops);}
static void focus(void){assert(draw()==CE_NEO_OK&&take()&&ce_neo_entry_owner(&e));
    poll(0,0,1);assert(e.phase==CE_ENTRY_FOCUSED);assert(draw()==CE_NEO_OK);}
int main(void)
{
    reset();assert(!take()&&!ce_neo_entry_owner(&e));
    p.terminal=0;assert(draw()==CE_NEO_OK&&!take()&&!rects);
    p.terminal=1;assert(!take());assert(draw()==CE_NEO_OK);
    assert(!ce_neo_entry_take_down(&e,&p,++epoch,2,2,0));
    assert(!ce_neo_entry_take_down(&e,&p,++epoch,2,18,1));
    assert(take()&&e.phase==CE_ENTRY_ENTER_RELEASE);
    poll(16,16,1);poll(0,0,0);assert(!opens&&e.phase==CE_ENTRY_ENTER_RELEASE);
    poll(0,0x200,1);assert(e.phase==CE_ENTRY_ENTER_RELEASE);poll(0,0,1);
    poll(16,16,1);assert(!opens);assert(draw()==CE_NEO_OK&&rects==1);
    ce_neo_entry_poll(&e,&p,epoch,16,16,1,&profile,&ops);assert(!opens);
    fail_open=1;poll(16,16,1);assert(!opens&&e.phase==CE_ENTRY_FOCUSED);fail_open=0;
    poll(16,16,1);assert(opens==1&&e.phase==CE_ENTRY_SESSION&&ce_neo_entry_owner(&e));
    assert(draw()==CE_NEO_OK);poll(0,0,1);poll(32,32,1);poll(0,0,1);
    assert(polls==3&&e.phase==CE_ENTRY_FOCUSED&&ce_neo_entry_owner(&e));
    poll(16,16,1);assert(opens==1);assert(draw()==CE_NEO_OK);poll(1,1,1);
    assert(e.phase==CE_ENTRY_EXIT_RELEASE&&ce_neo_entry_owner(&e));poll(0,0,0);poll(0,1,1);
    assert(ce_neo_entry_owner(&e));poll(0,0,1);assert(!ce_neo_entry_owner(&e));
    reset();focus();p.focus++;ce_neo_entry_sync(&e,&p);assert(!ce_neo_entry_owner(&e));
    reset();focus();p.row.right=p.row.left;ce_neo_entry_sync(&e,&p);assert(e.phase==CE_ENTRY_EXIT_RELEASE);poll(0,0,1);assert(!ce_neo_entry_owner(&e));
    reset();focus();text_result=CE_NEO_FAILED;assert(draw()==CE_NEO_FAILED&&e.phase==CE_ENTRY_EXIT_RELEASE);poll(0,0,1);assert(!ce_neo_entry_owner(&e));
    reset();focus();fail_restore=1;assert(draw()==CE_NEO_DIRTY&&e.session.quarantined);poll(0,0,1);assert(!ce_neo_entry_owner(&e)&&!take()&&draw()==CE_NEO_DIRTY);
    reset();focus();poll(16,16,1);p.display.generation++;ce_neo_entry_sync(&e,&p);assert(!ce_neo_entry_owner(&e)&&!ce_neo_session_owner(&e.session));
    puts("PASS: independent Crystal row, selection proof, release barriers, session return, fault quarantine");return 0;
}
