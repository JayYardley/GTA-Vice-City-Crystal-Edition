#ifndef CE_NEO_DISPATCH_REV0_H
#define CE_NEO_DISPATCH_REV0_H
#include "neo_entry_rev0.h"

/* Single frontend thread. Bind to the existing writable gate words, not
 * to retail menu fields. All proof and fresh-held evidence must be supplied
 * by qualified native boundaries; this does not install those boundaries. */
typedef struct {
    CE_NeoEntry *entry;
    volatile unsigned *owner, *actions;
    unsigned epoch, seen, open, fresh, held, blocked, entered, forwarded;
} CE_NeoDispatch;
/* Zero-initialize before binding. Bind once; do not reset a live owner. */
int ce_neo_dispatch_bind(CE_NeoDispatch *,CE_NeoEntry *,volatile unsigned *,volatile unsigned *);
/* Before native menu-toggle/physical dispatch, even on no-input frames. */
void ce_neo_dispatch_sync(CE_NeoDispatch *,const CE_NeoEntryProof *);
/* Begin immediately before the physical Neo poll with a consumed fresh
 * hardware/conversion token and held mask. A failed sample is NOT neutral. */
int ce_neo_dispatch_begin(CE_NeoDispatch *,const CE_NeoEntryProof *,unsigned,int,unsigned);
/* Before EACH of the qualified physical events: 1 means consume here;
 * 0 means continue through the existing assembly gate (not past it).
 * Do not call this for programmatically dispatched native events. */
int ce_neo_dispatch_event(CE_NeoDispatch *,const CE_NeoEntryProof *,unsigned,unsigned,unsigned);
/* Drain exactly once immediately after the physical poll. */
void ce_neo_dispatch_end(CE_NeoDispatch *,const CE_NeoEntryProof *,const CE_Profile *,const CE_NeoSessionOps *);
/* Draw only at the independently qualified main Neo render boundary. */
int ce_neo_dispatch_draw(CE_NeoDispatch *,const CE_NeoEntryProof *,const CE_NeoCameraSample *,const CE_NeoBackend *);
#endif
