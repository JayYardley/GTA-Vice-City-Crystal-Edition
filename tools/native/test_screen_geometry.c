#include "screen_geometry.h"
#include <assert.h>
#include <stdio.h>
#include <math.h>

static int closef(float a, float b) { return fabsf(a-b) < 0.001f; }
static void mode(unsigned w, unsigned h, float aspect)
{
    CE_Profile p = {w,h,aspect,1,1,0,0,0,0,1};
    CE_Geometry g;
    float x,y;
    assert(ce_geometry(&p,&g));
    assert(closef(g.pixel_aspect,aspect*h/w));
    assert(closef(g.scene_aspect,aspect));
    assert(closef(g.unit_x*g.pixel_aspect,g.unit_y));
    ce_hud_point(&g,1,0,-20,20,&x,&y);
    assert(closef((w-x)*g.pixel_aspect,y));
    assert(closef(g.hud.right,(float)w));
    assert(closef(g.hud.bottom,(float)h));
}
int main(void)
{
    CE_Profile p = {1280,720,16.0f/9,1,1,0,0,0,0,1};
    CE_Geometry g;
    mode(640,480,4.0f/3); mode(640,480,16.0f/9);
    mode(720,480,16.0f/9); mode(720,576,4.0f/3);
    mode(720,576,16.0f/9); mode(1280,720,16.0f/9);
    mode(1280,720,21.0f/9); mode(1280,720,32.0f/9);
    mode(640,480,5.0f/4); mode(640,480,16.0f/10);
    mode(1920,1080,16.0f/9);
    assert(ce_geometry(&p,&g));
    p.hud_inset_x=.1f; p.hud_inset_y=.05f;
    assert(ce_geometry(&p,&g));
    assert(closef(g.hud.left,128)&&closef(g.hud.top,36));
    assert(closef(g.unit_x,1.5f)&&closef(g.unit_y,1.5f));
    p.scale_x=1.2f; p.scale_y=.8f;
    assert(ce_geometry(&p,&g));
    assert(closef(g.scene.left,-128)&&closef(g.scene.top,-72));
    assert(closef(g.visible.left,0)&&closef(g.visible.right,1280));
    p.lock_aspect=0;
    assert(ce_geometry(&p,&g));
    assert(closef(g.scene_aspect,16.0f/9*1.2f/.8f));
    assert(closef(g.scene.top,72));
    p.offset_y=20;
    assert(ce_geometry(&p,&g)&&closef(g.scene.top,92));
    p.scale_x=0;
    assert(!ce_geometry(&p,&g)&&closef(g.scene.top,92));
    p.scale_x=1; p.display_aspect=NAN;
    assert(!ce_geometry(&p,&g));
    p.display_aspect=16.0f/9; p.offset_x=1280;
    assert(!ce_geometry(&p,&g));
    puts("screen geometry: 11 mode/aspect cases and calibration/rejection checks passed");
    return 0;
}
