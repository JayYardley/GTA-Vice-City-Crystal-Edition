#ifndef CE_NEO_DISPLAY_ROUTE_REV0_H
#define CE_NEO_DISPLAY_ROUTE_REV0_H
#include "neo_session_rev0.h"

/* Replacement for the obsolete sixth-row entry/dispatch route.
 * remap is a nonzero lifetime identity issued ONLY by a qualified atomic
 * native label/value/event remap for frames 43/44. frame is the actual
 * settled native focus, not a candidate root-animation cursor.
 * NULL means stock frontend restored or proof lost. Do not fabricate proof.
 * In particular, frame 43 must already use native HUD semantics. */
typedef struct {
    CE_NeoSessionProof display;
    unsigned remap, frame;
} CE_NeoDisplayRouteProof;

typedef struct {
    CE_NeoSession *session;
    volatile unsigned *owner, *actions;
    CE_NeoDisplayRouteProof entry;
    unsigned epoch, seen, open, fresh, held, forwarded, blocked;
    unsigned opening, waiting;
} CE_NeoDisplayRoute;

/* Bind once to the existing assembly gate words. Do not also bind
 * neo_dispatch_rev0 / neo_entry_rev0. Same frontend thread, no reentry. */
int ce_neo_display_route_bind(CE_NeoDisplayRoute *,CE_NeoSession *,
                              volatile unsigned *,volatile unsigned *);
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
