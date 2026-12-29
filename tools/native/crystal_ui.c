#include "crystal_ui.h"

static void string_copy(char *d,const char *s)
{ while((*d++=*s++)){} }

/* Bounded fixed-point formatting; no CRT sprintf, heap or locale.
 * Inputs come only from the validated controller profile. */
static char *digits(char *out,unsigned n)
{
    char rev[12]; unsigned i=0;
    do {rev[i++]=(char)('0'+n%10u);n/=10u;}while(n);
    while(i)*out++=rev[--i];
    *out=0;return out;
}
static void number(char *out,float value,unsigned decimals,const char *suffix)
{
    unsigned factor=decimals==3?1000u:decimals==1?10u:1u,n,frac,i;
    if(value<0){*out++='-';value=-value;}
    n=(unsigned)(value*(float)factor+.5f);
    out=digits(out,n/factor);
    if(decimals){
        *out++='.';frac=n%factor;
        for(i=factor/10u;i;i/=10u)*out++=(char)('0'+(frac/i)%10u);
    }
    string_copy(out,suffix);
}
static void value(const CE_Config *c,unsigned row,char out[32])
{
    const CE_Profile *p=&c->preview;
    out[0]=0;
    switch(row){
    case CE_SCALE_X:number(out,p->scale_x*100,1,"%");break;
    case CE_SCALE_Y:number(out,p->scale_y*100,1,"%");break;
    case CE_OFFSET_X:number(out,p->offset_x,0," px");break;
    case CE_OFFSET_Y:number(out,p->offset_y,0," px");break;
    case CE_HUD_X:number(out,p->hud_inset_x*100,1,"%");break;
    case CE_HUD_Y:number(out,p->hud_inset_y*100,1,"%");break;
    case CE_ASPECT_LOCK:string_copy(out,p->lock_aspect?"On":"Off");break;
    case CE_DISPLAY_ASPECT:number(out,p->display_aspect,3,":1");break;
    default:break;
    }
}
static const char *mode_name(CE_VideoMode m)
{
    switch(m){
    case CE_VIDEO_480I_60:return "480i / 60 Hz";
    case CE_VIDEO_576I_50:return "576i / 50 Hz";
    case CE_VIDEO_480P_60:return "480p / 60 Hz";
    case CE_VIDEO_720P_60:return "720p / 60 Hz";
    case CE_VIDEO_1080I_60:return "1080i / experimental";
    default:return "Unknown mode";
    }
}
static void rect(const CE_UI *ui,float x,float y,float w,float h,unsigned color)
{
    CE_Rect r={x,y,x+w,y+h};ui->fill(ui->ctx,r,color);
}
static void label(const CE_UI *ui,const CE_Overlay *o,float x,float y,
                  float size,unsigned color,int right,const char *s)
{
    ui->text(ui->ctx,x,y,size*o->unit_x,size*o->unit_y,color,right,s);
}
const char *ce_settings_extension_label(void){return "Crystal Config";}

int ce_ui_draw(const CE_Config *c,const CE_UI *ui)
{
    const CE_Overlay *o;
    float x,y,w,u,v,top,track,thumb;
    unsigned i,n,first,count;
    char buf[32];
    if(!c||!ui||c->page==CE_CLOSED||!ui->begin||!ui->end||
       !ui->fill||!ui->text||!ui->line)return 0;
    count=ce_config_row_count(c);
    if(!count||c->row>=count)return 0;
    n=ce_config_visible_rows(count);
    first=ce_config_first_visible(count,c->row,c->overlay.first);
    if(!ui->begin(ui->ctx))return 0;
    o=&c->overlay;u=o->unit_x;v=o->unit_y;
    x=o->panel.left;y=o->panel.top;w=o->panel.right-x;
    if(c->page==CE_CALIBRATION){
        int real=ui->hud_sample&&ui->hud_sample(ui->ctx,&c->preview,&c->geometry);
        ce_config_guides(c,ui->line,ui->ctx);
        if(o->hidden){ui->end(ui->ctx);return 1;}
        /* Keep missing-art status in the navigation layer, not at a fake HUD position. */
        rect(ui,x,y,w,CE_OVERLAY_HEIGHT*v,0xb8101722u);
        label(ui,o,x+8*u,y+13*v,13,0xfff4a1d0u,0,ce_config_title(c));
        label(ui,o,x+8*u,y+24*v,9,0xffbcd0dcu,0,mode_name(c->mode));
        for(i=0;i<n;i++){
            unsigned row=first+i;
            top=y+(CE_OVERLAY_HEADER+i*CE_OVERLAY_ROW_HEIGHT)*v;
            if(row==c->row)rect(ui,x+4*u,top+v,w-13*u,(CE_OVERLAY_ROW_HEIGHT-2)*v,0xe0733d61u);
            label(ui,o,x+8*u,top+13*v,11,row==c->row?0xffffffffu:0xffdbe4edu,0,ce_config_label(c,row));
            value(c,row,buf);
            if(buf[0])label(ui,o,x+w-14*u,top+13*v,11,0xffffffffu,1,buf);
        }
        label(ui,o,x+8*u,y+(CE_OVERLAY_HEIGHT-5)*v,9,0xffdbe4edu,0,
              c->apply_failed?"Apply failed - retry":real?"Scroll / adjust":"HUD assets unavailable");
    }else{
        rect(ui,x,y,w,(CE_OVERLAY_HEADER+n*CE_OVERLAY_ROW_HEIGHT+CE_OVERLAY_FOOTER)*v,0xb8101722u);
        label(ui,o,x+8*u,y+17*v,13,0xfff4a1d0u,0,ce_config_title(c));
        for(i=0;i<n;i++){
            unsigned row=first+i;
            top=y+(CE_OVERLAY_HEADER+i*CE_OVERLAY_ROW_HEIGHT)*v;
            if(row==c->row)rect(ui,x+4*u,top+v,w-(count>n?13:8)*u,(CE_OVERLAY_ROW_HEIGHT-2)*v,0xe0733d61u);
            const char *vtext=ce_config_root_value(c,row);
            label(ui,o,x+8*u,top+13*v,11,row==c->row?0xffffffffu:0xffdbe4edu,0,ce_config_label(c,row));
            if(vtext)label(ui,o,x+w-(count>n?14:9)*u,top+13*v,10,0xffffffffu,1,vtext);
        }
        if(c->radar_failed)label(ui,o,x+8*u,y+(CE_OVERLAY_HEADER+n*CE_OVERLAY_ROW_HEIGHT+CE_OVERLAY_FOOTER-5)*v,9,0xffdbe4edu,0,"Radar change failed");
    }
    if(count>n){
        track=n*CE_OVERLAY_ROW_HEIGHT*v;
        thumb=track*n/count;
        top=y+CE_OVERLAY_HEADER*v;
        rect(ui,x+w-6*u,top,3*u,track,0x668593a3u);
        rect(ui,x+w-6*u,top+track*first/count,3*u,thumb,0xfff4a1d0u);
    }
    ui->end(ui->ctx);return 1;
}
