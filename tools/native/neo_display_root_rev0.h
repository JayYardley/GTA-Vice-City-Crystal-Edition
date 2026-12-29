#ifndef CE_NEO_DISPLAY_ROOT_REV0_H
#define CE_NEO_DISPLAY_ROOT_REV0_H
#include "neo_cursor_rev0.h"

/* Read-only diagnostic: sample the authored root animation (0) after the
 * native queue drain, on the owning frontend thread. Only frames 40..44
 * are candidates. Empty queue does NOT prove visible/settled highlight.
 * The caller owns resource lifetime and supplies a qualified label proof
 * and safe reader. Output unchanged on failure. No input ownership. */
int ce_rev0_display_root_sample(CE_NeoRead32,void *,const CE_NeoFocusLabels *,CE_NeoCursor *);
#endif
