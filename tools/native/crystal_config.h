#ifndef CE_CRYSTAL_CONFIG_H
#define CE_CRYSTAL_CONFIG_H
#include "screen_defaults.h"

typedef enum { CE_CLOSED, CE_CONFIG, CE_CALIBRATION } CE_ConfigPage;
typedef enum { CE_UP, CE_DOWN, CE_LEFT, CE_RIGHT, CE_SELECT, CE_BACK } CE_Input;
typedef enum { CE_NO_CHANGE, CE_PREVIEW, CE_RESTORE, CE_APPLY_REQUEST, CE_EXIT } CE_Result;
typedef enum {
    CE_SCALE_X, CE_SCALE_Y, CE_OFFSET_X, CE_OFFSET_Y,
    CE_HUD_X, CE_HUD_Y, CE_ASPECT_LOCK, CE_DISPLAY_ASPECT,
    CE_RESET, CE_APPLY, CE_CANCEL, CE_CAL_ROWS
} CE_CalRow;
typedef struct {
    CE_ConfigPage page;
    unsigned row, pending;
    CE_VideoMode mode;
    CE_Profile entry, preview;
    CE_Geometry geometry;
    CE_Rect menu;
} CE_Config;

/* Enter from the confirmed active presentation. No factory reset or mode set. */
int ce_config_open(CE_Config *c, CE_VideoMode mode, const CE_Profile *active);
const char *ce_config_title(const CE_Config *c);
const char *ce_config_label(const CE_Config *c, unsigned row);
CE_Result ce_config_step(CE_Config *c, CE_Input input);
/* Exact custom aspect entry, in addition to fine left/right adjustment. */
int ce_config_aspect(CE_Config *c, float aspect);
/* Only acknowledge after host has accepted/persisted preview. Failure stays open. */
int ce_config_ack(CE_Config *c, int success);
/* A real video-mode transition invalidates this session; never restore old raster. */
void ce_config_abort(CE_Config *c);

typedef enum { CE_GUIDE_OUTPUT, CE_GUIDE_GRID, CE_GUIDE_SCENE, CE_GUIDE_HUD, CE_GUIDE_CIRCLE, CE_GUIDE_CORNERS } CE_Guide;
typedef void (*CE_Line)(void *ctx, CE_Guide kind, float x1, float y1, float x2, float y2);
/* Draw with existing frontend primitive backend; no render targets or allocations. */
void ce_config_guides(const CE_Config *c, CE_Line line, void *ctx);
#endif
