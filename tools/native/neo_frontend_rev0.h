#ifndef CE_NEO_FRONTEND_REV0_H
#define CE_NEO_FRONTEND_REV0_H
#include "neo_display_route_rev0.h"
#include "neo_settings_rev0.h"

/* One persistent instance on the frontend thread. The native presentation
 * adapter owns the real label/value bindings and their lifetime. Its calls
 * must be synchronous, non-reentrant, and never pump input or draw events.
 * None of these callbacks may infer settled focus from a raw cursor alone.
 */
typedef struct {
    void *ctx;
    CE_NeoRead32 read;
    const CE_NeoSessionOps *session;
    const CE_NeoRadarOps *radar; /* optional, qualified persistence only */
    int (*install)(void *,const CE_NeoSessionProof *);
    int (*capture)(void *,CE_NeoDisplayRouteProof *);
    int (*restore)(void *);
    int (*profile)(void *,const CE_NeoSessionProof *,CE_Profile *);
} CE_NeoFrontendOps;
/* install: OK only after actual complete native remap. capture: OK only
 * with current live remap identity and settled visual/action binding.
 * restore: OK only after original presentation AND action scope restored;
 * must handle resource destruction without dereferencing stale pointers.
 * FAILED/ABSENT are clean failures; other results are dirty. A failed
 * install is always followed by explicit restore, never assumed stock.
 * profile: OK with the current committed profile, not a factory reset.
 */
typedef struct {
    CE_NeoSession session;
    CE_NeoDisplayRoute route;
    const CE_NeoFrontendOps *ops;
    unsigned busy,fault;
} CE_NeoFrontend;

/* Zero initialize once; ops and native gate words outlive this instance.
 * Do not also bind the legacy sixth-row route or a separate session. */
int ce_neo_frontend_bind(CE_NeoFrontend *,const CE_NeoFrontendOps *,
                         volatile unsigned *,volatile unsigned *,volatile unsigned *);
/* Qualified Display lifecycle entry and departure, outside input/draw.
 * Leave must run before the adapter loses its native resource lifetime. */
int ce_neo_frontend_enter(CE_NeoFrontend *,const CE_NeoSessionProof *);
int ce_neo_frontend_leave(CE_NeoFrontend *);
/* Bracket EVERY relevant native physical poll, including a late poll.
 * Fresh/held must come from qualified controller conversion, not an edge. */
int ce_neo_frontend_begin(CE_NeoFrontend *,unsigned epoch,int fresh,unsigned held);
/* Return 1 to consume; 0 to invoke the existing physical assembly gate.
 * Never invoke this for the three programmatic dispatcher calls. */
int ce_neo_frontend_event(CE_NeoFrontend *,unsigned object,unsigned index,unsigned value);
void ce_neo_frontend_end(CE_NeoFrontend *);
/* Call at the qualified native draw boundary while the actual Neo camera
 * is still current. No cached camera, extra framebuffer or guest heap. */
int ce_neo_frontend_draw(CE_NeoFrontend *);
#endif
