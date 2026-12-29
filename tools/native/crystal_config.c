#include "crystal_config.h"

static float clamp(float x, float lo, float hi) { return x < lo ? lo : x > hi ? hi : x; }
static float minf(float a, float b) { return a < b ? a : b; }
/* The editor lives in an uncalibrated safe raster layer, independent of
 * scene/HUD preview and its user-selected aspect. Rebuild only on entry. */
static void overlay_anchor(CE_Overlay *o)
{
    float w=CE_OVERLAY_WIDTH*o->unit_x,h=CE_OVERLAY_HEIGHT*o->unit_y;
    o->panel.left=(o->corner&1u)?o->safe.right-w:o->safe.left;
    o->panel.top=(o->corner&2u)?o->safe.bottom-h:o->safe.top;
    o->panel.right=o->panel.left+w;
    o->panel.bottom=o->panel.top+h;
}
static int overlay_init(CE_Config *c)
{
    CE_Profile factory;
    CE_Geometry g;
    CE_Overlay o;
    float u;
    if (!ce_factory_profile(c->mode,c->entry.width,c->entry.height,0,
                            c->entry.display_aspect,&factory) ||
        !ce_geometry(&factory,&g) || !ce_menu_bounds(c->mode,&g,&o.safe)) return 0;
    u=(float)c->entry.height/480.0f;
    u=minf(u,(o.safe.right-o.safe.left)*g.pixel_aspect*.70f/CE_OVERLAY_WIDTH);
    u=minf(u,(o.safe.bottom-o.safe.top)*.80f/CE_OVERLAY_HEIGHT);
    o.unit_y=u; o.unit_x=u/g.pixel_aspect;
    o.first=o.corner=o.hidden=0;
    overlay_anchor(&o);
    c->overlay=o;
    return 1;
}
static void overlay_follow(CE_Config *c)
{
    c->overlay.first=ce_config_first_visible(ce_config_row_count(c),c->row,c->overlay.first);
}
static void root_return(CE_Config *c,CE_RootAction action)
{
    unsigned i;
    c->page=CE_CONFIG;c->row=0;
    /* Refit to the committed aspect. If this unexpectedly fails, retain
     * the previously valid safe rectangle; never undo a committed change. */
    if(!overlay_init(c)){
        c->overlay.first=c->overlay.corner=c->overlay.hidden=0;
        overlay_anchor(&c->overlay);
    }
    for(i=0;i<ce_config_row_count(c);i++)if(ce_config_root_action(c,i)==action){c->row=i;break;}
    overlay_follow(c);
}
static int preview(CE_Config *c, const CE_Profile *p)
{
    CE_Geometry g;
    CE_Rect menu;
    if (!ce_geometry(p,&g) || !ce_menu_bounds(c->mode,&g,&menu)) return 0;
    c->preview=*p; c->geometry=g; c->menu=menu;
    return 1;
}
int ce_config_open(CE_Config *c, CE_VideoMode mode, const CE_Profile *active)
{
    CE_Config n;
    if (!c || !active) return 0;
    n.page=CE_CONFIG; n.row=n.pending=n.apply_failed=0; n.mode=mode; n.entry=*active;
    n.radar_available=n.radar_mode=n.radar_next=n.radar_failed=0;
    if (!preview(&n,active) || !overlay_init(&n)) return 0;
    *c=n;
    return 1;
}
const char *ce_config_title(const CE_Config *c)
{
    if (!c || c->page==CE_CLOSED) return 0;
    return c->page==CE_CONFIG ? "Crystal Config" : "Screen Calibration";
}
const char *ce_config_label(const CE_Config *c, unsigned row)
{
    static const char *const cal[]={"Horizontal scale","Vertical scale","Horizontal position",
        "Vertical position","HUD horizontal margin","HUD vertical margin","Lock aspect ratio",
        "Display aspect ratio","Reset to defaults","Apply","Cancel"};
    if (!c || c->page==CE_CLOSED) return 0;
    if (c->page==CE_CONFIG) {
        switch(ce_config_root_action(c,row)){
#define CE_ROOT_LABEL(id,label,enabled) case id:return label;
        CE_ROOT_ITEMS(CE_ROOT_LABEL)
#undef CE_ROOT_LABEL
        default:return 0;
        }
    }
    return row<CE_CAL_ROWS ? cal[row] : 0;
}
int ce_config_aspect(CE_Config *c, float aspect)
{
    CE_Profile p;
    if (!c || c->page!=CE_CALIBRATION || c->pending || c->overlay.hidden) return 0;
    p=c->preview; p.display_aspect=aspect;
    return preview(c,&p);
}
CE_Result ce_config_step(CE_Config *c, CE_Input input)
{
    unsigned count;
    float d;
    CE_Profile p;
    if (!c || c->page==CE_CLOSED || c->pending) return CE_NO_CHANGE;
    count=ce_config_row_count(c);
    if(!count||c->row>=count)return CE_NO_CHANGE;
    if (c->page==CE_CALIBRATION) {
        if (input==CE_TOGGLE_OVERLAY) { c->overlay.hidden^=1u; return CE_NO_CHANGE; }
        if (c->overlay.hidden && input!=CE_BACK) return CE_NO_CHANGE;
        if (input==CE_MOVE_OVERLAY) {
            c->overlay.corner=(c->overlay.corner+1u)&3u;
            overlay_anchor(&c->overlay);
            return CE_NO_CHANGE;
        }
    }
    if (input==CE_UP || input==CE_DOWN) {
        c->row=(c->row+(input==CE_UP?count-1:1))%count;
        overlay_follow(c);
        return CE_NO_CHANGE;
    }
    if (c->page==CE_CONFIG) {
        CE_RootAction action=ce_config_root_action(c,c->row);
        if (input==CE_BACK || (input==CE_SELECT && action==CE_ROOT_BACK)) { c->page=CE_CLOSED; return CE_EXIT; }
        if(action==CE_ROOT_RADAR&&(input==CE_LEFT||input==CE_RIGHT||input==CE_SELECT)){
            if(!ce_radar_valid(c->radar_mode))return CE_NO_CHANGE;
            c->radar_next=ce_radar_cycle(c->radar_mode,input==CE_LEFT?-1:1);
            c->pending=1;
            return CE_RADAR_REQUEST;
        }
        if(input!=CE_SELECT)return CE_NO_CHANGE;
        switch(action){
        case CE_ROOT_CALIBRATION:
            if(!overlay_init(c))return CE_NO_CHANGE;
            c->page=CE_CALIBRATION; c->row=c->apply_failed=0; return CE_PREVIEW;
        default:break; /* an unknown/unimplemented ID must not dispatch */
        }
        return CE_NO_CHANGE;
    }
    if (input==CE_BACK || (input==CE_SELECT && c->row==CE_CANCEL)) {
        if (!preview(c,&c->entry)) return CE_NO_CHANGE;
        root_return(c,CE_ROOT_CALIBRATION); return CE_RESTORE;
    }
    p=c->preview;
    if (input==CE_SELECT && c->row==CE_APPLY) { c->pending=1; return CE_APPLY_REQUEST; }
    if (input==CE_SELECT && c->row==CE_RESET) {
        if (!ce_factory_profile(c->mode,p.width,p.height,0,p.display_aspect,&p)) return CE_NO_CHANGE;
        return preview(c,&p) ? CE_PREVIEW : CE_NO_CHANGE;
    }
    if (input==CE_SELECT && c->row==CE_ASPECT_LOCK) {
        p.lock_aspect=!p.lock_aspect; p.scale_y=p.scale_x;
        return preview(c,&p) ? CE_PREVIEW : CE_NO_CHANGE;
    }
    if (input!=CE_LEFT && input!=CE_RIGHT) return CE_NO_CHANGE;
    d=input==CE_RIGHT ? 1.0f : -1.0f;
    switch (c->row) {
    case CE_SCALE_X: p.scale_x=clamp(p.scale_x+d*.01f,.25f,2); if(p.lock_aspect)p.scale_y=p.scale_x; break;
    case CE_SCALE_Y: p.scale_y=clamp((p.lock_aspect?p.scale_x:p.scale_y)+d*.01f,.25f,2); if(p.lock_aspect)p.scale_x=p.scale_y; break;
    case CE_OFFSET_X: p.offset_x=clamp(p.offset_x+d,-(float)p.width,(float)p.width); break;
    case CE_OFFSET_Y: p.offset_y=clamp(p.offset_y+d,-(float)p.height,(float)p.height); break;
    case CE_HUD_X: p.hud_inset_x=clamp(p.hud_inset_x+d*.005f,0,.45f); break;
    case CE_HUD_Y: p.hud_inset_y=clamp(p.hud_inset_y+d*.005f,0,.45f); break;
    case CE_DISPLAY_ASPECT: p.display_aspect=clamp(p.display_aspect+d*.01f,.25f,8); break;
    default: return CE_NO_CHANGE;
    }
    return preview(c,&p) ? CE_PREVIEW : CE_NO_CHANGE;
}
int ce_config_ack(CE_Config *c, int success)
{
    if (!c || c->page!=CE_CALIBRATION || !c->pending) return 0;
    c->pending=0; c->apply_failed=!success;
    if (success) { c->entry=c->preview; root_return(c,CE_ROOT_CALIBRATION); }
    return 1;
}
int ce_config_enable_radar(CE_Config *c,unsigned mode)
{
    if(!c||c->page!=CE_CONFIG||c->row||c->pending||c->radar_available||
       !ce_radar_valid(mode))return 0;
    c->radar_available=1;c->radar_mode=c->radar_next=mode;c->radar_failed=0;
    return 1;
}
int ce_config_radar_ack(CE_Config *c,int success)
{
    if(!c||!c->pending||ce_config_root_action(c,c->row)!=CE_ROOT_RADAR||
       !ce_radar_valid(c->radar_next))return 0;
    if(success)c->radar_mode=c->radar_next;
    else c->radar_next=c->radar_mode;
    c->pending=0;c->radar_failed=!success;
    return 1;
}
void ce_config_abort(CE_Config *c) { if(c) { c->page=CE_CLOSED; c->pending=c->apply_failed=0;
    c->radar_available=c->radar_failed=0; } }

/* Clip every primitive to legal pixel coordinates; scene may exceed raster. */
static int clip(float p,float q,float *lo,float *hi)
{
    float r;
    if(p==0) return q>=0;
    r=q/p;
    if(p<0) { if(r>*hi)return 0; if(r>*lo)*lo=r; }
    else { if(r<*lo)return 0; if(r<*hi)*hi=r; }
    return 1;
}
static void emit(const CE_Config *c,CE_Line line,void *ctx,CE_Guide k,float x,float y,float X,float Y)
{
    float dx=X-x,dy=Y-y,lo=0,hi=1,w=(float)c->preview.width-1,h=(float)c->preview.height-1;
    if(clip(-dx,x,&lo,&hi)&&clip(dx,w-x,&lo,&hi)&&clip(-dy,y,&lo,&hi)&&clip(dy,h-y,&lo,&hi))
        line(ctx,k,clamp(x+lo*dx,0,w),clamp(y+lo*dy,0,h),clamp(x+hi*dx,0,w),clamp(y+hi*dy,0,h));
}
static void box(const CE_Config *c,CE_Line line,void *ctx,CE_Guide k,CE_Rect r)
{
    emit(c,line,ctx,k,r.left,r.top,r.right,r.top); emit(c,line,ctx,k,r.right,r.top,r.right,r.bottom);
    emit(c,line,ctx,k,r.right,r.bottom,r.left,r.bottom); emit(c,line,ctx,k,r.left,r.bottom,r.left,r.top);
}
void ce_config_guides(const CE_Config *c, CE_Line line, void *ctx)
{
    CE_Rect r,output,hud;
    float w,h,cx,cy,rad,rx,ux=1,uy=0,x,y,nx,ny;
    unsigned i;
    if(!c || !line || c->page!=CE_CALIBRATION)return;
    output.left=output.top=0; output.right=(float)c->preview.width-1; output.bottom=(float)c->preview.height-1;
    box(c,line,ctx,CE_GUIDE_OUTPUT,output);
    r=c->geometry.scene; w=r.right-r.left; h=r.bottom-r.top;
    /* Last raster pixel is inside the logical right/bottom exclusive edge. */
    r.right-=1; r.bottom-=1;
    box(c,line,ctx,CE_GUIDE_SCENE,r);
    /* Distinct L-shaped markers at the four calibrated scene corners. */
    for(i=0;i<4;i++) {
        x=(i&1)?r.right:r.left; y=(i&2)?r.bottom:r.top;
        nx=x+((i&1)?-1.0f:1.0f)*w*.06f;
        ny=y+((i&2)?-1.0f:1.0f)*h*.06f;
        emit(c,line,ctx,CE_GUIDE_CORNERS,x,y,nx,y);
        emit(c,line,ctx,CE_GUIDE_CORNERS,x,y,x,ny);
    }
    hud=c->geometry.hud; hud.right-=1; hud.bottom-=1;
    box(c,line,ctx,CE_GUIDE_HUD,hud);
    for(i=1;i<4;i++) {
        x=r.left+w*i*.25f; y=r.top+h*i*.25f;
        emit(c,line,ctx,CE_GUIDE_GRID,x,r.top,x,r.bottom);
        emit(c,line,ctx,CE_GUIDE_GRID,r.left,y,r.right,y);
    }
    r=c->geometry.visible; w=r.right-r.left; h=r.bottom-r.top;
    cx=(r.left+r.right)*.5f; cy=(r.top+r.bottom)*.5f;
    rad=.22f*minf(h,w*c->geometry.pixel_aspect); rx=rad/c->geometry.pixel_aspect;
    x=cx+rx; y=cy;
    for(i=0;i<32;i++) {
        nx=ux*.98078528f-uy*.19509032f; ny=ux*.19509032f+uy*.98078528f;
        ux=nx; uy=ny;
        if(i==31){ux=1;uy=0;}
        nx=cx+rx*ux; ny=cy+rad*uy;
        emit(c,line,ctx,CE_GUIDE_CIRCLE,x,y,nx,ny); x=nx; y=ny;
    }
}
