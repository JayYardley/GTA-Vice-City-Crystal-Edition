#include "neo_projection_rev0.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define DEV 0x100000u
#define DESC 0x5ac2f8u
#define PACK 0x200000u
#define SITE 0x1e5052u
typedef struct { unsigned words[54],calls,fail,change,fvf,flags,packet,primitive,wrong_scratch; } Fixture;
static unsigned bits(float f){union {float f;unsigned u;} x;x.f=f;return x.u;}
static int reader(void *c,unsigned a,unsigned *out)
{
    Fixture *f=c;unsigned i,v;
    if(++f->calls==f->fail)return 0;
    switch(a){
    case 0x5ab478: v=0;break;
    case 0x2cba2c: v=DESC;break;
    case 0x286be8: v=DEV;break;
    case 0x5aaa44: if(f->wrong_scratch)return 0;v=PACK;break;
    case 0x5aa544: if(!f->wrong_scratch)return 0;v=PACK;break;
    case 0x2cb500: v=f->fvf;break;
    case DESC: v=4;break;
    case DESC+4: v=f->packet;break;
    case DESC+8: v=36;break;
    case DESC+12: v=f->flags;break;
    case DESC+0x30: v=f->primitive;break;
    case DESC+0x38: v=4;break;
    default:
        for(i=0;i<54;i++)if(ce_proj_address(DEV,i)==a)break;
        if(i==54)return 0;
        v=f->words[i];break;
    }
    *out=v^(f->calls==f->change?1u:0u);return 1;
}
static void setup(Fixture *f,unsigned w,unsigned h)
{
    unsigned i;memset(f,0,sizeof(*f));f->fvf=0x42;f->packet=PACK;f->primitive=4;
    for(i=0;i<48;i++)if(i%16%5==0)f->words[i]=bits(1);
    f->words[50]=w;f->words[51]=h;f->words[53]=bits(1);
}
static int run(Fixture *f,CE_NeoStripBounds *raw,unsigned w,unsigned h,CE_NeoProjectedBounds *b)
{f->calls=0;return ce_rev0_project_strip(reader,f,SITE,raw,w,h,b);}
static void reject(Fixture *f,CE_NeoStripBounds *r,unsigned w,unsigned h)
{CE_NeoProjectedBounds b={1,2,3,4},before=b;assert(!run(f,r,w,h,&b));assert(!memcmp(&b,&before,sizeof(b)));}
static int near(float a,float b){float d=a-b;return d>-0.001f&&d<0.001f;}
int main(void)
{
    Fixture f;CE_NeoProjectedBounds b;unsigned i,n;
    CE_NeoStripBounds r={0x1aca46,PACK,4,{0,0,0},{0,0,0}};
    static const unsigned modes[][2]={{640,480},{720,480},{720,576},{1280,720},{1920,1080}};
    r.min_bits[0]=bits(-0.5f);r.min_bits[1]=bits(-0.25f);r.min_bits[2]=bits(0.25f);
    r.max_bits[0]=bits(0.5f);r.max_bits[1]=bits(0.25f);r.max_bits[2]=bits(0.5f);
    for(i=0;i<5;i++){
        unsigned w=modes[i][0],h=modes[i][1];setup(&f,w,h);
        assert(run(&f,&r,w,h,&b));assert(near(b.left,w*.25f)&&near(b.right,w*.75f));
        assert(near(b.top,h*.375f)&&near(b.bottom,h*.625f));
    }
    setup(&f,1280,720);f.words[12]=bits(0.25f);f.words[16+0]=bits(0.5f);
    assert(run(&f,&r,1280,720,&b));assert(near(b.left,560)&&near(b.right,880));
    setup(&f,1280,720);f.words[47]=bits(2); /* W=2 */
    assert(run(&f,&r,1280,720,&b));assert(near(b.left,480)&&near(b.right,800));
    setup(&f,640,480);f.words[48]=20;f.words[49]=30;f.words[50]=600;f.words[51]=400;
    f.flags=1;f.fvf=0x142;assert(run(&f,&r,640,480,&b));assert(near(b.left,170)&&near(b.top,180));
    n=f.calls;
    for(i=1;i<=n;i++){f.fail=i;reject(&f,&r,640,480);}f.fail=0;
    for(i=n-64;i<=n;i++){f.change=i;reject(&f,&r,640,480);}f.change=0;
    setup(&f,640,480);f.words[47]=0;reject(&f,&r,640,480);
    setup(&f,640,480);f.words[12]=bits(0.9f);reject(&f,&r,640,480);
    setup(&f,640,480);f.words[0]=0x7fc00000u;reject(&f,&r,640,480);
    setup(&f,640,480);f.words[51]=481;reject(&f,&r,640,480);
    setup(&f,640,480);f.fvf=0x142;reject(&f,&r,640,480);
    setup(&f,640,480);f.packet+=4;reject(&f,&r,640,480);
    setup(&f,640,480);f.wrong_scratch=1;reject(&f,&r,640,480);
    setup(&f,640,480);f.primitive=3;reject(&f,&r,640,480);
    setup(&f,640,480);r.max_bits[0]=0x7f800000u;reject(&f,&r,640,480);
    printf("PASS: five raster sizes, WVP and subviewport, %u failed reads, stale state and clipping.\n",n);
    return 0;
}
