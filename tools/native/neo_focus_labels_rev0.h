#ifndef CE_NEO_FOCUS_LABELS_REV0_H
#define CE_NEO_FOCUS_LABELS_REV0_H
#include "neo_camera_rev0.h"

/* A resource-generation qualification, NOT a live focus read. Candidate
 * resource/generation must come from a settled, owned Rev0 Display capture.
 * Verify once per resource generation; invalidate on recreation or loss.
 * The reader must reject inaccessible or stale memory. No writes/hooks. */
typedef struct {
    unsigned resource, generation, table, records;
} CE_NeoFocusLabels;
int ce_rev0_focus_labels(CE_NeoRead32,void *,unsigned resource,
                         unsigned generation,CE_NeoFocusLabels *);
/* Decode a type-2 label ordinal only. This is its authored payload,
 * not a live selection token and not proof of native Up/Down order. */
int ce_rev0_display_label(unsigned ordinal,unsigned *payload);
#endif
