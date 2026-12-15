#ifndef CE_NEO_DISPLAY_OBJECTS_REV0_H
#define CE_NEO_DISPLAY_OBJECTS_REV0_H
#include "neo_display_root_rev0.h"
/* Read-only candidate capture, not a focus token. Invoke only with a
 * qualified live root context, on the frontend thread, using a safe reader.
 * Never use this to suppress stock objects or intercept input by itself. */
enum { CE_NEO_GATE_UNKNOWN, CE_NEO_GATE_BLOCKED, CE_NEO_GATE_OPEN };
typedef struct {
    unsigned object, state, type_word, flags, dirty, matrix_pending;
    unsigned matrix[16]; /* raw live matrix, not output pixels */
    unsigned draw_gate; /* flag eligibility only; not proof of visible pixels */
} CE_NeoDisplayObject;
typedef struct {
    CE_NeoCursor cursor;
    unsigned scene, children, child_base, pointers, pointer_base;
    unsigned states, state_base, count;
    unsigned scene_type, scene_flags, scene_matrix[16];
    CE_NeoDisplayObject pair[2]; /* authored indices 7 and 8 */
} CE_NeoDisplayObjects;
/* Output unchanged on failure. No allocations, writes or native calls. */
int ce_rev0_display_objects(CE_NeoRead32,void *,const CE_NeoFocusLabels *,CE_NeoDisplayObjects *);
#endif
