#include "neo_ui_rev0.h"

typedef struct {
    CE_NeoUI *ui;
    const CE_NeoBackend *b;
    float w,h,z,rhw;
    unsigned failed;
} Frame;
static void fail(Frame *f,int dirty)
{
    f->failed=1;
    if(dirty)f->ui->poisoned=1;
}
static int flush(Frame *f)
{
    CE_ImScope *s=&f->ui->im;
    if(s->live&&!ce_im_end(s))fail(f,1);
    if(s->dirty)fail(f,1);
    return !f->failed;
}
static int immediate(Frame *f)
{
    CE_ImScope *s=&f->ui->im;
    if(f->failed)return 0;
    if(s->live)return 1;
    if(!ce_im_begin(s,f->b->im,f->w,f->h,f->z,f->rhw)){
        fail(f,s->dirty!=0);return 0;
    }
    return 1;
}
static int begin(void *ctx){return !((Frame *)ctx)->failed;}
static void end(void *ctx){flush((Frame *)ctx);}
static void fill(void *ctx,CE_Rect r,unsigned argb)
{
    Frame *f=ctx;
    if(immediate(f)&&!ce_im_rect(&f->ui->im,r.left,r.top,r.right,r.bottom,argb))fail(f,0);
}
static void line(void *ctx,CE_Guide kind,float x,float y,float X,float Y)
{
    static const unsigned colors[]={0xffe5edf6u,0x6693b3c9u,0xfff4a1d0u,
                                    0xff79d9d5u,0xfff5d18au,0xffffffffu};
    Frame *f=ctx;
    if((unsigned)kind>=sizeof(colors)/sizeof(colors[0])){fail(f,0);return;}
    if(immediate(f)&&!ce_im_line(&f->ui->im,x,y,X,Y,colors[kind]))fail(f,0);
}
static void text(void *ctx,float x,float y,float ux,float uy,unsigned argb,int right,const char *s)
{
    Frame *f=ctx;int r;
    if(!flush(f))return;
    r=f->b->text(f->b->ctx,x,y,ux,uy,argb,right,s);
    if(r!=CE_NEO_OK)fail(f,r!=CE_NEO_FAILED&&r!=CE_NEO_ABSENT);
}
static int hud(void *ctx,const CE_Profile *p,const CE_Geometry *g)
{
    Frame *f=ctx;int r;
    if(!flush(f)||!f->b->hud)return 0;
    r=f->b->hud(f->b->ctx,p,g);
    if(r==CE_NEO_OK)return 1;
    if(r!=CE_NEO_ABSENT)fail(f,r!=CE_NEO_FAILED);
    return 0;
}
int ce_neo_ui_draw(CE_NeoUI *u,const CE_NeoBackend *b,const CE_Config *c,
                   unsigned w,unsigned h,float z,float rhw)
{
    Frame f;CE_UI draw;int ok;
    if(!u)return CE_NEO_FAILED;
    if(u->busy)return CE_NEO_FAILED;
    if(u->poisoned||u->im.dirty||u->im.live)return CE_NEO_DIRTY;
    if(!c)return CE_NEO_FAILED;
    if(c->page==CE_CLOSED)return CE_NEO_ABSENT;
    if((c->page!=CE_CONFIG&&c->page!=CE_CALIBRATION)||!b||!b->im||!b->text||
       !w||w>4096||!h||h>4096||c->preview.width!=w||c->preview.height!=h||
       !(z>=0&&z<=1&&rhw>=0.000001f&&rhw<=1000000))return CE_NEO_FAILED;
    f.ui=u;f.b=b;f.w=(float)w;f.h=(float)h;f.z=z;f.rhw=rhw;f.failed=0;
    draw.ctx=&f;draw.begin=begin;draw.end=end;draw.fill=fill;draw.text=text;
    draw.line=line;draw.hud_sample=hud;
    u->busy=1;
    ok=ce_ui_draw(c,&draw);
    flush(&f); /* even if the command producer fails before its end callback */
    u->busy=0;
    if(u->poisoned)return CE_NEO_DIRTY;
    return ok&&!f.failed?CE_NEO_OK:CE_NEO_FAILED;
}
