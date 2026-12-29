#ifndef CE_NEO_POLL_FRESH_REV0_H
#define CE_NEO_POLL_FRESH_REV0_H
/* Conservative release evidence, not the retail pad mapper or poll hook.
 * Zero-init per frontend owner; caller supplies a qualified update epoch.
 * Do not observe normal gameplay or perform additional controller reads. */
typedef struct {
    unsigned epoch;
    unsigned char expected, seen, phase;
} CE_NeoPollFresh;
void ce_neo_poll_invalidate(CE_NeoPollFresh *s);
void ce_neo_poll_begin(CE_NeoPollFresh *s, unsigned epoch, unsigned handles);
void ce_neo_poll_read(CE_NeoPollFresh *s, unsigned epoch, unsigned port,
                      unsigned status);
void ce_neo_poll_finish(CE_NeoPollFresh *s, unsigned epoch, unsigned handles,
                        int topology_changed, int converted, int mapping_known);
int ce_neo_poll_take(CE_NeoPollFresh *s, unsigned epoch);
#endif
