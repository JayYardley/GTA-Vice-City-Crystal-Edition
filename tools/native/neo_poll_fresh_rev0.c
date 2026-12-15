#include "neo_poll_fresh_rev0.h"

enum { IDLE, COLLECT, READY, INVALID };

void ce_neo_poll_invalidate(CE_NeoPollFresh *s)
{
    s->phase=IDLE;
}

void ce_neo_poll_begin(CE_NeoPollFresh *s, unsigned epoch, unsigned handles)
{
    s->epoch=epoch;
    s->expected=(unsigned char)handles;
    s->seen=0;
    s->phase=(handles && !(handles & ~15u)) ? COLLECT : INVALID;
}

void ce_neo_poll_read(CE_NeoPollFresh *s, unsigned epoch, unsigned port,
                      unsigned status)
{
    unsigned bit;
    if(s->phase!=COLLECT || s->epoch!=epoch || port>=4 || status!=0){
        s->phase=INVALID;
        return;
    }
    bit=1u<<port;
    if(!(s->expected & bit) || (s->seen & bit)){
        s->phase=INVALID;
        return;
    }
    s->seen=(unsigned char)(s->seen | bit);
}

void ce_neo_poll_finish(CE_NeoPollFresh *s, unsigned epoch, unsigned handles,
                        int topology_changed, int converted, int mapping_known)
{
    /* Equal masks alone cannot prove an unchanged controller identity.
     * All connected ports must have succeeded; conversion and its source
     * mapping are separate evidence, not inferred from neutral pad words. */
    s->phase=(s->phase==COLLECT && s->epoch==epoch &&
              handles==s->expected && s->seen==s->expected &&
              !topology_changed && converted && mapping_known) ? READY : INVALID;
}

int ce_neo_poll_take(CE_NeoPollFresh *s, unsigned epoch)
{
    int ok=s->phase==READY && s->epoch==epoch;
    s->phase=IDLE;
    return ok;
}
