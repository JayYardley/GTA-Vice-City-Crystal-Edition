#ifndef CE_SCREEN_ELEMENTS_H
#define CE_SCREEN_ELEMENTS_H
#include "screen_geometry.h"

/* Logical 480-line units; frame is the appropriate cached HUD/menu/visible
 * rectangle. Root anchors and pivots are independent, in row-major order. */
typedef enum {
    CE_ANCHOR_TL, CE_ANCHOR_TC, CE_ANCHOR_TR,
    CE_ANCHOR_ML, CE_ANCHOR_MC, CE_ANCHOR_MR,
    CE_ANCHOR_BL, CE_ANCHOR_BC, CE_ANCHOR_BR
} CE_Anchor;

typedef struct {
    CE_Anchor anchor, pivot;
    float dx, dy, width, height;
} CE_ElementSpec;

typedef struct {
    /* Zero-init means no adjustment. Relative offsets add to the default.
     * Absolute placement detaches from parent, replacing default offsets.
     * pivot is used only in absolute mode; scale=0 means default 1. */
    unsigned absolute;
    CE_Anchor anchor, pivot;
    float dx, dy, scale;
} CE_ElementEdit;

typedef struct {
    float x, y, ux, uy; /* original pivot origin and effective shape units */
    CE_Rect bounds;     /* nominal, not measured dynamic glyph bounds */
} CE_ElementPlacement;

static inline int ce_el_range(float x, float a, float b)
{ return x >= a && x <= b; }

static inline int ce_el_anchor(CE_Anchor a)
{ return (unsigned)a <= (unsigned)CE_ANCHOR_BR; }

static inline float ce_el_ax(CE_Anchor a)
{ return (float)((unsigned)a % 3u) * 0.5f; }

static inline float ce_el_ay(CE_Anchor a)
{ return (float)((unsigned)a / 3u) * 0.5f; }

/* Resolve in parent-first order when mode/profile/layout changes. A child
 * uses its parent's original pivot and units (default anchor ignored).
 * Reanchoring a group changes its placement, never its children's local
 * coordinate origin. Reanchored children become independent roots.
 * Caller supplies a separate staging cache; publish only on full success.
 * No heap, renderer calls, per-frame configuration parsing or mutation
 * on error. Real text alignment remains the original renderer's job. */
static inline int ce_element_place(const CE_Geometry *g, const CE_Rect *frame,
    const CE_ElementSpec *s, const CE_ElementEdit *edit,
    const CE_ElementPlacement *parent, CE_ElementPlacement *out)
{
    CE_ElementPlacement p;
    CE_Anchor a, pivot;
    float dx, dy, scale, x, y, w, h;
    if (!g || !frame || !s || !out ||
        !ce_el_anchor(s->anchor) || !ce_el_anchor(s->pivot) ||
        !ce_el_range(s->dx,-8192,8192) || !ce_el_range(s->dy,-8192,8192) ||
        !ce_el_range(s->width,0,4096) || !ce_el_range(s->height,0,4096) ||
        !ce_el_range(frame->left,-16384,16384) ||
        !ce_el_range(frame->top,-16384,16384) ||
        !ce_el_range(frame->right,frame->left+1,16384) ||
        !ce_el_range(frame->bottom,frame->top+1,16384) ||
        !ce_el_range(g->unit_x,0.0001f,128) ||
        !ce_el_range(g->unit_y,0.0001f,128)) return 0;
    a=s->anchor; pivot=s->pivot; dx=s->dx; dy=s->dy; scale=1;
    if (edit) {
        if (edit->absolute > 1 ||
            !ce_el_range(edit->dx,-8192,8192) ||
            !ce_el_range(edit->dy,-8192,8192) ||
            (edit->scale != 0 && !ce_el_range(edit->scale,0.25f,4)))
            return 0;
        if (edit->scale != 0) scale=edit->scale;
        if (edit->absolute) {
            if (!ce_el_anchor(edit->anchor) || !ce_el_anchor(edit->pivot))
                return 0;
            a=edit->anchor; pivot=edit->pivot; dx=edit->dx; dy=edit->dy;
            parent=0;
        } else { dx+=edit->dx; dy+=edit->dy; }
    }
    if (parent) {
        if (!ce_el_range(parent->ux,0.0001f,128) ||
            !ce_el_range(parent->uy,0.0001f,128) ||
            !ce_el_range(parent->x,-1048576,1048576) ||
            !ce_el_range(parent->y,-1048576,1048576)) return 0;
        x=parent->x+dx*parent->ux; y=parent->y+dy*parent->uy;
        p.ux=parent->ux*scale; p.uy=parent->uy*scale;
    } else {
        x=frame->left+ce_el_ax(a)*(frame->right-frame->left)+dx*g->unit_x;
        y=frame->top+ce_el_ay(a)*(frame->bottom-frame->top)+dy*g->unit_y;
        p.ux=g->unit_x*scale; p.uy=g->unit_y*scale;
    }
    if (!ce_el_range(p.ux,0.0001f,128) ||
        !ce_el_range(p.uy,0.0001f,128)) return 0;
    w=s->width*p.ux; h=s->height*p.uy;
    p.bounds.left=x-ce_el_ax(pivot)*w;
    p.bounds.top=y-ce_el_ay(pivot)*h;
    p.bounds.right=p.bounds.left+w;
    p.bounds.bottom=p.bounds.top+h;
    p.x=p.bounds.left+ce_el_ax(s->pivot)*w;
    p.y=p.bounds.top+ce_el_ay(s->pivot)*h;
    if (!ce_el_range(p.bounds.left,-1048576,1048576) ||
        !ce_el_range(p.bounds.top,-1048576,1048576) ||
        !ce_el_range(p.bounds.right,-1048576,1048576) ||
        !ce_el_range(p.bounds.bottom,-1048576,1048576)) return 0;
    *out=p;
    return 1;
}

/* Advisory only: call for simultaneously visible independent elements.
 * Do not auto-shift intentional overlaps or compare group vs its children. */
static inline int ce_element_overlap(const CE_Rect *a, const CE_Rect *b)
{
    return a->right>a->left && a->bottom>a->top &&
        b->right>b->left && b->bottom>b->top &&
        a->left<b->right && b->left<a->right &&
        a->top<b->bottom && b->top<a->bottom;
}
static inline int ce_element_outside(const CE_Rect *r, const CE_Rect *frame)
{
    return r->left<frame->left || r->top<frame->top ||
        r->right>frame->right || r->bottom>frame->bottom;
}
#endif
