#ifndef CE_NEO_SETTINGS_REV0_H
#define CE_NEO_SETTINGS_REV0_H
#include "neo_session_rev0.h"

/* A read-only Display-settings page qualification. Candidate owner/top,
 * resource, generation, layout and presentation must come from the
 * qualified native boundary; page is filled from live retail fields.
 * Does not create a row, take focus or install any hook. A failed capture
 * leaves out unchanged; pass NULL to session sync on proof loss. */
int ce_rev0_settings_capture(CE_NeoRead32,void *,const CE_NeoSessionProof *,
                             CE_NeoSessionProof *);
#endif
