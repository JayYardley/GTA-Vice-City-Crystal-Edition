#include "neo_font_guard_rev0.h"
#define ATLAS_DRAW 0x1a76f0u
#define STACK_DEPTH 0x5aabc0u
#define STACK_TABLE 0x5aab40u
#define WORKSPACE_OFFSET 0x5ab478u
#define WORKSPACE_POINTER 0x5ac2fcu
static int aligned(unsigned v){return v && !(v&3u);}
int ce_rev0_font_encode(const char *s,unsigned short out[CE_NEO_FONT_CAP])
{
    unsigned i,n;unsigned char c;
    if(!s||!out)return 0;
    for(n=0;n<CE_NEO_FONT_CAP;n++){
        c=(unsigned char)s[n];if(!c)break;
        if(c<32||c>126)return 0;
    }
    if(!n||n==CE_NEO_FONT_CAP)return 0;
    for(i=0;i<n;i++)out[i]=(unsigned char)s[i];
    out[n]=0;return 1;
}
static int capture(CE_NeoFontRead read,void *ctx,unsigned font,CE_NeoFontGuard *out)
{
    CE_NeoFontGuard g;unsigned v;
    if(!read||!out||!aligned(font)||font>~0u-0x12cu)return 0;
    g.font=font;
#define READ(a,d) do {if(!read(ctx,(a),&(d)))return 0;} while(0)
    READ(font+0x12cu,v);if(v!=ATLAS_DRAW)return 0;
    READ(STACK_DEPTH,g.depth);if(!g.depth||g.depth>=31)return 0;
    READ(STACK_TABLE+4*g.depth,g.matrix);if(!aligned(g.matrix))return 0;
    READ(WORKSPACE_OFFSET,g.workspace_offset);
    if((g.workspace_offset&3u)||g.workspace_offset>~0u-WORKSPACE_POINTER)return 0;
    READ(WORKSPACE_POINTER+g.workspace_offset,v);if(v)return 0;
    /* No changes between the initial and final observations. */
    READ(STACK_DEPTH,v);if(v!=g.depth)return 0;
    READ(STACK_TABLE+4*g.depth,v);if(v!=g.matrix)return 0;
    READ(WORKSPACE_OFFSET,v);if(v!=g.workspace_offset)return 0;
    READ(font+0x12cu,v);if(v!=ATLAS_DRAW)return 0;
    READ(WORKSPACE_POINTER+g.workspace_offset,v);if(v)return 0;
#undef READ
    *out=g;return 1;
}
int ce_rev0_font_preflight(CE_NeoFontRead read,void *ctx,unsigned font,CE_NeoFontGuard *out)
{return capture(read,ctx,font,out);}
int ce_rev0_font_postflight(CE_NeoFontRead read,void *ctx,const CE_NeoFontGuard *before)
{
    CE_NeoFontGuard after;
    return before&&capture(read,ctx,before->font,&after)&&after.depth==before->depth&&
        after.matrix==before->matrix&&after.workspace_offset==before->workspace_offset;
}
