#ifndef CE_NEO_DISPLAY_ROUTE_REV0_H
#define CE_NEO_DISPLAY_ROUTE_REV0_H
#include "neo_session_rev0.h"

/* Replacement for the obsolete sixth-row entry/dispatch route.
 * remap is a nonzero lifetime identity issued ONLY by a qualified atomic
 * native label/value/event remap for frames 43/44. frame is the actual
 * settled native focus, not a candidate root-animation cursor.
 * NULL means no qualified live remap proof. It does NOT prove restoration.
 * In particular, frame 43 must already use native HUD semantics. */
typedef struct {
    CE_NeoSessionProof display;
    unsigned remap, frame;
} CE_NeoDisplayRouteProof;

typedef struct {
    CE_NeoSession *session;
    volatile unsigned *owner, *actions, *policy;
    CE_NeoDisplayRouteProof entry;
    unsigned epoch, seen, open, fresh, held, forwarded, blocked;
    unsigned opening, waiting, phase;
} CE_NeoDisplayRoute;

enum { CE_DISPLAY_STOCK=0, CE_DISPLAY_INSTALLING=1,
       CE_DISPLAY_REMAPPED=2, CE_DISPLAY_RESTORING=3 };
/* Bind once to the physical owner/actions words AND the independent
 * ce_neo_display_event_policy word. Same frontend thread, no reentry.
 * Do not also bind neo_dispatch_rev0 / neo_entry_rev0. */
int ce_neo_display_route_bind(CE_NeoDisplayRoute *,CE_NeoSession *,
                              volatile unsigned *,volatile unsigned *,volatile unsigned *);
/* Call prepare BEFORE changing any native label/value/action binding.
 * Commit only after the actual complete remap has been verified; this
 * interface cannot validate the native visual objects itself. No input,
 * draw, or other frontend callback may be pumped during a transaction.
 * On failure, begin restoration, restore all native state, then finish.
 * A missing proof never grants permission to restore stock events. */
int ce_neo_display_route_prepare(CE_NeoDisplayRoute *);
int ce_neo_display_route_commit(CE_NeoDisplayRoute *,const CE_NeoDisplayRouteProof *);
int ce_neo_display_route_restore_begin(CE_NeoDisplayRoute *);
int ce_neo_display_route_restore_finish(CE_NeoDisplayRoute *);
void ce_neo_display_route_sync(CE_NeoDisplayRoute *,const CE_NeoDisplayRouteProof *);
int ce_neo_display_route_begin(CE_NeoDisplayRoute *,const CE_NeoDisplayRouteProof *,
                               unsigned epoch,int fresh,unsigned held);
/* Only the 14 qualified physical calls, not programmatic dispatch.
 * 1 consumes the event; 0 continues through the existing assembly gate. */
int ce_neo_display_route_event(CE_NeoDisplayRoute *,const CE_NeoDisplayRouteProof *,
                               unsigned object,unsigned index,unsigned value);
/* Drain once after every poll, including polls with no events. */
void ce_neo_display_route_end(CE_NeoDisplayRoute *,const CE_NeoDisplayRouteProof *,
                              const CE_Profile *,const CE_NeoSessionOps *,const CE_NeoRadarOps *);
int ce_neo_display_route_draw(CE_NeoDisplayRoute *,const CE_NeoDisplayRouteProof *,
                              const CE_NeoCameraSample *);
#endif
