#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "neo_display_text_rev0.h"
#define BASE 0x10000u
#define RES 0x8000u
#define ROOT 0x9000u
#define HB 0x30000u
#define RB 0x31000u
#define STEP 0x110u
static unsigned char mem[0x40000];
static unsigned hud;
static void put(unsigned a,unsigned v){assert(a+4<=sizeof mem);memcpy(mem+a,&v,4);}
static int read32(void *c,unsigned a,unsigned *v){(void)c;if(a==0x5a5218||a==0x5a521c){*v=6;return 1;}if(a==0x440e78){*v=hud<<16;return 1;}if(a&3u||a>sizeof mem-4)return 0;memcpy(v,mem+a,4);return 1;}
static void group(unsigned obj,unsigned list,unsigned count,unsigned base){put(obj,1);put(obj+0xb0,list);put(obj+0xb4,count);put(list,base);put(list+4,count);put(list+8,count);put(list+12,STEP);}
static void text(unsigned obj,unsigned p,const char *s){unsigned i;put(obj,4);put(obj+0xb0,p);put(obj+0xb4,0x4000);put(obj+0xc0,0x4010);put(0x4014,0x4020);for(i=0;;i++){mem[p+i*2]=(unsigned char)s[i];mem[p+i*2+1]=0;if(!s[i])break;}}
static const unsigned short *orig(const CE_NeoTextMap *m,unsigned i){return (const unsigned short *)(uintptr_t)m->slot[i].original;}
static int same(const unsigned short *s,const char *a){while(*s&&*s==(unsigned char)*a){s++;a++;}return *s==0&&*a==0;}
int main(void){
    CE_NeoTextMap m,old;unsigned i,j;
    static const unsigned idx[]={303,304,310,311};
    static const char *const label[]={"radar mode","hud mode","radar mode","hud mode"};
    static const char *const hv[]={"on","on","off","off"};
    static const char *const rv[]={"map & blips","map & blips","blips only","blips only","off","off"};
    put(RES+0x24,ROOT);group(ROOT,0x9200,344,BASE);
    group(BASE+305*STEP,0x9100,4,HB);group(BASE+306*STEP,0x9120,6,RB);
    for(i=0;i<4;i++)text(BASE+idx[i]*STEP,0x2000+i*64,label[i]);
    for(i=0;i<4;i++)text(HB+i*STEP,0x2100+i*64,hv[i]);
    for(i=0;i<6;i++)text(RB+i*STEP,0x2200+i*64,rv[i]);
    assert(ce_rev0_display_text_prepare(read32,0,RES,1,&m));old=m;
    assert(ce_rev0_display_text_substitute(m.slot[0].object,orig(&m,0))==orig(&m,0));
    for(j=0;j<2;j++){
        hud=j;assert(ce_rev0_display_text_begin(read32,0,&m,RES,1));
        assert(!ce_rev0_display_text_begin(read32,0,&m,RES,1));
        for(i=0;i<14;i++)assert(same(ce_rev0_display_text_substitute(m.slot[i].object,orig(&m,i)),
            i<4?((i&1)?"CRYSTAL CONFIG":"HUD MODE"):i<8?"":j?"ON":"OFF"));
        assert(ce_rev0_display_text_end()==15);
    }
    assert(!ce_rev0_display_text_begin(read32,0,&m,RES,2));
    assert(!ce_rev0_display_text_begin(read32,0,&m,RES+4,1));
    assert(ce_rev0_display_text_begin(read32,0,&m,RES,1));
    assert(ce_rev0_display_text_substitute(m.slot[0].object,orig(&m,1))==orig(&m,1));
    assert(!ce_rev0_display_text_end());
    assert(ce_rev0_display_text_begin(read32,0,&m,RES,1));
    assert(ce_rev0_display_text_substitute(0x1234,orig(&m,0))==orig(&m,0));
    assert(!ce_rev0_display_text_end());
    for(i=0;i<14;i++){
        unsigned a=m.slot[i].object+0xb0,v;assert(read32(0,a,&v));put(a,0);
        assert(!ce_rev0_display_text_prepare(read32,0,RES,1,&m));
        assert(!memcmp(&m,&old,sizeof m));assert(!ce_rev0_display_text_begin(read32,0,&m,RES,1));put(a,v);
    }
    hud=2;assert(!ce_rev0_display_text_begin(read32,0,&m,RES,1));
    puts("native text substitution: PASS (mocked retail memory; no Xbox execution)");return 0;
}
