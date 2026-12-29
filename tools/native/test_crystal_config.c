#include "crystal_config.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
static int eq(float a,float b){return fabsf(a-b)<.002f;}
static void row(CE_Config *c,unsigned r){while(c->row!=r)ce_config_step(c,CE_DOWN);}
typedef struct {unsigned n, circles, corners;float w,h,xlo,xhi,ylo,yhi;} Lines;
static void line(void *ctx,CE_Guide k,float x,float y,float X,float Y){
    Lines *l=ctx;
    assert(x>=0&&X>=0&&y>=0&&Y>=0&&x<=l->w-1&&X<=l->w-1&&y<=l->h-1&&Y<=l->h-1);
    l->n++;if(k==CE_GUIDE_CORNERS)l->corners++;
    if(k==CE_GUIDE_CIRCLE){l->circles++;if(x<l->xlo)l->xlo=x;if(X<l->xlo)l->xlo=X;if(x>l->xhi)l->xhi=x;if(X>l->xhi)l->xhi=X;if(y<l->ylo)l->ylo=y;if(Y<l->ylo)l->ylo=Y;if(y>l->yhi)l->yhi=y;if(Y>l->yhi)l->yhi=Y;}
}
static void overlay_inside(const CE_Config *c)
{
    const CE_Overlay *o=&c->overlay;
    assert(o->panel.left>=o->safe.left-.002f&&o->panel.right<=o->safe.right+.002f);
    assert(o->panel.top>=o->safe.top-.002f&&o->panel.bottom<=o->safe.bottom+.002f);
    assert(o->panel.left>=0&&o->panel.right<=c->entry.width);
    assert(o->panel.top>=0&&o->panel.bottom<=c->entry.height);
    assert(o->unit_x>0&&o->unit_y>0);
    assert(o->first<=CE_CAL_ROWS-CE_OVERLAY_ROWS);
    assert(c->row>=o->first&&c->row<o->first+CE_OVERLAY_ROWS);
}
static void overlay_test(CE_VideoMode m,const CE_Profile *p)
{
    CE_Config c; CE_Rect first; CE_Profile before;
    unsigned i;
    assert(ce_config_open(&c,m,p)&&ce_config_step(&c,CE_SELECT)==CE_PREVIEW);
    assert(c.overlay.first==0&&!c.overlay.hidden&&c.overlay.corner==0);
    overlay_inside(&c); first=c.overlay.panel;
    for(i=0;i<CE_CAL_ROWS*2;i++){ce_config_step(&c,CE_DOWN);overlay_inside(&c);}
    assert(c.row==0&&c.overlay.first==0);
    ce_config_step(&c,CE_UP);overlay_inside(&c);
    assert(c.row==CE_CANCEL&&c.overlay.first==CE_CAL_ROWS-CE_OVERLAY_ROWS);
    for(i=0;i<CE_CAL_ROWS;i++){ce_config_step(&c,CE_UP);overlay_inside(&c);}
    ce_config_step(&c,CE_DOWN);assert(c.row==0&&c.overlay.first==0);
    for(i=0;i<4;i++){ce_config_step(&c,CE_MOVE_OVERLAY);overlay_inside(&c);}
    assert(!memcmp(&first,&c.overlay.panel,sizeof first));
    ce_config_step(&c,CE_TOGGLE_OVERLAY);assert(c.overlay.hidden);
    before=c.preview;
    assert(ce_config_step(&c,CE_RIGHT)==CE_NO_CHANGE);
    assert(ce_config_step(&c,CE_DOWN)==CE_NO_CHANGE&&c.row==0);
    assert(!ce_config_aspect(&c,2.0f));
    assert(!memcmp(&before,&c.preview,sizeof before));
    ce_config_step(&c,CE_TOGGLE_OVERLAY);assert(!c.overlay.hidden);
    assert(ce_config_step(&c,CE_RIGHT)==CE_PREVIEW);
    assert(ce_config_aspect(&c,2.333333f));
    assert(!memcmp(&first,&c.overlay.panel,sizeof first));
    row(&c,CE_HUD_X);assert(ce_config_step(&c,CE_RIGHT)==CE_PREVIEW);
    assert(!memcmp(&first,&c.overlay.panel,sizeof first));
    ce_config_step(&c,CE_TOGGLE_OVERLAY);
    assert(ce_config_step(&c,CE_BACK)==CE_RESTORE&&!memcmp(&c.preview,p,sizeof *p));
    assert(ce_config_step(&c,CE_SELECT)==CE_PREVIEW&&!c.overlay.hidden&&c.overlay.first==0);
}
static void root_test(CE_VideoMode m,const CE_Profile *p)
{
    CE_Config c;
    CE_Profile before;
    unsigned i,n,first=0;
    assert(ce_config_open(&c,m,p));
    before=c.preview;
    assert(ce_config_row_count(&c)==2&&CE_ROOT_ROWS==3);
    assert(ce_config_root_action(&c,0)==CE_ROOT_CALIBRATION);
    assert(ce_config_root_action(&c,1)==CE_ROOT_BACK);
    assert(ce_config_root_action(&c,2)==CE_ROOT_NONE);
    assert(ce_config_step(&c,CE_UP)==CE_NO_CHANGE&&c.row==1);
    assert(ce_config_step(&c,CE_DOWN)==CE_NO_CHANGE&&c.row==0);
    assert(ce_config_step(&c,CE_LEFT)==CE_NO_CHANGE&&!memcmp(&c.preview,&before,sizeof before));
    assert(ce_config_step(&c,CE_SELECT)==CE_PREVIEW);
    ce_config_step(&c,CE_MOVE_OVERLAY);
    ce_config_step(&c,CE_TOGGLE_OVERLAY);
    assert(ce_config_step(&c,CE_BACK)==CE_RESTORE);
    assert(c.page==CE_CONFIG&&ce_config_root_action(&c,c.row)==CE_ROOT_CALIBRATION);
    assert(!c.overlay.hidden&&!c.overlay.corner&&!c.overlay.first);
    assert(!memcmp(&c.preview,&before,sizeof before));
    ce_config_step(&c,CE_UP);
    assert(ce_config_step(&c,CE_SELECT)==CE_EXIT&&!ce_config_row_count(&c));
    /* Exercise the same window logic used by both root and calibration
     * with more rows than the viewport, without shipping dummy options. */
    for(n=1;n<=24;n++){
        first=0;
        for(i=0;i<3*n;i++){
            unsigned row=i%n;
            first=ce_config_first_visible(n,row,first);
            assert(first<=row&&row-first<ce_config_visible_rows(n));
            assert(first+ce_config_visible_rows(n)<=n);
        }
        for(i=0;i<3*n;i++){
            unsigned row=n-1-i%n;
            first=ce_config_first_visible(n,row,first);
            assert(first<=row&&row-first<ce_config_visible_rows(n));
            assert(first+ce_config_visible_rows(n)<=n);
        }
    }
    assert(ce_config_first_visible(0,0,~0u)==0);
    assert(ce_config_first_visible(12,11,~0u)==7);
}
static void radar_test(CE_VideoMode m,const CE_Profile *p)
{
    CE_Config c;
    unsigned i;
    assert(ce_config_open(&c,m,p)&&!ce_config_enable_radar(&c,3));
    assert(ce_config_enable_radar(&c,CE_RADAR_BLIPS_ONLY));
    assert(!ce_config_enable_radar(&c,CE_RADAR_OFF)&&ce_config_row_count(&c)==3);
    assert(ce_config_root_action(&c,1)==CE_ROOT_RADAR);
    assert(!strcmp(ce_config_label(&c,1),"Radar Mode"));
    assert(!strcmp(ce_config_root_value(&c,1),"Blips Only"));
    ce_config_step(&c,CE_DOWN);
    assert(ce_config_step(&c,CE_RIGHT)==CE_RADAR_REQUEST&&c.radar_next==CE_RADAR_OFF);
    assert(c.radar_mode==CE_RADAR_BLIPS_ONLY&&ce_config_step(&c,CE_BACK)==CE_NO_CHANGE);
    assert(!ce_config_ack(&c,1)&&ce_config_radar_ack(&c,0)&&c.radar_failed);
    assert(c.radar_mode==CE_RADAR_BLIPS_ONLY&&!c.pending);
    assert(ce_config_step(&c,CE_RIGHT)==CE_RADAR_REQUEST&&ce_config_radar_ack(&c,1));
    assert(c.radar_mode==CE_RADAR_OFF&&!c.radar_failed);
    for(i=0;i<3;i++){assert(ce_config_step(&c,CE_LEFT)==CE_RADAR_REQUEST);
        assert(ce_config_radar_ack(&c,1));}
    assert(c.radar_mode==CE_RADAR_OFF);
    ce_config_step(&c,CE_UP);assert(ce_config_step(&c,CE_SELECT)==CE_PREVIEW);
    assert(ce_config_step(&c,CE_BACK)==CE_RESTORE&&c.row==0);
    assert(ce_config_row_count(&c)==3&&c.radar_mode==CE_RADAR_OFF);
    ce_config_step(&c,CE_UP);assert(c.row==2&&ce_config_step(&c,CE_SELECT)==CE_EXIT);
    assert(ce_config_open(&c,m,p)&&ce_config_row_count(&c)==2);
}
static void mode(CE_VideoMode m,unsigned w,unsigned h,int wide,float aspect){
    CE_Profile p; CE_Config c; CE_Geometry original;
    Lines l={0,0,0,(float)w,(float)h,(float)w,0,(float)h,0};
    assert(ce_factory_profile(m,w,h,wide,aspect,&p));
    p.scale_x=.97f;p.scale_y=.94f;p.lock_aspect=0;p.offset_x=3;p.offset_y=-2;p.hud_inset_x=.04f;
    assert(ce_geometry(&p,&original));
    overlay_test(m,&p);
    root_test(m,&p);
    radar_test(m,&p);
    assert(ce_config_open(&c,m,&p));
    assert(!strcmp(ce_config_title(&c),"Crystal Config"));
    assert(!strcmp(ce_config_label(&c,0),"Screen Calibration"));
    assert(ce_config_label(&c,2)==0);
    assert(ce_config_step(&c,CE_SELECT)==CE_PREVIEW);
    assert(!strcmp(ce_config_title(&c),"Screen Calibration"));
    assert(!memcmp(&c.preview,&p,sizeof p));
    assert(!memcmp(&c.geometry,&original,sizeof original));
    ce_config_guides(&c,line,&l);
    assert(l.n>=32&&l.circles==32&&l.corners==8);
    assert(eq((l.xhi-l.xlo)*c.geometry.pixel_aspect,l.yhi-l.ylo));
    assert(ce_config_step(&c,CE_RIGHT)==CE_PREVIEW&&eq(c.preview.scale_x,.98f));
    row(&c,CE_OFFSET_X); assert(ce_config_step(&c,CE_RIGHT)==CE_PREVIEW&&eq(c.preview.offset_x,4));
    row(&c,CE_HUD_X); assert(ce_config_step(&c,CE_RIGHT)==CE_PREVIEW&&eq(c.preview.hud_inset_x,.045f));
    assert(ce_config_aspect(&c,2.333333f)); assert(!ce_config_aspect(&c,0));
    row(&c,CE_RESET);assert(ce_config_step(&c,CE_SELECT)==CE_PREVIEW);
    assert(eq(c.preview.scale_x,1)&&eq(c.preview.offset_x,0)&&eq(c.preview.display_aspect,2.333333f));
    assert(ce_config_step(&c,CE_BACK)==CE_RESTORE&&!memcmp(&c.preview,&p,sizeof p));
    assert(ce_config_step(&c,CE_SELECT)==CE_PREVIEW);
    assert(ce_config_step(&c,CE_LEFT)==CE_PREVIEW);
    row(&c,CE_APPLY);assert(ce_config_step(&c,CE_SELECT)==CE_APPLY_REQUEST);
    assert(ce_config_step(&c,CE_BACK)==CE_NO_CHANGE);
    assert(ce_config_ack(&c,0)&&c.page==CE_CALIBRATION);
    assert(ce_config_step(&c,CE_SELECT)==CE_APPLY_REQUEST);
    assert(ce_config_ack(&c,1)&&c.page==CE_CONFIG&&eq(c.entry.scale_x,.96f));
    assert(ce_config_step(&c,CE_SELECT)==CE_PREVIEW);
    row(&c,CE_ASPECT_LOCK);assert(ce_config_step(&c,CE_SELECT)==CE_PREVIEW&&c.preview.lock_aspect);
    row(&c,CE_SCALE_Y);assert(ce_config_step(&c,CE_RIGHT)==CE_PREVIEW&&eq(c.preview.scale_x,c.preview.scale_y));
    row(&c,CE_SCALE_X);for(unsigned i=0;i<40;i++)assert(ce_config_step(&c,CE_RIGHT)==CE_PREVIEW);
    assert(c.preview.scale_x>1.0f);ce_config_guides(&c,line,&l);
    row(&c,CE_CANCEL);assert(ce_config_step(&c,CE_SELECT)==CE_RESTORE&&eq(c.preview.scale_x,.96f));
    assert(ce_config_step(&c,CE_BACK)==CE_EXIT);
    assert(ce_config_open(&c,m,&p));ce_config_abort(&c);assert(c.page==CE_CLOSED);
}
int main(void){
    mode(CE_VIDEO_480I_60,640,480,0,0);mode(CE_VIDEO_480I_60,720,480,1,0);
    mode(CE_VIDEO_576I_50,720,576,0,0);mode(CE_VIDEO_576I_50,720,576,1,0);
    mode(CE_VIDEO_480P_60,640,480,0,0);mode(CE_VIDEO_480P_60,720,480,1,0);
    mode(CE_VIDEO_720P_60,1280,720,1,0);mode(CE_VIDEO_1080I_60,1920,1080,1,0);
    mode(CE_VIDEO_720P_60,1280,720,1,32.0f/9);
    mode(CE_VIDEO_720P_60,1280,720,1,5.0f/4);
    mode(CE_VIDEO_720P_60,1280,720,1,16.0f/10);
    mode(CE_VIDEO_720P_60,1280,720,1,21.0f/9);
    puts("Crystal Config: 12 presentations, scroll/focus/hide/anchor, preview, guides, reset, cancel and apply passed");
    return 0;
}
