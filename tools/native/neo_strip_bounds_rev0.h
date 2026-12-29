#ifndef CE_NEO_STRIP_BOUNDS_REV0_H
#define CE_NEO_STRIP_BOUNDS_REV0_H
#include "neo_shape_backing_rev0.h"
/* MOV ECX,[0x5AAA44] at 0x1AC6B4 and 0x1ACA3F, not 0x5AA544. */
#define CE_NEO_STRIP_SCRATCH_PTR_VA 0x5aaa44u
/* Candidate raw XYZ extent, NOT pixel bounds. Only the uncached bit-0-clear
 * shape record's two calls into 0x1D4270 are qualified. Invoke synchronously
 * immediately before the native call, on the owning frontend thread, with
 * the actual current record and arguments, before scratch reuse. Caller
 * must establish root/object/record ownership; this does not create it. */
typedef struct {
    unsigned site, packet, count;
    unsigned min_bits[3], max_bits[3];
} CE_NeoStripBounds;
static inline unsigned ce_neo_float_order(unsigned u)
{
    return (u&0x80000000u)?~u:(u^0x80000000u);
}
static inline int ce_rev0_strip_bounds(CE_NeoRead32 read32,void *ctx,
    const CE_NeoShapeBacking *shape,unsigned site,unsigned packet,
    unsigned count,CE_NeoStripBounds *out)
{
    CE_NeoStripBounds s;
    unsigned i,j,u,live;
    if(!read32||!out||!shape||shape->path!=CE_NEO_SHAPE_RECORDS||
       !shape->object||!(shape->flags&4u)||shape->cache||!shape->record||
       !shape->brush||!shape->geometry||(shape->record_flags&1u)||
       (site!=0x1ac6bbu&&site!=0x1aca46u)||count<2||count>254||(count&1u)||
       (site==0x1ac6bbu&&count!=254)||!packet||(packet&3u)||
       packet>~0u-(count*36u-1u)||!read32(ctx,CE_NEO_STRIP_SCRATCH_PTR_VA,&live)||live!=packet)
        return 0;
    s.site=site;s.packet=packet;s.count=count;
    for(i=0;i<count;i++)for(j=0;j<3;j++){
        if(!read32(ctx,packet+i*36u+j*4u,&u)||(u&0x7f800000u)==0x7f800000u)
            return 0;
        if((u&0x7fffffffu)==0)u=0; /* normalize negative zero */
        if(!i||ce_neo_float_order(u)<ce_neo_float_order(s.min_bits[j]))s.min_bits[j]=u;
        if(!i||ce_neo_float_order(u)>ce_neo_float_order(s.max_bits[j]))s.max_bits[j]=u;
    }
    if(!read32(ctx,CE_NEO_STRIP_SCRATCH_PTR_VA,&live)||live!=packet)return 0;
    *out=s;return 1;
}
#endif
