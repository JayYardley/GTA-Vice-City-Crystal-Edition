#include "neo_primitive_rev0.h"
#include <assert.h>
#include <stdio.h>
static unsigned states[21],original[21],get_count,sets,draws,fail_get,fail_set,fail_restore;
static int get(unsigned k,unsigned *v){get_count++;if(k==fail_get)return 0;*v=states[k];return 1;}
static int set(unsigned k,unsigned v){sets++;states[k]=v;if(k==fail_set){fail_set=0;return 0;}return !(k==fail_restore&&v==original[k]);}
static int rect(unsigned p,const CE_ImVertex *v,unsigned n){
    assert(p==4&&n==4&&v[0].x==5&&v[0].y==7&&v[1].y==20&&v[2].x==30&&v[3].x==30&&v[3].y==20);
    assert(v[2].argb==0xb8101722u&&v[1].rhw==2&&v[0].z==0.25f&&v[3].u==0&&v[3].v==0);draws++;return 1;
}
static int line(const CE_ImVertex *v,unsigned n,unsigned a,unsigned b){
    assert(n==2&&a==0&&b==1&&v[1].x==640&&v[1].y==480&&v[0].argb==0xffffffffu);draws++;return 1;
}
static void restored(void){unsigned i;for(i=0;i<21;i++)assert(states[i]==original[i]);}
int main(void){
    CE_ImScope s={0};CE_ImOps o={get,set,rect,line};unsigned i;
    for(i=0;i<21;i++)states[i]=original[i]=i+100;
    assert(!ce_im_begin(&s,&o,0,480,0.25f,2)&&!get_count);
    fail_get=8;assert(!ce_im_begin(&s,&o,640,480,0.25f,2)&&!sets);restored();fail_get=0;
    fail_set=10;assert(!ce_im_begin(&s,&o,640,480,0.25f,2)&&!s.dirty);restored();
    assert(ce_im_begin(&s,&o,640,480,0.25f,2));assert(!ce_im_begin(&s,&o,640,480,0.25f,2));
    assert(states[1]==0&&states[6]==0&&states[8]==0&&states[10]==5&&states[11]==6&&states[12]==1&&states[20]==1);
    assert(!ce_im_rect(&s,30,7,5,20,0)&&!ce_im_line(&s,0,0,641,480,0)&&!draws);
    assert(ce_im_rect(&s,5,7,30,20,0xb8101722u)&&ce_im_line(&s,0,0,640,480,0xffffffffu)&&draws==2);
    fail_restore=12;assert(!ce_im_end(&s)&&s.dirty&&!s.live);assert(!ce_im_line(&s,0,0,640,480,0));
    assert(!ce_im_begin(&s,&o,640,480,0.25f,2));fail_restore=0;assert(ce_im_end(&s));restored();
    assert(ce_im_end(&s));puts("PASS: primitive layout, blend/state scope, capture failure, partial setter rollback, dirty retry, bounds and nesting");return 0;
}
