#ifndef CE_NEO_SHAPE_BACKING_REV0_H
#define CE_NEO_SHAPE_BACKING_REV0_H
#include "neo_display_objects_rev0.h"
enum { CE_NEO_SHAPE_RECORDS=1, CE_NEO_SHAPE_CACHED=2 };
typedef struct {
    unsigned path, object, flags, cache, frame, callback;
    unsigned owner, list, base, count, index, record, record_flags, brush, geometry;
    unsigned composed[16]; /* raw cache, possibly stale; not output pixels */
} CE_NeoShapeBacking;
/* Read-only, optional diagnostic. Caller owns the live resource and must
 * requalify the root/pair around this sample on the frontend thread.
 * Accepts only an OPEN type-2 candidate. Cached path requires index 0;
 * uncached path requires a valid record index. No indirect calls or writes.
 * Output unchanged on failure; success is NOT a visibility or bounds proof. */
int ce_rev0_shape_backing(CE_NeoRead32,void *,const CE_NeoDisplayObject *,unsigned,CE_NeoShapeBacking *);
#endif
