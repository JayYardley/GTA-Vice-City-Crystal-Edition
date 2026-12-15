#ifndef CE_CRYSTAL_CONFIG_H
#define CE_CRYSTAL_CONFIG_H
#include "screen_defaults.h"

typedef enum { CE_CLOSED, CE_CONFIG, CE_CALIBRATION } CE_ConfigPage;
typedef enum { CE_UP, CE_DOWN, CE_LEFT, CE_RIGHT, CE_SELECT, CE_BACK, CE_TOGGLE_OVERLAY, CE_MOVE_OVERLAY } CE_Input;
typedef enum { CE_NO_CHANGE, CE_PREVIEW, CE_RESTORE, CE_APPLY_REQUEST, CE_EXIT } CE_Result;
typedef enum {
    CE_SCALE_X, CE_SCALE_Y, CE_OFFSET_X, CE_OFFSET_Y,
    CE_HUD_X, CE_HUD_Y, CE_ASPECT_LOCK, CE_DISPLAY_ASPECT,
    CE_RESET, CE_APPLY, CE_CANCEL, CE_CAL_ROWS
} CE_CalRow;

/* Stable action identities, independent of the display order. Append new
 * IDs explicitly; add implemented entries before Back in this one list.
 * Never expose an item until its action and page are ready. */
typedef enum { CE_ROOT_NONE=0, CE_ROOT_CALIBRATION=1, CE_ROOT_BACK=2 } CE_RootAction;
#define CE_ROOT_ITEMS(X) \
    X(CE_ROOT_CALIBRATION, "Screen Calibration") \
    X(CE_ROOT_BACK, "Back")
#define CE_ROOT_COUNT(id,label) +1
enum { CE_ROOT_ROWS=0 CE_ROOT_ITEMS(CE_ROOT_COUNT) };
#undef CE_ROOT_COUNT

/* 480-line physical reference units; convert with unit_x/unit_y.
 * The background alpha is straight (not premultiplied). */
enum {
    CE_OVERLAY_ROWS=5, CE_OVERLAY_WIDTH=234, CE_OVERLAY_HEADER=28,
    CE_OVERLAY_ROW_HEIGHT=19, CE_OVERLAY_FOOTER=18,
    CE_OVERLAY_HEIGHT=CE_OVERLAY_HEADER+CE_OVERLAY_ROWS*CE_OVERLAY_ROW_HEIGHT+CE_OVERLAY_FOOTER,
    CE_OVERLAY_ALPHA=184
};
typedef struct {
    CE_Rect safe, panel; /* uncalibrated output coordinates */
    float unit_x, unit_y;
    unsigned first, corner, hidden;
} CE_Overlay;

typedef struct {
    CE_ConfigPage page;
    unsigned row, pending, apply_failed;
    CE_VideoMode mode;
    CE_Profile entry, preview;
    CE_Geometry geometry;
    CE_Rect menu; /* calibrated ordinary frontend, not the editor overlay */
    CE_Overlay overlay;
} CE_Config;

/* Shared by the controller and draw path, with no dynamic allocation.
 * Count and window are derived from the registry, not hardcoded row numbers. */
static inline unsigned ce_config_row_count(const CE_Config *c)
{
    if(!c)return 0;
    return c->page==CE_CONFIG?CE_ROOT_ROWS:c->page==CE_CALIBRATION?CE_CAL_ROWS:0;
}
static inline unsigned ce_config_visible_rows(unsigned count)
{return count<CE_OVERLAY_ROWS?count:CE_OVERLAY_ROWS;}
static inline unsigned ce_config_first_visible(unsigned count,unsigned row,unsigned first)
{
    unsigned n=ce_config_visible_rows(count);
    if(!n||row>=count)return 0;
    if(first>count-n)first=count-n;
    if(row<first)first=row;
    if(row-first>=n)first=row-n+1;
    return first;
}
CE_RootAction ce_config_root_action(unsigned row);

/* Enter from the confirmed active presentation. No factory reset or mode set. */
int ce_config_open(CE_Config *c, CE_VideoMode mode, const CE_Profile *active);
const char *ce_config_title(const CE_Config *c);
const char *ce_config_label(const CE_Config *c, unsigned row);
/* Up/down scroll the overlay to keep row visible. Overlay movement/hide
 * and focus changes return CE_NO_CHANGE (no geometry update); redraw UI.
 * While hidden, only toggle and Back are accepted. */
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
