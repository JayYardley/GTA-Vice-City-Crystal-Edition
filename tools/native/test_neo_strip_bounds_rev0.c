#include "neo_strip_bounds_rev0.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned data[254*9],reads,fail,move;
static unsigned scratch_addr=0x5aaa44u; /* independently decoded retail operand */
static int rd(void *ctx,unsigned a,unsigned *v)
{
    (void)ctx;
    if(++reads==fail)return 0;
    if(a==scratch_addr){*v=reads==move?0x2000u:0x1000u;return 1;}
    if(a<0x1000u||(a&3u)||a-0x1000u>=sizeof data)return 0;
    *v=data[(a-0x1000u)/4];return 1;
}
static CE_NeoShapeBacking shape={.path=CE_NEO_SHAPE_RECORDS,.object=4,.flags=4,.record=8,.brush=12,.geometry=16};
static CE_NeoStripBounds out,old;
static void reject(unsigned site,unsigned ptr,unsigned n)
{
    out=old;assert(!ce_rev0_strip_bounds(rd,0,&shape,site,ptr,n,&out));
    assert(!memcmp(&out,&old,sizeof out));
}
int main(void)
{
    unsigned i,total;
    memset(&old,0xa5,sizeof old);
    data[0]=0xc0000000;data[1]=0x40000000;data[2]=0x80000000;
    data[9]=0xbf800000;data[10]=0xc0400000;data[11]=0;
    assert(ce_rev0_strip_bounds(rd,0,&shape,0x1aca46,0x1000,2,&out));
    assert(out.min_bits[0]==0xc0000000&&out.max_bits[0]==0xbf800000);
    assert(out.min_bits[1]==0xc0400000&&out.max_bits[1]==0x40000000);
    assert(out.min_bits[2]==0&&out.max_bits[2]==0);
    reads=0;assert(ce_rev0_strip_bounds(rd,0,&shape,0x1ac6bb,0x1000,254,&out));
    total=reads;assert(total==764);
    for(i=1;i<=total;i++){reads=0;fail=i;reject(0x1ac6bb,0x1000,254);}
    fail=0;scratch_addr=0x5aa544u;reject(0x1aca46,0x1000,2);scratch_addr=0x5aaa44u;
    reads=0;move=total;reject(0x1ac6bb,0x1000,254);move=0;
    data[2]=0x7f800000;reject(0x1aca46,0x1000,2);
    data[2]=0x7fc00000;reject(0x1aca46,0x1000,2);
    data[2]=0xff800000;reject(0x1aca46,0x1000,2);data[2]=0;
    reject(0x1aca46,0xfffffffcu,2);reject(0x1aca46,0x1001,2);
    reject(0x1aca46,0x2000,2);reject(0x1aca46,0x1000,0);
    reject(0x1aca46,0x1000,3);reject(0x1aca46,0x1000,256);
    reject(0x1ac6bb,0x1000,2);reject(0x1aeb00,0x1000,2);
    shape.record_flags=1;reject(0x1aca46,0x1000,2);shape.record_flags=0;
    shape.path=CE_NEO_SHAPE_CACHED;reject(0x1aca46,0x1000,2);shape.path=CE_NEO_SHAPE_RECORDS;
    shape.flags=0;reject(0x1aca46,0x1000,2);
    printf("PASS: raw XYZ, %u individual failed reads, wrong path/site/count, nonfinite, overflow and scratch relocation\n",total);
    return 0;
}
