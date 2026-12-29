#ifndef CE_NEO_CURSOR_REV0_H
#define CE_NEO_CURSOR_REV0_H
#include "neo_focus_labels_rev0.h"

/* Diagnostic only: animation is a caller-supplied candidate index, NOT a
 * qualified Display focus. Use on the owning frontend thread, with a live
 * resource-generation proof from ce_rev0_focus_labels. Never use it to
 * intercept input until the authored animation and navigation are proven. */
typedef struct {
    unsigned resource,generation,animation,record;
    unsigned keyframes,count,current,next,flags,time_bits;
} CE_NeoCursor;
/* next == ~0u at the final keyframe. Output unchanged on failure.
 * The read callback must reject inaccessible or stale addresses. */
int ce_rev0_cursor_sample(CE_NeoRead32,void *,const CE_NeoFocusLabels *,
                          unsigned animation,CE_NeoCursor *);
#endif
