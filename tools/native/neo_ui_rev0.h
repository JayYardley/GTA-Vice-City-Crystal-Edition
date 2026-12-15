#ifndef CE_NEO_UI_REV0_H
#define CE_NEO_UI_REV0_H
#include "crystal_ui.h"
#include "neo_primitive_rev0.h"

/* Callbacks run outside the immediate-mode scope, synchronously. They must
 * restore ALL state they touch, including on failure. A dirty/unknown result
 * permanently blocks this adapter until the owner has verified recovery. */
enum { CE_NEO_DIRTY=-2, CE_NEO_FAILED=-1, CE_NEO_ABSENT=0, CE_NEO_OK=1 };
typedef struct {
    const CE_ImOps *im;
    void *ctx;
    int (*text)(void *,float,float,float,float,unsigned,int,const char *);
    int (*hud)(void *,const CE_Profile *,const CE_Geometry *);
} CE_NeoBackend;
typedef struct { CE_ImScope im; unsigned busy,poisoned; } CE_NeoUI;
/* Zero-init the persistent adapter once. The owner supplies the confirmed
 * raster, live near depth and reciprocal W, and qualified callbacks. Never
 * clear a poisoned adapter or reuse its saved state across device changes.
 * Returns OK, ABSENT (closed), FAILED (clean), or DIRTY (blocked).
 * This is a renderer bridge, NOT a retail hook or camera/font binding. */
int ce_neo_ui_draw(CE_NeoUI *,const CE_NeoBackend *,const CE_Config *,
                   unsigned,unsigned,float,float);
#endif
