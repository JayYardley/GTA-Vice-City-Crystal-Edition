#ifndef CE_NEO_ENTRY_REV0_H
#define CE_NEO_ENTRY_REV0_H
#include "neo_session_rev0.h"

/* Caller must qualify actual authored native focus, terminal navigation,
 * and an unused, visible row rectangle on the settled Display page.
 * Focus is an opaque nonzero native selection identity, not a guessed ID.
 * This module never writes any native menu fields or installs a hook. */
typedef struct {
    CE_NeoSessionProof display;
    unsigned focus, terminal;
    CE_Rect row;
    float font_x, font_y;
} CE_NeoEntryProof;
typedef enum { CE_ENTRY_NATIVE, CE_ENTRY_ENTER_RELEASE, CE_ENTRY_FOCUSED,
               CE_ENTRY_SESSION, CE_ENTRY_EXIT_RELEASE } CE_NeoEntryPhase;
typedef struct {
    CE_NeoSession session;
    CE_NeoEntryProof proof;
    const CE_NeoBackend *backend;
    CE_NeoEntryPhase phase;
    unsigned drawn, seen_epoch, epoch;
} CE_NeoEntry;
/* Zero initialize once. Call sync before each native dispatch; publish
 * the returned owner from ce_neo_entry_owner, clearing pending gate bits
 * whenever ownership changes. No stale proof or replay of opening events. */
unsigned ce_neo_entry_owner(const CE_NeoEntry *);
void ce_neo_entry_sync(CE_NeoEntry *,const CE_NeoEntryProof *);
int ce_neo_entry_draw(CE_NeoEntry *,const CE_NeoEntryProof *,
                     const CE_NeoCameraSample *,const CE_NeoBackend *);
/* Invoke ONLY before forwarding a qualified native Down at the terminal
 * row; return 1 to consume it and publish ownership before further input.
 * Requires a successful row draw and independent fresh held evidence. */
int ce_neo_entry_take_down(CE_NeoEntry *,const CE_NeoEntryProof *,
                          unsigned epoch,unsigned captured,unsigned held,int fresh);
void ce_neo_entry_poll(CE_NeoEntry *,const CE_NeoEntryProof *,unsigned epoch,
                       unsigned captured,unsigned held,int fresh,
                       const CE_Profile *,const CE_NeoSessionOps *);
#endif
