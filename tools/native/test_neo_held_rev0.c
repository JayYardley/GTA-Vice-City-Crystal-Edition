#include "neo_held_rev0.h"
#include <assert.h>
#include <stdio.h>
int main(void)
{
    short p[23]={0}; unsigned m=0,i;
    const unsigned slots[]={8,9,10,11,18,19,16,4,6,15,14};
    const unsigned bits[]={1,2,4,8,16,32,64,128,256,32,512};
    assert(ce_neo_held_from_pad(p,75,1,&m) && m==0);
    for(i=0;i<11;i++){
        p[slots[i]]=1;
        assert(ce_neo_held_from_pad(p,75,1,&m) && m==bits[i]);
        p[slots[i]]=0;
    }
    p[0]=-75;p[1]=75;
    assert(ce_neo_held_from_pad(p,75,1,&m) && m==0);
    p[0]=-76;p[1]=76;
    assert(ce_neo_held_from_pad(p,75,1,&m) && m==6);
    p[0]=32767;p[1]=-32768;
    assert(ce_neo_held_from_pad(p,75,1,&m) && m==9);
    p[8]=1;p[9]=1;p[10]=1;p[11]=1;p[18]=1;p[15]=1;
    p[16]=1;p[4]=1;p[6]=1;p[14]=1;
    assert(ce_neo_held_from_pad(p,75,1,&m) && m==1023);
    assert(!ce_neo_held_from_pad(p,75,0,&m) && m==1023);
    assert(!ce_neo_held_from_pad(p,-1,1,&m) && m==1023);
    assert(!ce_neo_held_from_pad(p,32768,1,&m) && m==1023);
    assert(!ce_neo_held_from_pad(0,75,1,&m) && m==1023);
    assert(!ce_neo_held_from_pad(p,75,1,0));
    assert(!ce_rev0_neo_sample_held(0,&m) && m==1023);
    puts("PASS: held mask, both cancel inputs, signed axes, neutral and invalid sample");
    return 0;
}
