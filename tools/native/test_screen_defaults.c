#include "screen_defaults.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

static int eq(float a, float b) { return fabsf(a-b) < .001f; }
static void check(CE_VideoMode mode, unsigned w, unsigned h, int wide,
                  float override, float aspect, float inset)
{
    CE_Profile p;
    CE_Geometry g;
    CE_Rect menu;
    float x, y;
    assert(ce_factory_profile(mode,w,h,wide,override,&p));
    assert(p.width == w && p.height == h && p.lock_aspect);
    assert(eq(p.display_aspect,aspect) && eq(p.scale_x,1) && eq(p.scale_y,1));
    assert(eq(p.offset_x,0) && eq(p.offset_y,0));
    assert(eq(p.hud_inset_x,inset) && eq(p.hud_inset_y,inset));
    assert(ce_geometry(&p,&g));
    assert(eq(g.scene.left,0) && eq(g.scene.top,0));
    assert(eq(g.scene.right,w) && eq(g.scene.bottom,h));
    assert(eq(g.scene_aspect,aspect) && eq(g.unit_x*g.pixel_aspect,g.unit_y));
    assert(eq(g.hud.left,w*inset) && eq(g.hud.top,h*inset));
    assert(eq(g.hud.right,w*(1-inset)) && eq(g.hud.bottom,h*(1-inset)));
    ce_hud_point(&g,.5f,.5f,0,0,&x,&y);
    assert(eq(x,w*.5f) && eq(y,h*.5f));
    assert(ce_menu_bounds(mode,&g,&menu));
    assert(eq(menu.left,g.hud.left) && eq(menu.top,g.hud.top));
    p.hud_inset_x = p.hud_inset_y = .2f;
    assert(ce_geometry(&p,&g) && ce_menu_bounds(mode,&g,&menu));
    assert(eq(menu.left,w*inset) && eq(menu.top,h*inset));
    assert(eq(g.hud.left,w*.2f) && eq(g.hud.top,h*.2f));
    p.scale_x=.8f; p.offset_x=10;
    assert(ce_geometry(&p,&g) && ce_menu_bounds(mode,&g,&menu));
    assert(eq(menu.left,g.visible.left+(g.visible.right-g.visible.left)*inset));
}
int main(void)
{
    CE_Profile p;
    CE_Geometry g;
    CE_Rect menu;
    check(CE_VIDEO_480I_60,640,480,0,0,4.0f/3,.05f);
    check(CE_VIDEO_480I_60,720,480,1,0,16.0f/9,.05f);
    check(CE_VIDEO_576I_50,720,576,0,0,4.0f/3,.05f);
    check(CE_VIDEO_576I_50,720,576,1,0,16.0f/9,.05f);
    check(CE_VIDEO_480P_60,640,480,0,0,4.0f/3,.03f);
    check(CE_VIDEO_480P_60,720,480,1,0,16.0f/9,.03f);
    check(CE_VIDEO_720P_60,1280,720,0,0,16.0f/9,.02f);
    check(CE_VIDEO_720P_60,1280,720,1,0,16.0f/9,.02f);
    check(CE_VIDEO_1080I_60,1920,1080,0,0,16.0f/9,.03f);
    check(CE_VIDEO_480I_60,640,480,0,5.0f/4,5.0f/4,.05f);
    check(CE_VIDEO_480P_60,640,480,1,16.0f/10,16.0f/10,.03f);
    check(CE_VIDEO_720P_60,1280,720,1,21.0f/9,21.0f/9,.02f);
    check(CE_VIDEO_720P_60,1280,720,0,32.0f/9,32.0f/9,.02f);
    assert(ce_factory_profile(CE_VIDEO_720P_60,1280,720,1,0,&p));
    assert(!ce_factory_profile((CE_VideoMode)0,640,480,0,0,&p));
    assert(!ce_factory_profile(CE_VIDEO_480P_60,0,480,0,0,&p));
    assert(!ce_factory_profile(CE_VIDEO_480P_60,640,480,2,0,&p));
    assert(!ce_factory_profile(CE_VIDEO_480P_60,640,480,0,NAN,&p));
    assert(!ce_factory_profile(CE_VIDEO_480P_60,640,480,0,-1,&p));
    assert(!ce_factory_profile(CE_VIDEO_480P_60,640,480,0,0,0));
    assert(p.width==1280 && p.height==720 && eq(p.hud_inset_x,.02f));
    assert(ce_geometry(&p,&g) && ce_menu_bounds(CE_VIDEO_720P_60,&g,&menu));
    assert(!ce_menu_bounds((CE_VideoMode)0,&g,&menu) && eq(menu.left,25.6f));
    puts("13 factory mode/aspect profiles, menu independence and invalid input checks passed");
    return 0;
}
