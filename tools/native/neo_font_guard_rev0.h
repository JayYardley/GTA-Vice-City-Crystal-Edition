#ifndef CE_NEO_FONT_GUARD_REV0_H
#define CE_NEO_FONT_GUARD_REV0_H
/* Source-only. Reader and object lifetime must be qualified by the owner.
 * No raw memory access, font allocation, or native draw is performed here. */
typedef int (*CE_NeoFontRead)(void *,unsigned,unsigned *);
#define CE_NEO_FONT_CAP 64u
/* Only the atlas renderer is accepted, not arbitrary font virtual methods. */
typedef struct { unsigned font,depth,matrix,workspace_offset; } CE_NeoFontGuard;
/* Printable ASCII labels only, zero-terminated 16-bit code units. Reject
 * rather than silently truncate. On failure output is unchanged. */
int ce_rev0_font_encode(const char *,unsigned short out[CE_NEO_FONT_CAP]);
/* Caller supplies a live, owned font and executes inside a proven Neo draw.
 * Zero means not eligible. A successful preflight is NOT a lifetime proof. */
int ce_rev0_font_preflight(CE_NeoFontRead,void *,unsigned,CE_NeoFontGuard *);
/* After a native call, failure means dirty/unknown: stop the overlay, do
 * not try to pop a stack or clear a shared batch. This checks structural
 * invariants only; texture/state/matrix contents need separate restoration. */
int ce_rev0_font_postflight(CE_NeoFontRead,void *,const CE_NeoFontGuard *);
#endif
