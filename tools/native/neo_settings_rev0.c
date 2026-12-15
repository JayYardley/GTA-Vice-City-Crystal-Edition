#include "neo_settings_rev0.h"
#define MAIN 0x5a4b68u
#define VTABLE 0x2b2690u
int ce_rev0_settings_capture(CE_NeoRead32 read,void *ctx,
    const CE_NeoSessionProof *candidate,CE_NeoSessionProof *out)
{
    CE_NeoSessionProof p;
    unsigned v;
    if(!read||!candidate||!out)return 0;
    p=*candidate;
    if(p.owner!=MAIN||p.top!=MAIN||!p.resource||!p.generation||!p.layout||
       !p.width||p.width>1920||!p.height||p.height>1080||
       p.mode<CE_VIDEO_480I_60||p.mode>CE_VIDEO_1080I_60)return 0;
#define EXPECT(a,x) do {if(!read(ctx,(a),&v)||v!=(x))return 0;} while(0)
    EXPECT(MAIN,VTABLE);
    EXPECT(MAIN+4,p.resource);
    if(!read(ctx,MAIN+0x4c,&v)||!(v&255u))return 0;
    EXPECT(MAIN+0x6b0,CE_NEO_DISPLAY_PAGE);
    EXPECT(MAIN+0x6b4,CE_NEO_DISPLAY_PAGE);
    /* Rev0 screen globals: width at +0xC, height at +0x8. */
    EXPECT(0x2c090cu,p.width);
    EXPECT(0x2c0908u,p.height);
    EXPECT(MAIN+0x6b0,CE_NEO_DISPLAY_PAGE);
    EXPECT(MAIN+0x6b4,CE_NEO_DISPLAY_PAGE);
    EXPECT(MAIN+4,p.resource);
    if(!read(ctx,MAIN+0x4c,&v)||!(v&255u))return 0;
#undef EXPECT
    p.page=CE_NEO_DISPLAY_PAGE;
    *out=p;return 1;
}
