#ifndef CE_SCREEN_GEOMETRY_H
#define CE_SCREEN_GEOMETRY_H

/* All coordinates are output pixels; display_aspect is physical W/H.
 * Calibration coordinates are logical, not a D3D viewport to submit.
 * Positive offsets move the image right/down, in output pixels. */
typedef struct {
    float left, top, right, bottom;
} CE_Rect;
typedef struct {
    unsigned width, height;
    float display_aspect, scale_x, scale_y, offset_x, offset_y;
    float hud_inset_x, hud_inset_y; /* fraction per side, [0, 0.45] */
    int lock_aspect; /* scale_x drives both axes when locked */
} CE_Profile;
typedef struct {
    CE_Rect scene, visible, hud;
    float pixel_aspect, scene_aspect, unit_x, unit_y;
} CE_Geometry;

/* Returns 0 on invalid input, leaving the previous result untouched.
 * Compute only on mode/profile changes. No allocation or SDK dependency. */
int ce_geometry(const CE_Profile *p, CE_Geometry *out);

/* ax/ay: 0 = left/top, 0.5 = centre, 1 = right/bottom.
 * dx/dy: signed offsets in 480-line reference units, positive right/down. */
void ce_hud_point(const CE_Geometry *g, float ax, float ay,
                  float dx, float dy, float *x, float *y);
#endif
