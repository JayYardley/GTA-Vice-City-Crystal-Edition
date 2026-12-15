#include "neo_shape_backing_rev0.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned memory[0x1000/4],reads,fail,mutate;
static CE_NeoDisplayObject obj;
static void put(unsigned a,unsigned v){assert(!(a&3)&&a<sizeof memory);memory[a/4]=v;}
static int read32(void *ctx,unsigned a,unsigned *v)
{
    (void)ctx;reads++;
    if(reads==fail||(a&3)||a>=sizeof memory)return 0;
    *v=memory[a/4]^(reads==mutate?1u:0u);return 1;
}
static void setup(unsigned cached)
{
    unsigned i;
    memset(memory,0,sizeof memory);memset(&obj,0,sizeof obj);reads=fail=mutate=0;
    obj.object=0x100;obj.type_word=2;obj.flags=4;obj.draw_gate=CE_NEO_GATE_OPEN;
    put(0x100,2);put(0x108,4);
    for(i=0;i<16;i++){obj.matrix[i]=i;put(0x110+4*i,i);put(0x150+4*i,i+100);}
    if(cached){put(0x1b8,0x200);put(0x204,0x300);put(0x248,0x12345);}
    else{put(0x1b0,0x200);put(0x200,0x300);put(0x300,0x400);put(0x304,2);put(0x308,3);put(0x30c,12);
        put(0x400,0);put(0x404,0x600);put(0x408,0x700);put(0x40c,1);put(0x410,0x800);put(0x414,0x900);}
}
static void reject(CE_NeoShapeBacking *out,const CE_NeoShapeBacking *old,unsigned index)
{assert(!ce_rev0_shape_backing(read32,0,&obj,index,out));assert(!memcmp(out,old,sizeof *out));}
int main(void)
{
    CE_NeoShapeBacking out,old;
    unsigned i,j,total[2];
    memset(&old,0xa5,sizeof old);
    for(j=0;j<2;j++){
        setup(j);assert(ce_rev0_shape_backing(read32,0,&obj,0,&out));total[j]=reads;
        assert(out.path==(j?CE_NEO_SHAPE_CACHED:CE_NEO_SHAPE_RECORDS)&&out.composed[15]==115);
        if(j)assert(out.frame==0x300&&out.callback==0x12345&&!out.list);
        else assert(out.count==2&&out.record==0x400&&out.geometry==0x700&&!out.cache);
        out=old;
        for(i=1;i<=total[j];i++){setup(j);fail=i;reject(&out,&old,0);}
        setup(j);mutate=total[j];reject(&out,&old,0);
    }
    setup(0);assert(ce_rev0_shape_backing(read32,0,&obj,1,&out)&&out.record==0x40c&&out.record_flags==1&&out.brush==0x800);
    out=old;setup(0);reject(&out,&old,2);
    setup(1);reject(&out,&old,1);
    setup(0);put(0x30c,4);reject(&out,&old,0);
    setup(0);put(0x300,0xfffffff0);reject(&out,&old,0);
    setup(0);put(0x308,1);reject(&out,&old,0);
    setup(0);put(0x408,0);reject(&out,&old,0);
    setup(0);put(0x110,100);reject(&out,&old,0);
    setup(1);put(0x248,0);reject(&out,&old,0);
    setup(1);obj.draw_gate=CE_NEO_GATE_BLOCKED;reject(&out,&old,0);
    setup(1);obj.type_word=3;reject(&out,&old,0);
    printf("PASS: cached/record paths, %u failed reads, stale samples and malformed backing\n",total[0]+total[1]);
    return 0;
}
