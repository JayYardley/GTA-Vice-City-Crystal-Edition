#include "neo_primitive_rev0.h"
/* Retail Neo states and untextured immediate-mode path. Values are the
 * native 32-bit state payloads, not pointers into Crystal-owned storage. */
static const unsigned ids[]={1,6,8,10,11,12,20};
static const unsigned desired[]={0,0,0,5,6,1,1};
static int bounded(float x,float lo,float hi){return x>=lo && x<=hi;}
int ce_im_end(CE_ImScope *s)
{
    unsigned i;
    if(!s)return 0;
    s->live=0;
    for(i=7;i--;){
        unsigned bit=1u<<i;
        if((s->dirty&bit)&&s->ops->set(ids[i],s->old[i]))s->dirty&=~bit;
    }
    return s->dirty==0;
}
int ce_im_begin(CE_ImScope *s,const CE_ImOps *o,float w,float h,float z,float rhw)
{
    unsigned i;
    if(!s||s->live||s->dirty||!o||!o->get||!o->set||!o->primitive||!o->line||
       !bounded(w,1,4096)||!bounded(h,1,4096)||!bounded(z,0,1)||
       !bounded(rhw,0.000001f,1000000))return 0;
    s->ops=o;s->w=w;s->h=h;s->z=z;s->rhw=rhw;
    for(i=0;i<7;i++)if(!o->get(ids[i],&s->old[i]))return 0;
    for(i=0;i<7;i++){
        if(s->old[i]==desired[i])continue;
        s->dirty|=1u<<i; /* a failed setter may have changed state */
        if(!o->set(ids[i],desired[i])){ce_im_end(s);return 0;}
    }
    s->live=1;return 1;
}
static int point(const CE_ImScope *s,float x,float y)
{return bounded(x,0,s->w)&&bounded(y,0,s->h);}
static void vertex(const CE_ImScope *s,CE_ImVertex *v,float x,float y,unsigned c)
{v->x=x;v->y=y;v->z=s->z;v->rhw=s->rhw;v->argb=c;v->u=v->v=0;}
int ce_im_rect(CE_ImScope *s,float l,float t,float r,float b,unsigned c)
{
    CE_ImVertex v[4];
    if(!s||!s->live||!point(s,l,t)||!point(s,r,b)||l>=r||t>=b)return 0;
    vertex(s,v,l,t,c);vertex(s,v+1,l,b,c);
    vertex(s,v+2,r,t,c);vertex(s,v+3,r,b,c);
    return s->ops->primitive(4,v,4)!=0;
}
int ce_im_line(CE_ImScope *s,float x,float y,float x2,float y2,unsigned c)
{
    CE_ImVertex v[2];
    if(!s||!s->live||!point(s,x,y)||!point(s,x2,y2))return 0;
    vertex(s,v,x,y,c);vertex(s,v+1,x2,y2,c);
    return s->ops->line(v,2,0,1)!=0;
}
