#include "screen_geometry.h"

static float minf(float a, float b) { return a < b ? a : b; }
static float maxf(float a, float b) { return a > b ? a : b; }
static int within(float x, float lo, float hi) { return x >= lo && x <= hi; }

int ce_geometry(const CE_Profile *p, CE_Geometry *out)
{
    CE_Geometry g;
    float w, h, sx, sy, hw, hh;
    if (!p || !out || !p->width || !p->height ||
        p->width > 1920 || p->height > 1080 ||
        !within(p->display_aspect, 0.25f, 8.0f) ||
        !within(p->scale_x, 0.25f, 2.0f) ||
        !within(p->scale_y, 0.25f, 2.0f) ||
        !within(p->hud_inset_x, 0.0f, 0.45f) ||
        !within(p->hud_inset_y, 0.0f, 0.45f)) return 0;
    w = (float)p->width;
    h = (float)p->height;
    if (!within(p->offset_x, -w, w) || !within(p->offset_y, -h, h)) return 0;
    sx = p->scale_x;
    sy = p->lock_aspect ? sx : p->scale_y;
    g.pixel_aspect = p->display_aspect * h / w;
    g.scene_aspect = p->display_aspect * sx / sy;
    g.scene.left = (w - w * sx) * 0.5f + p->offset_x;
    g.scene.top = (h - h * sy) * 0.5f + p->offset_y;
    g.scene.right = g.scene.left + w * sx;
    g.scene.bottom = g.scene.top + h * sy;
    g.visible.left = maxf(g.scene.left, 0.0f);
    g.visible.top = maxf(g.scene.top, 0.0f);
    g.visible.right = minf(g.scene.right, w);
    g.visible.bottom = minf(g.scene.bottom, h);
    hw = g.visible.right - g.visible.left;
    hh = g.visible.bottom - g.visible.top;
    if (hw < 1.0f || hh < 1.0f) return 0;
    g.hud.left = g.visible.left + hw * p->hud_inset_x;
    g.hud.right = g.visible.right - hw * p->hud_inset_x;
    g.hud.top = g.visible.top + hh * p->hud_inset_y;
    g.hud.bottom = g.visible.bottom - hh * p->hud_inset_y;
    /* Shape size follows the visible height; insets move anchors only.
     * Unit X/Y compensate for non-square output pixels. */
    g.unit_y = hh / 480.0f;
    g.unit_x = g.unit_y / g.pixel_aspect;
    *out = g;
    return 1;
}

void ce_hud_point(const CE_Geometry *g, float ax, float ay,
                  float dx, float dy, float *x, float *y)
{
    *x = g->hud.left + ax * (g->hud.right - g->hud.left) + dx * g->unit_x;
    *y = g->hud.top + ay * (g->hud.bottom - g->hud.top) + dy * g->unit_y;
}
