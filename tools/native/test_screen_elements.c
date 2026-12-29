#include "screen_elements.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

static void near(float a,float b) { assert(fabsf(a-b)<0.002f); }

int main(void)
{
    static const struct { unsigned w,h; float aspect; } modes[]={
        {640,480,4.0f/3},{720,480,4.0f/3},{720,480,16.0f/9},
        {720,576,4.0f/3},{720,576,16.0f/9},{640,480,16.0f/9},
        {1280,720,16.0f/9},{1920,1080,16.0f/9},
        {1280,720,5.0f/4},{1280,720,16.0f/10},
        {1280,720,21.0f/9},{1280,720,32.0f/9}
    };
    CE_ElementSpec radar={CE_ANCHOR_BL,CE_ANCHOR_BL,20,-20,80,80};
    CE_ElementSpec group={CE_ANCHOR_TR,CE_ANCHOR_TR,-20,20,180,100};
    CE_ElementSpec child={CE_ANCHOR_TL,CE_ANCHOR_TR,-8,10,50,16};
    CE_ElementEdit move={1,CE_ANCHOR_BL,CE_ANCHOR_BL,20,-20,1};
    CE_ElementEdit detach={1,CE_ANCHOR_MR,CE_ANCHOR_MR,-10,0,1.25f};
    CE_ElementEdit adjust={0,CE_ANCHOR_TL,CE_ANCHOR_TL,8,-3,0.5f};
    unsigned i;
    for (i=0;i<sizeof modes/sizeof modes[0];++i) {
        CE_Profile prof={modes[i].w,modes[i].h,modes[i].aspect,1,1,0,0,.03f,.04f,1};
        CE_Geometry g;
        CE_ElementPlacement r,a,b,c,d,e,saved;
        CE_ElementEdit bad=detach;
        unsigned j;
        assert(ce_geometry(&prof,&g));
        assert(ce_element_place(&g,&g.hud,&radar,0,0,&r));
        near(r.bounds.left,g.hud.left+20*g.unit_x);
        near(r.bounds.bottom,g.hud.bottom-20*g.unit_y);
        near((r.bounds.right-r.bounds.left)*g.pixel_aspect,r.bounds.bottom-r.bounds.top);
        assert(ce_element_place(&g,&g.hud,&group,0,0,&a));
        assert(ce_element_place(&g,&g.hud,&child,0,&a,&b));
        assert(ce_element_place(&g,&g.hud,&group,&move,0,&c));
        assert(ce_element_place(&g,&g.hud,&child,0,&c,&d));
        near(c.bounds.left,g.hud.left+20*g.unit_x);
        near(c.bounds.bottom,g.hud.bottom-20*g.unit_y);
        near(b.x-a.x,d.x-c.x); near(b.y-a.y,d.y-c.y);
        assert(ce_element_place(&g,&g.hud,&child,&detach,&a,&d));
        assert(ce_element_place(&g,&g.hud,&child,&detach,&c,&e));
        near(d.x,e.x);near(d.y,e.y);near(d.ux,1.25f*g.unit_x);
        near(d.bounds.right,g.hud.right-10*g.unit_x);
        assert(ce_element_place(&g,&g.hud,&child,&adjust,&a,&d));
        near(d.x,a.x);near(d.y,a.y+7*a.uy);near(d.ux,a.ux*.5f);
        for(j=0;j<9;++j) {
            CE_ElementEdit at={1,(CE_Anchor)j,(CE_Anchor)j,0,0,0};
            assert(ce_element_place(&g,&g.hud,&radar,&at,0,&d));
            near(d.bounds.left+ce_el_ax(at.pivot)*(d.bounds.right-d.bounds.left),
                 g.hud.left+ce_el_ax(at.anchor)*(g.hud.right-g.hud.left));
            near(d.bounds.top+ce_el_ay(at.pivot)*(d.bounds.bottom-d.bounds.top),
                 g.hud.top+ce_el_ay(at.anchor)*(g.hud.bottom-g.hud.top));
        }
        assert(ce_element_overlap(&r.bounds,&c.bounds));
        assert(!ce_element_outside(&r.bounds,&g.visible));
        saved=d; bad.scale=NAN;
        assert(!ce_element_place(&g,&g.hud,&radar,&bad,0,&d));
        near(saved.x,d.x);near(saved.y,d.y);
        bad=detach;bad.anchor=(CE_Anchor)99;
        assert(!ce_element_place(&g,&g.hud,&radar,&bad,0,&d));
        bad=detach;bad.dx=8192;
        assert(ce_element_place(&g,&g.hud,&radar,&bad,0,&d));
        assert(ce_element_outside(&d.bounds,&g.visible));
    }
    puts("12 raster/aspect cases: 9 anchors, group move, detach, scaling, overlap and validation passed");
    return 0;
}
