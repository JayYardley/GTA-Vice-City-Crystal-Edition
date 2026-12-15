/* Boundary fixture: actual candidate sampler, mocked drained root capture
 * and bounded simulated retail memory. Not a live Xbox focus test. */
#include "neo_display_objects_rev0.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define ROOT 0x100u
#define RES 0x200u
#define SCENE 0x300u
#define CHILDREN 0x500u
#define POINTERS 0x520u
#define STATES 0x540u
#define CB 0x1000u
#define PB 0x2000u
#define SB 0x3000u
static unsigned memory[0x4000/4],reads,fail,mutate,captures,change_cursor,change_address,change_bits;
static CE_NeoFocusLabels proof={RES,1,0,0};
static void put(unsigned a,unsigned v){assert(!(a&3)&&a<sizeof(memory));memory[a/4]=v;}
static int read32(void *ctx,unsigned a,unsigned *out)
{
    (void)ctx;
    reads++;
    if(reads==fail||(a&3)||a>=sizeof(memory))return 0;
    *out=memory[a/4]^(reads==mutate?1u:0u)^((captures==2&&a==change_address)?change_bits:0u);return 1;
}
int ce_rev0_display_root_sample(CE_NeoRead32 r,void *ctx,const CE_NeoFocusLabels *p,CE_NeoCursor *o)
{
    (void)r;(void)ctx;captures++;
    if(p!=&proof)return 0;
    *o=(CE_NeoCursor){RES,1,0,ROOT,0x800,45,44,~0u,1,0x410ccccd};
    if(change_cursor&&captures==2)o->current=43;
    return 1;
}
static void list(unsigned p,unsigned base,unsigned stride)
{put(p,base);put(p+4,9);put(p+8,10);put(p+12,stride);}
static void setup(void)
{
    unsigned i,j;
    memset(memory,0,sizeof memory);reads=fail=mutate=captures=change_cursor=change_address=change_bits=0;
    put(ROOT+0x34,~0u);put(ROOT+0x38,~0u);put(ROOT+0x20,SCENE);put(RES+0x24,SCENE);
    put(SCENE,1);put(SCENE+8,4);put(SCENE+0x10,0x3f800000);
    put(SCENE+0xb4,9);put(SCENE+0xb0,CHILDREN);put(ROOT+0x24,POINTERS);put(ROOT+0x2c,STATES);
    list(CHILDREN,CB,0x110);list(POINTERS,PB,4);list(STATES,SB,0xa0);
    for(i=7;i<=8;i++){
        unsigned o=CB+i*0x110,s=SB+i*0xa0;
        put(PB+4*i,o);put(s+4,o);put(o,2);put(o+8,4);
        for(j=0;j<16;j++)put(o+0x10+4*j,j*3+1);
    }
}
static void unchanged(CE_NeoDisplayObjects *out,const CE_NeoDisplayObjects *old)
{assert(!ce_rev0_display_objects(read32,0,&proof,out));assert(!memcmp(out,old,sizeof *out));}
int main(void)
{
    CE_NeoDisplayObjects out,old;
    unsigned i,total;
    setup();assert(ce_rev0_display_objects(read32,0,&proof,&out));total=reads;
    assert(captures==2&&out.count==9&&out.pair[0].object==CB+7*0x110&&out.pair[1].state==SB+8*0xa0);
    assert(out.pair[0].matrix[15]==46&&out.pair[1].flags==4);
    assert(out.scene_type==1&&out.scene_flags==4&&out.scene_matrix[0]==0x3f800000);
    assert(out.pair[0].draw_gate==CE_NEO_GATE_OPEN&&out.pair[1].draw_gate==CE_NEO_GATE_OPEN);
    setup();put(SCENE+8,0);assert(ce_rev0_display_objects(read32,0,&proof,&out));
    assert(out.pair[0].draw_gate==CE_NEO_GATE_BLOCKED&&out.pair[1].draw_gate==CE_NEO_GATE_BLOCKED);
    setup();put(CB+7*0x110+8,2);put(CB+8*0x110+8,6);
    assert(ce_rev0_display_objects(read32,0,&proof,&out));
    assert(out.pair[0].draw_gate==CE_NEO_GATE_BLOCKED&&out.pair[1].draw_gate==CE_NEO_GATE_OPEN);
    for(i=1;i<=4;i++){
        setup();put(CB+7*0x110,i);assert(ce_rev0_display_objects(read32,0,&proof,&out));
        assert(out.pair[0].draw_gate==CE_NEO_GATE_OPEN);
    }
    setup();put(CB+7*0x110,4);put(CB+7*0x110+8,0x01000004);put(CB+8*0x110,5);
    assert(ce_rev0_display_objects(read32,0,&proof,&out));
    assert(out.pair[0].draw_gate==CE_NEO_GATE_BLOCKED&&out.pair[1].draw_gate==CE_NEO_GATE_UNKNOWN);
    memset(&old,0xa5,sizeof old);out=old;
    for(i=1;i<=total;i++){setup();fail=i;unchanged(&out,&old);}
    setup();put(PB+7*4,CB+8*0x110);unchanged(&out,&old);
    setup();put(SB+8*0xa0+4,CB+7*0x110);unchanged(&out,&old);
    setup();put(CHILDREN+12,4);unchanged(&out,&old);
    setup();put(SCENE+8,1);unchanged(&out,&old);
    setup();put(SCENE,2);unchanged(&out,&old);
    setup();put(SCENE+0xb4,8);unchanged(&out,&old);
    setup();put(STATES+8,8);unchanged(&out,&old);
    setup();put(CHILDREN,0xffffff00);unchanged(&out,&old);
    setup();put(ROOT+0x34,0);unchanged(&out,&old);
    setup();change_cursor=1;unchanged(&out,&old);
    setup();change_address=SCENE+8;change_bits=4;unchanged(&out,&old);
    setup();change_address=SCENE+0x10;change_bits=1;unchanged(&out,&old);
    setup();change_address=CB+7*0x110+8;change_bits=4;unchanged(&out,&old);
    /* Last raw matrix read differs between the two captures. */
    setup();mutate=total;unchanged(&out,&old);
    printf("PASS: scene draw gates, %u failed reads, invalid identities, stale cursor/matrix/flags\n",total);
    return 0;
}
