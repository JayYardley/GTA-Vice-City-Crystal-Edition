#include "neo_session_rev0.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned states[32], commits, epoch;
static int text_result=CE_NEO_OK, save_result=CE_NEO_OK;
static CE_Profile applied;
static CE_NeoSession s;
static CE_NeoSessionProof p={0x5a4b68,0x5a4b68,0x1234,1,1,1280,720,CE_VIDEO_720P_60,CE_NEO_DISPLAY_PAGE};
static CE_NeoCameraSample cam={1280,720,0,1};
static int get(unsigned i,unsigned *v){assert(i<32);*v=states[i];return 1;}
static int set(unsigned i,unsigned v){assert(i<32);states[i]=v;return 1;}
static int prim(unsigned k,const CE_ImVertex *v,unsigned n)
{(void)k;(void)v;(void)n;return 1;}
static int line(const CE_ImVertex *v,unsigned n,unsigned a,unsigned b)
{(void)v;(void)n;(void)a;(void)b;return 1;}
static int text(void *c,float x,float y,float ux,float uy,unsigned color,int right,const char *str)
{(void)c;(void)x;(void)y;(void)ux;(void)uy;(void)color;(void)right;(void)str;return text_result;}
static int commit(void *ctx,const CE_NeoSessionProof *proof,const CE_Profile *old,
                  const CE_Profile *next,const CE_Geometry *g,const CE_Rect *menu)
{
    (void)ctx;(void)g;(void)menu;
    assert(proof->layout==1&&old->scale_x==applied.scale_x);
    assert(s.busy);commits++;
    if(save_result==CE_NEO_OK)applied=*next;
    return save_result;
}
static const CE_ImOps im={get,set,prim,line};
static const CE_NeoBackend backend={&im,0,text,0};
static const CE_NeoSessionOps ops={&backend,0,commit};
static unsigned preference=CE_RADAR_BLIPS_ONLY,radar_writes,master_hud;
static int radar_read_result=CE_NEO_OK,radar_save_result=CE_NEO_OK;
static int read_radar(void *ctx,const CE_NeoSessionProof *proof,unsigned *out)
{(void)ctx;assert(s.busy&&proof->layout==1);*out=preference;return radar_read_result;}
static int commit_radar(void *ctx,const CE_NeoSessionProof *proof,unsigned old,unsigned next)
{(void)ctx;assert(s.busy&&proof->layout==1&&old==preference&&ce_radar_valid(next)&&!master_hud);
 radar_writes++;if(radar_save_result==CE_NEO_OK)preference=next;return radar_save_result;}
static const CE_NeoRadarOps radar_ops={0,read_radar,commit_radar};
static void render(void){assert(ce_neo_session_draw(&s,&p,&cam)==CE_SESSION_OWNED);}
static int poll(unsigned captured,unsigned held)
{return ce_neo_session_poll(&s,&p,++epoch,captured,held,1);}
static void key(unsigned bit){render();assert(poll(bit,bit)==CE_SESSION_OWNED);}
static void enter(void){assert(ce_neo_session_open(&s,&p,&applied,&ops));render();
    assert(poll(16,16)==CE_SESSION_OWNED&&s.config.page==CE_CONFIG);
    assert(poll(0,0)==CE_SESSION_OWNED&&s.router.phase==CE_NEO_ACTIVE);
    key(16);assert(s.config.page==CE_CALIBRATION);}
int main(void)
{
    unsigned i;
    assert(ce_factory_profile(p.mode,p.width,p.height,0,0,&applied));
    /* Optional row reads the existing preference and commits independently
     * of the master HUD flag. Neither rejection nor cancel resets it. */
    assert(ce_neo_session_open_radar(&s,&p,&applied,&ops,&radar_ops));
    render();assert(poll(0,0)==CE_SESSION_OWNED);
    key(2);assert(ce_config_root_action(&s.config,s.config.row)==CE_ROOT_RADAR);
    radar_save_result=CE_NEO_FAILED;key(8);assert(radar_writes==1&&preference==CE_RADAR_BLIPS_ONLY&&s.config.radar_failed);
    radar_save_result=CE_NEO_OK;key(8);assert(radar_writes==2&&preference==CE_RADAR_OFF&&!s.config.radar_failed);
    key(32);assert(poll(0,0)==CE_SESSION_RELEASED);
    radar_read_result=CE_NEO_FAILED;
    assert(ce_neo_session_open_radar(&s,&p,&applied,&ops,&radar_ops)&&ce_config_row_count(&s.config)==2);
    ce_neo_session_abort(&s);radar_read_result=CE_NEO_OK;
    enter();
    key(8);assert(s.config.preview.scale_x>1&&applied.scale_x==1);
    /* Same epoch and actions before another render cannot repeat. */
    assert(ce_neo_session_poll(&s,&p,epoch,8,8,1)==CE_SESSION_OWNED);
    assert(poll(8,8)==CE_SESSION_OWNED&&s.config.preview.scale_x<1.015f);
    key(32);assert(s.config.page==CE_CONFIG&&s.config.preview.scale_x==1);
    key(16);key(8);for(i=0;i<CE_APPLY;i++)key(2);
    save_result=CE_NEO_FAILED;key(16);
    assert(commits==1&&s.config.page==CE_CALIBRATION&&!s.config.pending&&
           s.config.apply_failed&&applied.scale_x==1);
    save_result=CE_NEO_OK;key(16);
    assert(commits==2&&s.config.page==CE_CONFIG&&applied.scale_x>1);
    key(32);assert(s.router.phase==CE_NEO_EXIT_RELEASE&&ce_neo_session_owner(&s));
    assert(ce_neo_session_poll(&s,&p,++epoch,0,0,0)==CE_SESSION_OWNED);
    assert(poll(0,0x200)==CE_SESSION_OWNED);
    assert(poll(0,0)==CE_SESSION_RELEASED&&!ce_neo_session_owner(&s));
    enter();key(8);p.generation++;
    assert(ce_neo_session_sync(&s,&p)==CE_SESSION_RELEASED&&
           !ce_neo_session_owner(&s)&&commits==2);
    enter();text_result=CE_NEO_FAILED;
    assert(ce_neo_session_draw(&s,&p,&cam)==CE_SESSION_OWNED);
    assert(s.router.phase==CE_NEO_EXIT_RELEASE&&s.config.page==CE_CLOSED);
    assert(poll(0,0)==CE_SESSION_RELEASED);text_result=CE_NEO_OK;
    enter();text_result=CE_NEO_DIRTY;
    assert(ce_neo_session_draw(&s,&p,&cam)==CE_SESSION_QUARANTINED);
    assert(poll(0,0)==CE_SESSION_QUARANTINED&&!ce_neo_session_owner(&s));
    ce_neo_session_abort(&s);
    assert(!ce_neo_session_open(&s,&p,&applied,&ops));
    puts("PASS: native session sequencing and failure handoff (mock backend)");
    return 0;
}
