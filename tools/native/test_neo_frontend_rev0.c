/* Full host controller/renderer-command path. All retail memory, native
 * calls, visual qualification, gate words and persistence are simulated. */
#include "neo_frontend_rev0.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define MAIN 0x5a4b68u
#define CAM 0x123400u
#define RASTER 0x567800u
#define RES 0x234500u
static CE_NeoFrontend f;
static CE_NeoDisplayRouteProof live;
static CE_Profile committed;
static volatile unsigned owner,actions,policy;
static unsigned states[32],epoch,installed,installs,restores,native,commits,radar_mode;
static unsigned fills,lines,texts,radar_labels,radar_values,failed_reads;
static int install_result,restore_result,capture_result,commit_result,profile_result;
static float radar_y;
static int read32(void *ctx,unsigned a,unsigned *v)
{
    (void)ctx;
    if(a==failed_reads)return 0;
    switch(a){
    case MAIN:*v=0x2b2690;break;
    case MAIN+4:*v=RES;break;
    case MAIN+0x4c:*v=1;break;
    case MAIN+0x6b0:case MAIN+0x6b4:*v=6;break;
    case 0x2c090c:case RASTER+0xc:*v=live.display.width;break;
    case 0x2c0908:case RASTER+0x10:*v=live.display.height;break;
    case 0x5ac2c0:case 0x5ac2e0:case 0x5ac2e4:case 0x5ac2e8:case 0x5ac2f0:*v=1;break;
    case 0x3c70e8:case 0x5aacd4:*v=CAM;break;
    case CAM+0x60:*v=RASTER;break;
    case 0x5ac2d8:*v=0x3e800000;break;
    case CAM+0x80:*v=0x3f000000;break;
    default:return 0;
    }
    return 1;
}
static int install(void *ctx,const CE_NeoSessionProof *p)
{(void)ctx;assert(policy==2&&p->resource==RES);installs++;installed=1;return install_result;}
static int capture(void *ctx,CE_NeoDisplayRouteProof *p)
{(void)ctx;assert(installed);*p=live;return capture_result;}
static int restore(void *ctx)
{(void)ctx;assert(policy==2&&!owner);restores++;if(restore_result==CE_NEO_OK)installed=0;return restore_result;}
static int profile(void *ctx,const CE_NeoSessionProof *p,CE_Profile *out)
{(void)ctx;assert(p->resource==RES);*out=committed;return profile_result;}
static int get(unsigned id,unsigned *v){assert(id<32);*v=states[id];return 1;}
static int set(unsigned id,unsigned v){assert(id<32);states[id]=v;return 1;}
static void vertices(const CE_ImVertex *v,unsigned n)
{
    unsigned i;
    for(i=0;i<n;i++)assert(v[i].x>=0&&v[i].x<=live.display.width&&
        v[i].y>=0&&v[i].y<=live.display.height&&v[i].z==.25f&&v[i].rhw==2);
}
static int primitive(unsigned type,const CE_ImVertex *v,unsigned n)
{assert(type==4&&n==4);vertices(v,n);fills++;return 1;}
static int line(const CE_ImVertex *v,unsigned n,unsigned a,unsigned b)
{assert(n==2&&a==0&&b==1);vertices(v,n);lines++;return 1;}
static int text(void *ctx,float x,float y,float ux,float uy,unsigned c,int right,const char *s)
{
    unsigned i;(void)ctx;(void)x;(void)ux;(void)uy;(void)c;
    for(i=0;i<32;i++)assert(states[i]==100+i);
    texts++;
    if(!strcmp(s,"Radar Mode")){assert(!right);radar_y=y;radar_labels++;}
    if(!strcmp(s,ce_radar_label(radar_mode))&&f.session.config.page==CE_CONFIG){
        assert(right&&y==radar_y);radar_values++;
    }
    return CE_NEO_OK;
}
static int commit(void *ctx,const CE_NeoSessionProof *p,const CE_Profile *old,
                  const CE_Profile *next,const CE_Geometry *g,const CE_Rect *menu)
{
    (void)ctx;assert(p->resource==RES&&old->scale_x==committed.scale_x);
    assert(g->visible.right>g->visible.left&&menu->right>menu->left);
    commits++;if(commit_result==CE_NEO_OK)committed=*next;return commit_result;
}
static int radar_read(void *ctx,const CE_NeoSessionProof *p,unsigned *out)
{(void)ctx;assert(p->resource==RES);*out=radar_mode;return CE_NEO_OK;}
static int radar_commit(void *ctx,const CE_NeoSessionProof *p,unsigned old,unsigned next)
{(void)ctx;assert(p->resource==RES&&old==radar_mode);radar_mode=next;return CE_NEO_OK;}
static const CE_ImOps im={get,set,primitive,line};
static const CE_NeoBackend backend={&im,0,text,0};
static const CE_NeoSessionOps session={&backend,0,commit};
static const CE_NeoRadarOps radar={0,radar_read,radar_commit};
static const CE_NeoFrontendOps ops={0,read32,&session,&radar,install,capture,restore,profile};
static void reset(CE_VideoMode mode,unsigned w,unsigned h,float aspect)
{
    unsigned i;
    f=(CE_NeoFrontend){0};live=(CE_NeoDisplayRouteProof){{MAIN,MAIN,RES,1,1,w,h,mode,6},7,43};
    owner=actions=policy=epoch=installed=installs=restores=native=commits=radar_mode=0;
    fills=lines=texts=radar_labels=radar_values=failed_reads=0;
    install_result=restore_result=capture_result=commit_result=profile_result=CE_NEO_OK;
    for(i=0;i<32;i++)states[i]=100+i;
    assert(ce_factory_profile(mode,w,h,0,aspect,&committed));
    assert(ce_neo_frontend_bind(&f,&ops,&owner,&actions,&policy));
}
static void enter(void)
{assert(ce_neo_frontend_enter(&f,&live.display)==CE_NEO_OK&&installed&&policy==1);}
static void event(unsigned i)
{
    if(ce_neo_frontend_event(&f,MAIN,i,0x80))return;
    if(owner==MAIN){actions|=1u<<i;return;}native++;
}
static void poll(unsigned i)
{
    assert(ce_neo_frontend_begin(&f,++epoch,1,i<9?1u<<i:0));
    if(i<9)event(i);
    ce_neo_frontend_end(&f);assert(!actions);
}
static void draw(void)
{
    unsigned i;
    assert(ce_neo_frontend_draw(&f)==CE_SESSION_OWNED);
    assert(!f.session.ui.im.live&&!f.session.ui.im.dirty);
    for(i=0;i<32;i++)assert(states[i]==100+i);
}
static void open_config(void)
{
    live.frame=44;poll(4);assert(owner==MAIN&&f.session.config.page==CE_CONFIG);
    assert(f.session.router.phase==CE_NEO_ENTER_RELEASE);
    draw();poll(4);assert(f.session.router.phase==CE_NEO_ENTER_RELEASE);
    assert(ce_neo_frontend_begin(&f,epoch,1,0));ce_neo_frontend_end(&f);
    assert(f.session.router.phase==CE_NEO_ENTER_RELEASE);
    poll(9);assert(f.session.router.phase==CE_NEO_ACTIVE);draw();
}
static void full_case(CE_VideoMode mode,unsigned w,unsigned h,float aspect)
{
    reset(mode,w,h,aspect);enter();poll(3);assert(native==1&&policy==1);
    live.frame=44;poll(3);assert(native==1&&!owner&&policy==2);
    open_config();assert(radar_labels&&radar_labels==radar_values);
    poll(4);assert(f.session.config.page==CE_CALIBRATION);draw();assert(lines&&fills&&texts);
    poll(3);assert(f.session.config.preview.scale_x>1&&committed.scale_x==1&&!commits);draw();
    poll(8);assert(f.session.config.overlay.corner==1);draw();
    poll(6);assert(f.session.config.overlay.hidden);draw();
    poll(6);assert(!f.session.config.overlay.hidden);draw();
    poll(5);assert(f.session.config.page==CE_CONFIG&&committed.scale_x==1&&!commits);draw();
    poll(4);draw();poll(3);draw();poll(0);draw();poll(0);draw();
    assert(f.session.config.row==CE_APPLY&&f.session.config.overlay.first>0);
    commit_result=CE_NEO_FAILED;poll(4);assert(f.session.config.apply_failed&&commits==1&&committed.scale_x==1);draw();
    commit_result=CE_NEO_OK;poll(4);assert(f.session.config.page==CE_CONFIG&&commits==2&&committed.scale_x>1);draw();
    poll(1);draw();poll(3);assert(radar_mode==1);draw();
    poll(5);assert(owner==MAIN&&f.session.router.phase==CE_NEO_EXIT_RELEASE);
    poll(5);assert(owner==MAIN);poll(9);assert(!owner&&live.frame==44);
    assert(ce_neo_frontend_leave(&f)==CE_NEO_OK&&!installed&&!policy&&restores==1);
    assert(!ce_neo_frontend_event(&f,MAIN,4,0x80));
}
static void faults(void)
{
    reset(CE_VIDEO_480P_60,640,480,0);install_result=CE_NEO_FAILED;
    assert(ce_neo_frontend_enter(&f,&live.display)==CE_NEO_FAILED&&!policy&&restores==1&&!installed);
    reset(CE_VIDEO_480P_60,640,480,0);install_result=CE_NEO_FAILED;restore_result=CE_NEO_FAILED;
    assert(ce_neo_frontend_enter(&f,&live.display)==CE_NEO_DIRTY&&policy==2&&f.fault);
    assert(ce_neo_frontend_event(&f,MAIN,4,0x80));
    restore_result=CE_NEO_OK;assert(ce_neo_frontend_leave(&f)==CE_NEO_OK&&!policy);
    assert(ce_neo_frontend_enter(&f,&live.display)!=CE_NEO_OK);
    reset(CE_VIDEO_480P_60,640,480,0);enter();open_config();live.display.generation++;
    assert(ce_neo_frontend_begin(&f,++epoch,1,16));event(4);event(1);ce_neo_frontend_end(&f);
    assert(!owner&&!actions&&!native&&!commits&&policy==2&&f.session.config.page==CE_CLOSED);
    assert(ce_neo_frontend_leave(&f)==CE_NEO_OK&&!policy);
    reset(CE_VIDEO_480P_60,640,480,0);enter();open_config();failed_reads=0x5aacd4;
    assert(ce_neo_frontend_draw(&f)==CE_SESSION_OWNED&&f.session.router.phase==CE_NEO_EXIT_RELEASE);
    poll(9);assert(!owner&&!commits);assert(ce_neo_frontend_leave(&f)==CE_NEO_OK);
    reset(CE_VIDEO_480P_60,640,480,0);enter();live.frame=44;profile_result=CE_NEO_FAILED;
    poll(4);assert(f.route.waiting&&owner==MAIN&&!ce_neo_session_owner(&f.session));poll(9);assert(!owner);
    assert(ce_neo_frontend_leave(&f)==CE_NEO_OK);
    reset(CE_VIDEO_480P_60,640,480,0);failed_reads=0x2c090c;
    assert(ce_neo_frontend_enter(&f,&live.display)==CE_NEO_FAILED&&!installs&&!policy);
}
int main(void)
{
    full_case(CE_VIDEO_480I_60,640,480,4.0f/3);
    full_case(CE_VIDEO_480P_60,720,480,16.0f/9);
    full_case(CE_VIDEO_576I_50,720,576,4.0f/3);
    full_case(CE_VIDEO_720P_60,1280,720,21.0f/9);
    full_case(CE_VIDEO_1080I_60,1920,1080,32.0f/9);
    faults();puts("PASS: five presentations, real controller/renderer commands, apply/cancel, radar, release and fault paths");return 0;
}
