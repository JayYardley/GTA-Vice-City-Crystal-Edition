#ifndef CE_NEO_SESSION_REV0_H
#define CE_NEO_SESSION_REV0_H
#include "neo_ui_rev0.h"
#include "neo_input_router.h"
#include "neo_camera_rev0.h"

/* All proof fields come from a qualified same-thread owner boundary.
 * generation changes on resource/owner/presentation recreation (including
 * same-address reuse); layout is the stable profile identity, NOT the
 * aspect ratio currently being edited. No proof may be fabricated. */
typedef struct {
    unsigned owner, top, resource, generation, layout, width, height;
    CE_VideoMode mode;
    unsigned page;
} CE_NeoSessionProof;
enum { CE_NEO_DISPLAY_PAGE=6 };
typedef struct {
    const CE_NeoBackend *backend;
    void *ctx;
    /* Synchronous, non-reentrant transaction. OK means persistence AND
     * publication of the validated geometry succeeded. FAILED means both
     * remain unchanged. Any other outcome quarantines the session. Never
     * change mode, native focus, save files, or pump events in this callback. */
    int (*commit)(void *,const CE_NeoSessionProof *,const CE_Profile *,
                  const CE_Profile *,const CE_Geometry *,const CE_Rect *);
} CE_NeoSessionOps;
typedef struct {
    CE_Config config;
    CE_NeoRouter router;
    CE_NeoUI ui;
    CE_NeoSessionProof proof;
    const CE_NeoSessionOps *ops;
    unsigned drawn, busy, quarantined, seen_epoch, epoch;
} CE_NeoSession;
enum { CE_SESSION_IDLE=0, CE_SESSION_OWNED=1, CE_SESSION_RELEASED=2,
       CE_SESSION_QUARANTINED=-2 };
/* Zero initialize once. Open ONLY after a qualified Crystal Config row
 * activation. Backend and ops must outlive the session and dirty state.
 * Native gate owner/actions publication remains the caller's responsibility. */
int ce_neo_session_open(CE_NeoSession *,const CE_NeoSessionProof *,
                        const CE_Profile *,const CE_NeoSessionOps *);
unsigned ce_neo_session_owner(const CE_NeoSession *);
/* Call at each qualified update/draw boundary, even without input. */
int ce_neo_session_sync(CE_NeoSession *,const CE_NeoSessionProof *);
/* Freshness is an independently consumed poll token, not a neutral pad.
 * Drain gate actions once at this boundary; never replay rejected events. */
int ce_neo_session_poll(CE_NeoSession *,const CE_NeoSessionProof *,
                        unsigned epoch,unsigned captured,unsigned held,int fresh);
/* Supply the camera capture for THIS native draw, not a cached sample. */
int ce_neo_session_draw(CE_NeoSession *,const CE_NeoSessionProof *,
                        const CE_NeoCameraSample *);
/* Loss of native owner: immediately release; preview was never published.
 * Dirty renderer/transaction state survives abort; no automatic recovery. */
void ce_neo_session_abort(CE_NeoSession *);
#endif
