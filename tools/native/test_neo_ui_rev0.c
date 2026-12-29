/* Host-only sequencing and fault injection, with a mock command producer. */
#include "neo_ui_rev0.h"
#include <assert.h>
#include <stdio.h>
static unsigned state[21],original[21],get_count,sets,rects,lines,texts,huds;
static int rect_failure,restore_failure,text_result,hud_result,early_exit;
static CE_NeoUI adapter;
static CE_Config config;
static CE_NeoBackend backend;
static void clean(void){unsigned i;for(i=0;i<21;i++)assert(state[i]==original[i]);}
static int get(unsigned k,unsigned *v){get_count++;*v=state[k];return 1;}
static int set(unsigned k,unsigned v){sets++;if(restore_failure&&k==12&&v==original[k])return 0;state[k]=v;return 1;}
static int rect(unsigned k,const CE_ImVertex *v,unsigned n){assert(k==4&&n==4&&state[12]==1&&v[0].z==.25f);rects++;return !rect_failure;}
static int line(const CE_ImVertex *v,unsigned n,unsigned a,unsigned b){assert(n==2&&a==0&&b==1&&state[12]==1&&v[0].argb==0xfff5d18au);lines++;return 1;}
static int text(void *p,float x,float y,float ux,float uy,unsigned a,int right,const char *s){
    (void)p;(void)x;(void)y;(void)ux;(void)uy;(void)a;(void)right;(void)s;
    clean();texts++;
    assert(ce_neo_ui_draw(&adapter,&backend,&config,640,480,.25f,2)==CE_NEO_FAILED);
    return text_result;
}
static int hud(void *p,const CE_Profile *a,const CE_Geometry *b){(void)p;assert(a&&b);clean();huds++;return hud_result;}
int ce_ui_draw(const CE_Config *c,const CE_UI *u){
    CE_Rect r={5,5,30,20};void *p=u->ctx;
    assert(u->begin(p));
    if(c->page==CE_CALIBRATION)u->hud_sample(p,&c->preview,&c->geometry);
    u->line(p,CE_GUIDE_CIRCLE,0,0,1,1);
    u->fill(p,r,0xb8101722u);
    if(early_exit)return 0;
    u->text(p,5,5,10,10,0xffffffffu,0,"Test");
    u->text(p,5,5,10,10,0xffffffffu,0,"Value");
    u->fill(p,r,0xb8101722u);
    u->end(p);return 1;
}
static CE_ImOps ops={get,set,rect,line};
static void reset(void){unsigned i;adapter=(CE_NeoUI){0};for(i=0;i<21;i++)state[i]=original[i]=100+i;
    get_count=sets=rects=lines=texts=huds=0;rect_failure=restore_failure=early_exit=0;text_result=CE_NEO_OK;hud_result=CE_NEO_ABSENT;
    backend=(CE_NeoBackend){&ops,0,text,hud};config=(CE_Config){0};config.page=CE_CALIBRATION;config.preview.width=640;config.preview.height=480;}
static int draw(void){return ce_neo_ui_draw(&adapter,&backend,&config,640,480,.25f,2);}
int main(void){unsigned n;
    reset();config.page=CE_CLOSED;assert(draw()==CE_NEO_ABSENT&&!get_count);config.page=CE_CALIBRATION;
    assert(ce_neo_ui_draw(&adapter,&backend,&config,1280,720,.25f,2)==CE_NEO_FAILED&&!get_count);
    assert(draw()==CE_NEO_OK&&huds==1&&lines==1&&rects==2&&texts==2&&get_count==14);clean();
    reset();rect_failure=1;assert(draw()==CE_NEO_FAILED&&rects==1&&lines==1&&!texts);clean();
    rect_failure=0;assert(draw()==CE_NEO_OK);clean();
    reset();early_exit=1;assert(draw()==CE_NEO_FAILED&&!texts&&rects==1);clean();
    reset();text_result=CE_NEO_FAILED;assert(draw()==CE_NEO_FAILED&&texts==1&&rects==1);clean();
    reset();hud_result=CE_NEO_FAILED;assert(draw()==CE_NEO_FAILED&&huds==1&&!get_count&&!texts);clean();
    reset();restore_failure=1;assert(draw()==CE_NEO_DIRTY&&adapter.im.dirty&&!texts);n=sets;
    assert(draw()==CE_NEO_DIRTY&&sets==n&&huds==1);
    reset();text_result=CE_NEO_DIRTY;assert(draw()==CE_NEO_DIRTY&&texts==1&&rects==1);n=get_count;
    assert(draw()==CE_NEO_DIRTY&&get_count==n);clean();
    reset();hud_result=CE_NEO_DIRTY;assert(draw()==CE_NEO_DIRTY&&huds==1&&!get_count&&!texts);
    puts("PASS: batched primitives, restored text/HUD boundary, early exit, fault propagation, reentry, dirty quarantine");return 0;
}
