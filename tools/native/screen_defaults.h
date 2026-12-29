#ifndef CE_SCREEN_DEFAULTS_H
#define CE_SCREEN_DEFAULTS_H
#include "screen_geometry.h"

/* Timing identities, not XAPI flag values or permission to select a mode.
 * Caller supplies the confirmed active mode and its coordinate raster. */
typedef enum {
    CE_VIDEO_480I_60 = 1, /* NTSC or PAL60 */
    CE_VIDEO_576I_50,
    CE_VIDEO_480P_60,
    CE_VIDEO_720P_60,
    CE_VIDEO_1080I_60
} CE_VideoMode;

/* SD widescreen is the effective anamorphic presentation (0 or 1),
 * resolved from dashboard settings and the actual selected mode.
 * HD defaults to 16:9. A zero aspect_override means automatic.
 * Nonzero override is a user-selected physical display aspect.
 * Returns 0 without modifying out if input is invalid. */
int ce_factory_profile(CE_VideoMode mode, unsigned width, unsigned height,
                       int sd_widescreen, float aspect_override, CE_Profile *out);

/* Default menu safe rectangle follows scene calibration but is independent
 * of the user HUD inset. g must be a successful ce_geometry result.
 * Returns 0 without modifying out for invalid mode or geometry. */
int ce_menu_bounds(CE_VideoMode mode, const CE_Geometry *g, CE_Rect *out);
#endif
