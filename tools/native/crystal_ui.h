#ifndef CE_CRYSTAL_UI_H
#define CE_CRYSTAL_UI_H
#include "crystal_config.h"

/* Native renderer contract: output-pixel coordinates, straight ARGB.
 * Bind to qualified Neo/RW draw functions, never an extra framebuffer.
 * text is a synchronous call; its string is only valid during the call.
 * begin/end must bracket and restore renderer state. */
typedef struct {
    void *ctx;
    int (*begin)(void *ctx);
    void (*end)(void *ctx);
    void (*fill)(void *ctx, CE_Rect bounds, unsigned argb);
    void (*text)(void *ctx, float x, float y, float ux, float uy,
                 unsigned argb, int right_aligned, const char *label);
    CE_Line line;
    /* Draw representative retail HUD using the SAME cached geometry and
     * native asset/element bindings as gameplay. Return 0 if unavailable.
     * Do not synthesize game state or call HUD gameplay update functions. */
    int (*hud_sample)(void *ctx, const CE_Profile *p, const CE_Geometry *g);
} CE_UI;

/* The Neo adapter must reserve a real selectable slot and handle its
 * native focus, sounds and return state. This label is not a hook. */
const char *ce_settings_extension_label(void);
int ce_ui_draw(const CE_Config *c, const CE_UI *ui);
#endif
