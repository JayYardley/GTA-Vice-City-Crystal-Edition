#ifndef CE_NEO_DISPLAY_TEXT_REV0_H
#define CE_NEO_DISPLAY_TEXT_REV0_H
#include "neo_camera_rev0.h"
/* Original Rev0 native text-call substitution; never changes stock objects.
 * All calls must run on the frontend thread. Caller owns the resource
 * lifetime, generation, settled Display focus and action binding. */
enum { CE_TEXT_HUD_LABEL=1, CE_TEXT_CONFIG_LABEL=2,
       CE_TEXT_HUD_VALUE=4, CE_TEXT_CONFIG_VALUE=8 };
typedef struct { unsigned object, original, role; } CE_NeoTextSlot;
typedef struct {
    unsigned resource, generation, scene, base;
    CE_NeoTextSlot slot[14];
} CE_NeoTextMap;
/* Reads all 14 candidate objects before publishing any binding. English
 * retail strings only; reject other languages/layouts without remapping. */
int ce_rev0_display_text_prepare(CE_NeoRead32,void *,unsigned resource,
                                 unsigned generation,CE_NeoTextMap *);
/* Start ONLY inside a qualified native main-owned Display draw, after
 * validating the action binding. No nesting. Revalidates every target. */
int ce_rev0_display_text_begin(CE_NeoRead32,void *,const CE_NeoTextMap *,
                              unsigned resource,unsigned generation);
/* Exact stock call site: object in EBX; UTF-16 string is argument 2.
 * All other native font arguments and caller registers remain untouched. */
const unsigned short *ce_rev0_display_text_substitute(unsigned object,
                                                      const unsigned short *);
/* Clears scope on every exit. Returns the observed role mask, or zero on
 * mismatch. Native submission evidence only; NOT proof of visible pixels. */
unsigned ce_rev0_display_text_end(void);
#endif
