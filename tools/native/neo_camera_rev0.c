#include "neo_camera_rev0.h"
#define MAIN 0x5a4b68u
#define VTABLE 0x2b2690u
#define GAME_CAMERA 0x3c70e8u
#define NEO_CAMERA 0x5aacd4u
static int aligned_ptr(unsigned p,unsigned max_offset)
{return p && !(p&3u) && p<=~0u-max_offset;}
static float as_float(unsigned u){union {unsigned u;float f;} v;v.u=u;return v.f;}
int ce_rev0_camera_capture(CE_NeoRead32 read,void *ctx,const CE_NeoCameraProof *p,CE_NeoCameraSample *out)
{
    static const unsigned engine_words[]={0x5ac2c0u,0x5ac2e0u,0x5ac2e4u,0x5ac2e8u,0x5ac2f0u};
    CE_NeoCameraSample s;
    unsigned v,cam,raster,i;
    float near_plane;
    if(!read||!p||!out||p->owner!=MAIN||p->top!=MAIN||!p->resource||
       !p->width||p->width>4096||!p->height||p->height>4096)return 0;
#define READ(a,d) do {if(!read(ctx,(a),&(d)))return 0;} while(0)
    READ(MAIN,v);if(v!=VTABLE)return 0;
    READ(MAIN+4,v);if(v!=p->resource)return 0;
    READ(MAIN+0x4c,v);if(!(v&255u))return 0;
    for(i=0;i<sizeof(engine_words)/sizeof(engine_words[0]);i++){
        READ(engine_words[i],v);if(!v)return 0;
    }
    READ(GAME_CAMERA,cam);if(!aligned_ptr(cam,0x80))return 0;
    READ(NEO_CAMERA,v);if(v!=cam)return 0;
    READ(cam+0x60,raster);if(!aligned_ptr(raster,0x10))return 0;
    READ(raster+0x0c,s.width);READ(raster+0x10,s.height);
    if(s.width!=p->width||s.height!=p->height)return 0;
    /* Width/height order matches the recorded Rev0 R01 video map. */
    READ(0x2c090cu,v);if(v!=s.width)return 0;
    READ(0x2c0908u,v);if(v!=s.height)return 0;
    READ(0x5ac2d8u,v);s.z=as_float(v); /* same word as 0x1ce470 */
    READ(cam+0x80,v);near_plane=as_float(v);
    if(!(s.z>=0&&s.z<=1&&near_plane>=0.000001f&&near_plane<=1000000.0f))return 0;
    s.rhw=1.0f/near_plane;
    if(!(s.rhw>=0.000001f&&s.rhw<=1000000.0f))return 0;
    READ(GAME_CAMERA,v);if(v!=cam)return 0;
    READ(NEO_CAMERA,v);if(v!=cam)return 0;
    READ(cam+0x60,v);if(v!=raster)return 0;
    READ(MAIN+4,v);if(v!=p->resource)return 0;
    READ(MAIN+0x4c,v);if(!(v&255u))return 0;
#undef READ
    *out=s;return 1;
}
#if defined(__i386__)
static int native_read(void *ctx,unsigned address,unsigned *value)
{(void)ctx;*value=*(volatile const unsigned *)address;return 1;}
int ce_rev0_camera_capture_native(const CE_NeoCameraProof *p,CE_NeoCameraSample *out)
{return ce_rev0_camera_capture(native_read,0,p,out);}
#endif
