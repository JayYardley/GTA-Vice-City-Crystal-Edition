#ifndef CE_NEO_INPUT_ROUTER_H
#define CE_NEO_INPUT_ROUTER_H
#include "crystal_config.h"

typedef enum { CE_NEO_FREE, CE_NEO_ENTER_RELEASE, CE_NEO_ACTIVE, CE_NEO_EXIT_RELEASE } CE_NeoPhase;
typedef enum { CE_NEO_NONE, CE_NEO_ACTION, CE_NEO_RELEASE_OWNER } CE_NeoResult;
typedef struct { CE_NeoPhase phase; } CE_NeoRouter;
/* Same-thread use, once after the physical poll; held is a separately
 * qualified current-button mask, NOT the edge/repeat event bitset.
 * Held bit 9 is the separate retail menu toggle, never an action.
 * Invalid held/sample evidence suppresses all Crystal actions. */
int ce_neo_begin(CE_NeoRouter *r);
int ce_neo_request_exit(CE_NeoRouter *r);
void ce_neo_abort(CE_NeoRouter *r);
CE_NeoResult ce_neo_poll(CE_NeoRouter *r, unsigned captured,
                        unsigned held, int held_valid, CE_Input *out);
#endif
