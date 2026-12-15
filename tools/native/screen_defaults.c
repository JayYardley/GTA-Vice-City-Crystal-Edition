#include "screen_defaults.h"

static int mode_defaults(CE_VideoMode mode, float *inset, int *hd)
{
    *hd = 0;
    switch (mode) {
    case CE_VIDEO_480I_60:
    case CE_VIDEO_576I_50: *inset = .05f; return 1;
    case CE_VIDEO_480P_60: *inset = .03f; return 1;
    case CE_VIDEO_720P_60: *hd = 1; *inset = .02f; return 1;
    case CE_VIDEO_1080I_60: *hd = 1; *inset = .03f; return 1;
    default: return 0;
    }
}

int ce_factory_profile(CE_VideoMode mode, unsigned width, unsigned height,
                       int sd_widescreen, float aspect_override, CE_Profile *out)
{
    CE_Profile p;
    CE_Geometry checked;
    float inset;
    int hd;
    if (!out || (sd_widescreen != 0 && sd_widescreen != 1) ||
        !mode_defaults(mode, &inset, &hd)) return 0;
    p.width = width;
    p.height = height;
    p.display_aspect = aspect_override != 0.0f ? aspect_override :
                       (hd || sd_widescreen ? 16.0f/9.0f : 4.0f/3.0f);
    p.scale_x = p.scale_y = 1.0f;
    p.offset_x = p.offset_y = 0.0f;
    p.hud_inset_x = p.hud_inset_y = inset;
    p.lock_aspect = 1;
    if (!ce_geometry(&p, &checked)) return 0;
    *out = p;
    return 1;
}

int ce_menu_bounds(CE_VideoMode mode, const CE_Geometry *g, CE_Rect *out)
{
    CE_Rect r;
    float inset, w, h;
    int hd;
    if (!g || !out || !mode_defaults(mode, &inset, &hd)) return 0;
    r = g->visible;
    w = r.right - r.left;
    h = r.bottom - r.top;
    if (!(w >= 1.0f && w <= 1920.0f && h >= 1.0f && h <= 1080.0f)) return 0;
    r.left += w * inset;
    r.right -= w * inset;
    r.top += h * inset;
    r.bottom -= h * inset;
    *out = r;
    return 1;
}
