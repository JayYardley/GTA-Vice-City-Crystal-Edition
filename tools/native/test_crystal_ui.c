/* Host-only renderer-command unit test with mocked controller and graphics
 * adapter. This deliberately does not execute the Xbox renderer. */
#include "crystal_ui.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
const char *ce_config_title(const CE_Config *c){return c->page==CE_CONFIG?"Crystal Config":"Screen Calibration";}
const char *ce_config_label(const CE_Config *c,unsigned r){static const char *a[]={"Horizontal scale","Vertical scale","Horizontal position","Vertical position","HUD horizontal margin","HUD vertical margin","Lock aspect ratio","Display aspect ratio","Reset to defaults","Apply","Cancel"};if(c->page==CE_CONFIG){switch(ce_config_root_action(c,r)){case CE_ROOT_CALIBRATION:return "Screen Calibration";case CE_ROOT_RADAR:return "Radar Mode";case CE_ROOT_BACK:return "Back";default:return 0;}}return a[r];}
void ce_config_guides(const CE_Config *c,CE_Line line,void *ctx){(void)c;line(ctx,CE_GUIDE_CIRCLE,0,0,1,1);}
typedef struct {int begin,end,fill,text,line,highlight,hud,missing,adjust,good_value,deny,radar,radar_error;} Mock;
static int begin(void *p){Mock *m=p;m->begin++;return !m->deny;}
static void end(void *p){((Mock*)p)->end++;}
static void fill(void *p,CE_Rect r,unsigned color){Mock *m=p;assert(r.right>r.left&&r.bottom>r.top);m->fill++;if(color==0xe0733d61u)m->highlight++;}
static void text(void *p,float x,float y,float ux,float uy,unsigned argb,int align,const char *s){Mock *m=p;(void)x;(void)y;(void)argb;assert(ux>0&&uy>0&&s);m->text++;if(!strcmp(s,"HUD assets unavailable"))m->missing++;if(!strcmp(s,"Scroll / adjust"))m->adjust++;if(align&&!strcmp(s,"110.0%"))m->good_value++;if(align&&!strcmp(s,"Blips Only"))m->radar++;if(!strcmp(s,"Radar change failed"))m->radar_error++;}
static void line(void *p,CE_Guide k,float x,float y,float X,float Y){(void)k;(void)x;(void)y;(void)X;(void)Y;((Mock*)p)->line++;}
static int hud(void *p,const CE_Profile *a,const CE_Geometry *b){assert(a&&b);((Mock*)p)->hud++;return 1;}
int main(void){CE_Config c={0};Mock m={0};CE_UI ui={&m,begin,end,fill,text,line,hud};c.mode=CE_VIDEO_720P_60;c.overlay.panel=(CE_Rect){0,0,351,211.5};c.overlay.unit_x=c.overlay.unit_y=1.5;c.preview.scale_x=1.1;c.preview.scale_y=1.0;
assert(!ce_ui_draw(&c,&ui));c.page=CE_CONFIG;assert(ce_ui_draw(&c,&ui)&&m.begin==1&&m.end==1&&m.highlight==1&&m.hud==0&&m.text==3);
m=(Mock){0};c.row=CE_ROOT_ROWS;assert(!ce_ui_draw(&c,&ui)&&!m.begin);
m=(Mock){0};c.row=1;c.overlay.first=99;
assert(ce_ui_draw(&c,&ui)&&m.highlight==1&&m.text==3);
m=(Mock){0};c.radar_available=1;c.radar_mode=CE_RADAR_BLIPS_ONLY;c.radar_failed=1;
assert(ce_ui_draw(&c,&ui)&&m.highlight==1&&m.radar==1&&m.radar_error==1&&m.text==6);
c.radar_available=c.radar_failed=0;
m=(Mock){0};c.row=0;c.overlay.first=0;c.page=CE_CALIBRATION;assert(ce_ui_draw(&c,&ui)&&m.begin==1&&m.end==1&&m.highlight==1&&m.hud==1&&m.adjust==1&&m.line==1&&m.good_value==1);
m=(Mock){0};c.overlay.first=6;c.row=10;assert(ce_ui_draw(&c,&ui)&&m.highlight==1&&m.hud==1&&m.adjust==1);
m=(Mock){0};c.overlay.hidden=1;assert(ce_ui_draw(&c,&ui)&&m.hud==1&&m.line==1&&m.fill==0&&m.text==0&&m.end==1);
m=(Mock){0};c.overlay.hidden=0;ui.hud_sample=0;assert(ce_ui_draw(&c,&ui)&&m.missing==1&&m.adjust==0);
m=(Mock){0};m.deny=1;assert(!ce_ui_draw(&c,&ui)&&m.begin==1&&m.end==0&&m.fill==0);
puts("PASS: closed/config/calibration/scroll/hidden/missing-art/backend failure");return 0;}
