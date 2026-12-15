/* Host-only SVG preview, not linked into the XBE. All guides and menu
 * labels come from the actual controller. Typography/layout are illustrative. */
#include "crystal_config.h"
#include <stdio.h>
#include <string.h>

typedef struct { float pa, unit; unsigned lines; } Preview;
static void line(void *ctx, CE_Guide k, float x, float y, float X, float Y)
{
    Preview *v=ctx;
    static const char *const color[]={"#647182","#3d4a5a","#8b9aaf","#fa91c8","#7ccbd6","#f6d68e"};
    static const float width[]={1,1,1.5f,1.5f,1.5f,3};
    printf("<line x1='%.3f' y1='%.3f' x2='%.3f' y2='%.3f' stroke='%s' stroke-width='%.3f'%s/>\n",x*v->pa,y,X*v->pa,Y,color[k],width[k]*v->unit,k==CE_GUIDE_HUD?" stroke-dasharray='6 4'":"");
    ++v->lines;
}
static void text(float x,float y,float size,const char *color,const char *anchor,const char *s)
{
    printf("<text x='%.2f' y='%.2f' font-family='DejaVu Sans,sans-serif' font-size='%.2f' fill='%s' text-anchor='%s'>%s</text>\n",x,y,size,color,anchor,s);
}
int main(int argc,char **argv)
{
    CE_Profile p;
    CE_Config c;
    Preview v;
    unsigned w=1280,h=720,i;
    CE_VideoMode mode=CE_VIDEO_720P_60;
    int wide=1, guides_only=0;
    const char *mode_name="720p / 16:9";
    float W,H,x,y,pw;
    char values[8][48], info[96];
    if(argc>1) {
        if(!strcmp(argv[1],"480i")) {w=720;h=480;mode=CE_VIDEO_480I_60;wide=0;mode_name="480i / 4:3";}
        else if(!strcmp(argv[1],"480i-wide")) {w=720;h=480;mode=CE_VIDEO_480I_60;mode_name="480i / anamorphic 16:9";}
        else if(!strcmp(argv[1],"576i")) {w=720;h=576;mode=CE_VIDEO_576I_50;wide=0;mode_name="576i / 4:3";}
        else if(!strcmp(argv[1],"480p")) {w=640;h=480;mode=CE_VIDEO_480P_60;wide=0;mode_name="480p / 4:3";}
        else if(strcmp(argv[1],"720p")) return 2;
    }
    if(argc>2) {
        if(!strcmp(argv[2],"guides"))guides_only=1;
        else if(strcmp(argv[2],"last")&&strcmp(argv[2],"hidden")&&strcmp(argv[2],"right"))return 2;
    }
    if(!ce_factory_profile(mode,w,h,wide,0,&p)||!ce_config_open(&c,mode,&p)||ce_config_step(&c,CE_SELECT)!=CE_PREVIEW)return 1;
    if(argc>2 && !strcmp(argv[2],"last"))ce_config_step(&c,CE_UP);
    if(argc>2 && !strcmp(argv[2],"hidden"))ce_config_step(&c,CE_TOGGLE_OVERLAY);
    if(argc>2 && !strcmp(argv[2],"right"))ce_config_step(&c,CE_MOVE_OVERLAY);
    v.pa=c.geometry.pixel_aspect; v.unit=h/480.0f; v.lines=0;
    W=w*v.pa;H=(float)h;
    printf("<svg xmlns='http://www.w3.org/2000/svg' width='%.0f' height='%u' viewBox='0 0 %.3f %u'>\n<rect width='100%%' height='100%%' fill='#101722'/>\n",W,h,W,h);
    ce_config_guides(&c,line,&v);
    if(!guides_only && !c.overlay.hidden) {
        const CE_Overlay *o=&c.overlay;
        float u=o->unit_y,ux=o->unit_x*v.pa,track_y,track_h;
        x=o->panel.left*v.pa; y=o->panel.top; pw=(o->panel.right-o->panel.left)*v.pa;
        printf("<rect x='%.2f' y='%.2f' width='%.2f' height='%.2f' rx='%.2f' fill='#101722' fill-opacity='%.3f' stroke='#667181' stroke-width='%.2f'/>\n",x,y,pw,CE_OVERLAY_HEIGHT*u,3*u,CE_OVERLAY_ALPHA/255.0,u);
        text(x+8*ux,y+13*u,13*u,"#f4a1d0","start",ce_config_title(&c));
        text(x+8*ux,y+24*u,9*u,"#bcd0dc","start",mode_name);
        snprintf(values[0],48,"%.0f%%",c.preview.scale_x*100);
        snprintf(values[1],48,"%.0f%%",c.preview.scale_y*100);
        snprintf(values[2],48,"%.0f px",c.preview.offset_x);
        snprintf(values[3],48,"%.0f px",c.preview.offset_y);
        snprintf(values[4],48,"%.1f%%",c.preview.hud_inset_x*100);
        snprintf(values[5],48,"%.1f%%",c.preview.hud_inset_y*100);
        snprintf(values[6],48,"%s",c.preview.lock_aspect?"On":"Off");
        snprintf(values[7],48,"%s",wide?"16:9":"4:3");
        for(i=o->first;i<o->first+CE_OVERLAY_ROWS;++i) {
            float top=y+(CE_OVERLAY_HEADER+(i-o->first)*CE_OVERLAY_ROW_HEIGHT)*u;
            float yy=top+13*u;
            if(i==c.row) printf("<rect x='%.2f' y='%.2f' width='%.2f' height='%.2f' rx='2' fill='#733d61' fill-opacity='.86'/>\n",x+4*ux,top+u,pw-13*ux,(CE_OVERLAY_ROW_HEIGHT-2)*u);
            text(x+8*ux,yy,11*u,i==c.row?"#ffffff":"#dbe4ed","start",ce_config_label(&c,i));
            if(i<8)text(x+pw-14*ux,yy,11*u,"#ffffff","end",values[i]);
        }
        track_y=y+CE_OVERLAY_HEADER*u; track_h=CE_OVERLAY_ROWS*CE_OVERLAY_ROW_HEIGHT*u;
        printf("<rect x='%.2f' y='%.2f' width='%.2f' height='%.2f' fill='#8593a3' fill-opacity='.40'/>\n",x+pw-6*ux,track_y,3*ux,track_h);
        printf("<rect x='%.2f' y='%.2f' width='%.2f' height='%.2f' fill='#f4a1d0'/>\n",x+pw-6*ux,track_y+track_h*o->first/CE_CAL_ROWS,3*ux,track_h*CE_OVERLAY_ROWS/CE_CAL_ROWS);
        snprintf(info,sizeof info,"%u-%u / %u",o->first+1,o->first+CE_OVERLAY_ROWS,(unsigned)CE_CAL_ROWS);
        text(x+8*ux,y+(CE_OVERLAY_HEIGHT-5)*u,9*u,"#dbe4ed","start",info);
        text(x+pw-8*ux,y+(CE_OVERLAY_HEIGHT-5)*u,9*u,"#dbe4ed","end","Scroll / adjust");
        snprintf(info,sizeof info,"%u x %u output | %.3f pixel aspect",w,h,v.pa);
        text(W/2,H-32*u,10*u,"#a5bbc9","middle",info);
    }
    text(W/2,H-12*v.unit,9*v.unit,"#9aaabd","middle","HOST PREVIEW - NOT AN XBOX CAPTURE");
    puts("</svg>");
    fprintf(stderr,"mode=%s lines=%u physical canvas=%.0fx%u\n",mode_name,v.lines,W,h);
    return v.lines==58?0:1;
}
