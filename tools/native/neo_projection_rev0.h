#ifndef CE_NEO_PROJECTION_REV0_H
#define CE_NEO_PROJECTION_REV0_H
#include "neo_strip_bounds_rev0.h"
/* Diagnostic candidate only. At 0x1e5052, after retail FVF selection,
 * on the owned uncached shape draw, before vertex submission. Caller must
 * prove the same packet, unchanged contents, thread and live device.
 * No hook installed; compare against the actual GPU output before use. */
typedef struct { float left,top,right,bottom; } CE_NeoProjectedBounds;
typedef struct {
    unsigned base,descriptor,device,flags,fvf,words[54];
} CE_NeoProjectionSample;
static inline int ce_proj_read_eq(CE_NeoRead32 r,void *c,unsigned a,unsigned v)
{unsigned q;return r(c,a,&q)&&q==v;}
static inline float ce_proj_float(unsigned u)
{union {unsigned u;float f;} v;v.u=u;return v.f;}
static inline int ce_proj_finite(float f)
{union {unsigned u;float f;} v;v.f=f;return (v.u&0x7f800000u)!=0x7f800000u;}
static inline unsigned ce_proj_address(unsigned dev,unsigned i)
{
    /* D3D transform indices 6, 0, 1; then six viewport fields. */
    return dev+(i<16?0xde0+4*i:i<32?0xc60+4*(i-16):
        i<48?0xca0+4*(i-32):0xee0+4*(i-48));
}
static inline int ce_proj_packet(CE_NeoRead32 r,void *c,const CE_NeoStripBounds *raw,
    const CE_NeoProjectionSample *s)
{
    unsigned count;
    return ce_proj_read_eq(r,c,0x5ab478u,s->base)&&
        ce_proj_read_eq(r,c,0x2cba2cu,s->descriptor)&&
        r(c,s->descriptor,&count)&&(count&0xffffu)==raw->count&&
        ce_proj_read_eq(r,c,s->descriptor+4,raw->packet)&&
        ce_proj_read_eq(r,c,s->descriptor+8,36)&&
        ce_proj_read_eq(r,c,s->descriptor+12,s->flags)&&
        ce_proj_read_eq(r,c,s->descriptor+0x30,4)&&
        ce_proj_read_eq(r,c,s->descriptor+0x38,raw->count)&&
        ce_proj_read_eq(r,c,CE_NEO_STRIP_SCRATCH_PTR_VA,raw->packet)&&
        ce_proj_read_eq(r,c,0x2cb500u,s->fvf)&&
        ce_proj_read_eq(r,c,0x286be8u,s->device);
}
static inline int ce_proj_bounds(const CE_NeoStripBounds *raw,const CE_NeoProjectionSample *s,
    unsigned raster_w,unsigned raster_h,CE_NeoProjectedBounds *out)
{
    float lo[3],hi[3],v[4],q[4],m[16],x,y,w,z;
    CE_NeoProjectedBounds b;
    unsigned i,j,k,corner,stage,vl=s->words[48],vt=s->words[49],
        vw=s->words[50],vh=s->words[51];
    float minz=ce_proj_float(s->words[52]),maxz=ce_proj_float(s->words[53]);
    if(!raster_w||!raster_h||!vw||!vh||vl>=raster_w||vt>=raster_h||
       vw>raster_w-vl||vh>raster_h-vt||!ce_proj_finite(minz)||!ce_proj_finite(maxz)||
       minz<0||maxz>1||minz>maxz)return 0;
    for(i=0;i<3;i++){
        lo[i]=ce_proj_float(raw->min_bits[i]);hi[i]=ce_proj_float(raw->max_bits[i]);
        if(!ce_proj_finite(lo[i])||!ce_proj_finite(hi[i])||lo[i]>hi[i])return 0;
    }
    for(i=0;i<48;i++)if(!ce_proj_finite(ce_proj_float(s->words[i])))return 0;
    /* Linear-fractional extrema over the AABB occur at corners when W
     * is positive throughout. Reject any clipped corner (safe false negative).
     * Geometry envelope only, not exact raster coverage or visibility. */
    for(corner=0;corner<8;corner++){
        for(i=0;i<3;i++)v[i]=(corner&(1u<<i))?hi[i]:lo[i];
        v[3]=1;
        for(stage=0;stage<3;stage++){
            for(i=0;i<16;i++)m[i]=ce_proj_float(s->words[16*stage+i]);
            for(j=0;j<4;j++){
                q[j]=0;for(k=0;k<4;k++)q[j]+=v[k]*m[4*k+j];
                if(!ce_proj_finite(q[j]))return 0;
            }
            for(j=0;j<4;j++)v[j]=q[j];
        }
        w=v[3];z=v[2];
        if(w<=0.000001f||v[0]<-w||v[0]>w||v[1]<-w||v[1]>w||z<0||z>w)return 0;
        x=(float)vl+(v[0]/w+1)*0.5f*(float)vw;
        y=(float)vt+(1-v[1]/w)*0.5f*(float)vh;
        if(!ce_proj_finite(x)||!ce_proj_finite(y))return 0;
        if(!corner){b.left=b.right=x;b.top=b.bottom=y;}
        else {if(x<b.left)b.left=x;if(x>b.right)b.right=x;
              if(y<b.top)b.top=y;
              if(y>b.bottom)b.bottom=y;}
    }
    *out=b;return 1;
}
static inline int ce_rev0_project_strip(CE_NeoRead32 r,void *c,unsigned site,
    const CE_NeoStripBounds *raw,unsigned raster_w,unsigned raster_h,CE_NeoProjectedBounds *out)
{
    CE_NeoProjectionSample s;CE_NeoProjectedBounds b;unsigned i;
    if(!r||!raw||!out||site!=0x1e5052u||
       (raw->site!=0x1ac6bbu&&raw->site!=0x1aca46u)||
       raw->count<2||raw->count>254||(raw->count&1u)||
       (raw->site==0x1ac6bbu&&raw->count!=254)||!raw->packet||(raw->packet&3u)||
       raw->packet>~0u-(raw->count*36u-1u)||
       !r(c,0x5ab478u,&s.base)||(s.base&3u)||s.base>~0u-0x5ac333u)return 0;
    s.descriptor=s.base+0x5ac2f8u;
    if(!r(c,s.descriptor+12,&s.flags)||!r(c,0x286be8u,&s.device)||
       !s.device||(s.device&3u)||s.device>~0u-0xef7u)return 0;
    s.fvf=(s.flags&1u)?0x142u:0x42u;
    if(!ce_proj_packet(r,c,raw,&s))return 0;
    for(i=0;i<54;i++)if(!r(c,ce_proj_address(s.device,i),&s.words[i]))return 0;
    if(!ce_proj_bounds(raw,&s,raster_w,raster_h,&b))return 0;
    for(i=0;i<54;i++)if(!ce_proj_read_eq(r,c,ce_proj_address(s.device,i),s.words[i]))return 0;
    if(!ce_proj_packet(r,c,raw,&s))return 0;
    *out=b;return 1;
}
#endif
