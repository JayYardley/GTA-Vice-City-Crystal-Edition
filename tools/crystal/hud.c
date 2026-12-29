/* Crystal HUD restyle: digits and icons patched into font1, weapon box rim, crosshair, player arrow, help box rim.
   Included by radar.c. Art in hud_atlas.h (hud_art.py).
   Sprites stand aside for a mod pack that ships models\hud.txd, the font patch for one that ships models\fonts.txd. */
#include "hud_atlas.h"

#define RwRasterLock    ((u8 *(*)(void *, int, int))0x1D4BA0)
#define RwRasterUnlock  ((void *(*)(void *))0x1D4970)
#define FONT1_TEXTURE   (*(u8 **volatile *)0x518670)   /* the font1 sprite: texture, whose first field is the raster */
#define RASTER_EXT      (*(volatile int *)0x5AB470)
#define SCREEN_W        (*(volatile int *)0x2C0904)
#define SCREEN_H        (*(volatile int *)0x2C0908)

/* what the stubs leave on the stack */
struct frame { u8 fpu[108]; u8 xmm[128]; u32 edi, esi, ebp, esp, ebx, edx, ecx, eax, flags, ret, arg[8]; };

#define HUD_WPN __attribute__((section(".wpn.text")))   /* the radar's own area is full */

static struct art rim, cross, arrow, helpbox;
static int sprites;                              /* 0 not tried, 1 ok, -1 failed */
static float cross_rect[4];
unsigned char __attribute__((used)) help_flag;

/* separate from the rest: the shoulder view's crosshair is new, so it is drawn even with a mod pack's hud.txd */
static int cross_ready(void)
{
    static int made;
    if (!made) made = make(&cross, cross_art, CROSS_W, CROSS_H) ? 1 : -1;
    return made == 1;
}

static int hud_ready(void)
{
    if (!ours()) return 0;
    if (!sprites)
        sprites = make(&rim, rim_art, RIM_W, RIM_H) && cross_ready()
               && make(&arrow, arrow_art, ARROW_W, ARROW_H) && make(&helpbox, helpbox_art, HELPBOX_W, HELPBOX_H) ? 1 : -1;
    return sprites == 1;
}

/* ---------------------------------------------------------------- font1: after the game loaded it */
void __attribute__((used)) hud_font(struct frame *f)
{
    static const char name[] = "D:\\models\\fonts.txd";
    char path[0x118];
    u8 *tex, *ras, *p;
    int i, j;
    (void)f;
    for (i = 0; i < (int)sizeof name; i++) path[i] = name[i];
    if (PackRedirect(path)) return;
    tex = (u8 *)FONT1_TEXTURE;
    if (!tex) return;
    ras = *(u8 **)tex;
    /* only the game's own layout: 512x512 DXT5 */
    if (!ras || *(int *)(ras + 0xC) != 512 || *(int *)(ras + 0x10) != 512 || ras[RASTER_EXT + 0x11] != 0x0F) return;
    p = RwRasterLock(ras, 0, 1);
    if (!p) return;
    for (i = 0; i < FONT_BLOCKS; i++) {
        const u8 *s = font_art + i * 18;
        u8 *d = p + 16 * (s[0] | s[1] << 8);
        for (j = 0; j < 16; j++) d[j] = s[2 + j];
    }
    RwRasterUnlock(ras);
}

static void quad(float x1, float y1, float x2, float y2, float u1, float v1, float u2, float v2, u32 colour)
{
    vertex(0, x1, y1, colour, u1, v1);
    vertex(1, x2, y1, colour, u2, v1);
    vertex(2, x2, y2, colour, u2, v2);
    vertex(3, x1, y2, colour, u1, v2);
    Im2DDraw(7, VERTS, 4);
}

/* ---------------------------------------------------------------- weapon box: drawn over the icon, under the ammo */
HUD_WPN static void weapon_rim(float x1, float y1, float w, float h)
{
    float ox, oy;
    if (w < 8.0f || h < 8.0f || !hud_ready()) return;
    ox = x1 - w / 96.0f;
    oy = y1 - h / 96.0f;
    RwRenderStateSet(9, 2);
    RwRenderStateSet(1, (int)rim.raster);
    quad(ox, oy, ox + w * (100.0f / 96.0f), oy + h * (100.0f / 96.0f), 0, 0, 1, 1, 0xFFFFFFFFu);
}

static float as_float(u32 bits)
{
    union { u32 u; float f; } x;
    x.u = bits;
    return x.f;
}

#include "wpn.c"

HUD_WPN void __attribute__((used)) rim_rect(struct frame *f)
{
    const float *r = (const float *)f->ret;           /* the stub keeps the icon's rect where ret would be */
    float x1 = r[0] < r[2] ? r[0] : r[2], x2 = r[0] < r[2] ? r[2] : r[0];
    float y1 = r[1] < r[3] ? r[1] : r[3], y2 = r[1] < r[3] ? r[3] : r[1];
    if (wpn_done) { wpn_done = 0; return; }
    weapon_rim(x1, y1, x2 - x1, y2 - y1);
}

HUD_WPN void __attribute__((used)) rim_xlu(struct frame *f)
{
    float hw = as_float(f->arg[2]), hh = as_float(f->arg[3]);
    float cx = F32(0x600F78), bottom = F32(0x600F7C); /* left there by the ammo-centring stub */
    if (wpn_done) { wpn_done = 0; return; }
    weapon_rim(cx - hw, bottom - 2.0f * hh, 2.0f * hw, 2.0f * hh);
}

/* the calibration screen's sample weapon: the same frame the game gets, over the same real icon */
HUD_WPN void __attribute__((used)) cal_rim(struct frame *f)
{
    const float *r = (const float *)(f->ebp - 0x114);   /* x, y, w, h of the sample icon */
    u8 **tex = *(u8 ***)0x519A58;                     /* the fist, which is what the sample shows */
    struct art *a = hud_ready() && tex ? wpn_copy(*tex) : 0;
    weapon_rim(r[0], r[1], r[2], r[3]);
    if (!a) return;
    RwRenderStateSet(1, (int)a->raster);
    quad(r[0], r[1], r[0] + r[2], r[1] + r[3], 0, 0, 1, 1, 0xFFFFFFFFu);
}

/* ---------------------------------------------------------------- reticle: the game's, a dot or the crystal ring */
#define RETICLE    (*(volatile u8 *)0x670F0D)             /* 0 the game's, 1 dot, 2 crystal (Crystal Config > Screen) */

static void flat(float cx, float cy, float w, float h, u32 colour)
{
    quad(cx - w, cy - h, cx + w, cy + h, 0, 0, 0, 0, colour);
}

/* a small round-cornered dot, light on a dark edge */
static void __attribute__((noinline)) dot(float cx, float cy, u32 a)
{
    float u = (float)SCREEN_H / 480.0f;
    RwRenderStateSet(9, 2);
    RwRenderStateSet(1, 0);
    RwRenderStateSet(12, 1);
    u32 edge = (170u * a / 255u) << 24, core = (235u * a / 255u) << 24 | 0xE8E6E0u;
    flat(cx, cy, 2.0f * u, 3.5f * u, edge);
    flat(cx, cy, 3.5f * u, 2.0f * u, edge);
    flat(cx, cy, 1.25f * u, 2.5f * u, core);
    flat(cx, cy, 2.5f * u, 1.25f * u, core);
}

/* the game's own sight, the sprite its first-person rifle view draws, at the size it draws it */
static void __attribute__((noinline)) stock_reticle(float cx, float cy)
{
    static const u32 white = 0xFFFFFFFFu;
    static const u32 uv[7] = { 0, 0x3F800000, 0, 0, 0x3F800000, 0x3F800000, 0x3F800000 };
    float s_ = (float)SCREEN_H * (32.0f / 480.0f);
    float rect[4];
    const float *r = rect;
    u32 colour = (u32)&white, f = 0x125193;
    rect[0] = cx - s_; rect[1] = cy + s_; rect[2] = cx + s_; rect[3] = cy - s_;      /* left, bottom, right, top */
    RwRenderStateSet(9, 2);
    RwRenderStateSet(10, 5);
    RwRenderStateSet(11, 6);
    RwRenderStateSet(12, 1);
    __asm__ volatile("pushl 24(%3)\n pushl 20(%3)\n pushl 16(%3)\n pushl 12(%3)\n pushl 8(%3)\n pushl 4(%3)\n"
                     " pushl 0(%3)\n pushl $0x519B58\n call *%1"                    /* it takes its arguments off */
                     : "+c"(colour), "+d"(f), "+a"(r) : "S"(uv) : "memory", "cc");
}

/* ---------------------------------------------------------------- crosshair and player arrow: swap the sprite */
void __attribute__((used)) cross_prep(struct frame *f)
{
    const float *r = (const float *)f->eax;
    const u8 *col = (const u8 *)f->ecx;               /* the game's colour: r, g, b, a */
    float mx, my, size, x, y, u1, u2, v2;
    int i, n;
    if (!RETICLE) return;                                             /* the game's own */
    mx = (r[0] + r[2]) * 0.5f;
    my = (r[1] + r[3]) * 0.5f;
    if (RETICLE == 1) {
        dot(mx, my, 255);
        for (i = 0; i < 4; i++) cross_rect[i] = i & 1 ? my : mx;
        f->eax = (u32)cross_rect;
        return;
    }
    if (!hud_ready()) return;
    size = (r[2] > r[0] ? r[2] - r[0] : r[0] - r[2]) * 0.75f;      /* 96 px of the game's sight -> 72 px of ours */
    /* the two usual sizes have art of their own, drawn texel for pixel; anything else scales the large one */
    if (size > 46.5f && size < 49.5f) { n = 48; u1 = 76.0f / 128.0f; u2 = 124.0f / 128.0f; v2 = 48.0f / 128.0f; }
    else                              { n = 72; u1 = 0.0f; u2 = 72.0f / 128.0f; v2 = 72.0f / 128.0f;
                                        if (size < 70.5f || size > 73.5f) n = 0; }
    if (n) size = (float)n;
    x = mx - size * 0.5f;
    y = my - size * 0.5f;
    if (n) {                                          /* whole pixels; Direct3D 8 puts pixel centres on integers */
        x = (float)(int)(x + 0.5f) - 0.5f;
        y = (float)(int)(y + 0.5f) - 0.5f;
    }
    RwRenderStateSet(9, 2);
    RwRenderStateSet(1, (int)cross.raster);
    quad(x, y, x + size, y + size, u1, 0.0f, u2, v2,
         (u32)col[3] << 24 | (u32)col[0] << 16 | (u32)col[1] << 8 | col[2]);
    for (i = 0; i < 4; i++) cross_rect[i] = i & 1 ? my : mx;       /* the game's own quad shrinks to nothing */
    f->eax = (u32)cross_rect;
    f->arg[0] = (u32)&cross.tex;
}

/* over-the-shoulder view (ots.c): the game draws no sight in the follow camera, so it is drawn here, mid-screen */
void __attribute__((used)) ots_cross(struct frame *f)
{
    int n;
    float x, y, size, u1, u2, v2;
    (void)f;
    if (*(volatile u8 *)0x670F18) {                   /* where the drive-by is pointing (carcam.c) */
        RwRenderStateSet(6, 0);
        RwRenderStateSet(8, 0);
        dot((float)SCREEN_W * 0.5f * (1.0f + *(volatile float *)0x670F10), (float)SCREEN_H * 0.5f * (1.0f - *(volatile float *)0x670F14),
            *(volatile u8 *)0x670F18);
        RwRenderStateSet(6, 1);
        RwRenderStateSet(8, 1);
    }
    if (*(volatile u8 *)0x600F58 != 2 || (RETICLE == 2 && !cross_ready())) return;
    RwRenderStateSet(6, 0);
    RwRenderStateSet(8, 0);
    RwRenderStateSet(12, 1);
    if (RETICLE != 2) {
        if (RETICLE == 1) dot((float)(SCREEN_W / 2) - 0.5f, (float)(SCREEN_H / 2) - 0.5f, 255);
        else stock_reticle((float)(SCREEN_W / 2), (float)(SCREEN_H / 2));
        RwRenderStateSet(1, 0);
        RwRenderStateSet(6, 1);
        RwRenderStateSet(8, 1);
        return;
    }
    if (SCREEN_H >= 700) { n = 72; u1 = 0.0f; u2 = 72.0f / 128.0f; v2 = 72.0f / 128.0f; }
    else                 { n = 48; u1 = 76.0f / 128.0f; u2 = 124.0f / 128.0f; v2 = 48.0f / 128.0f; }
    size = (float)n;
    x = (float)((SCREEN_W - n) / 2) - 0.5f;
    y = (float)((SCREEN_H - n) / 2) - 0.5f;
    RwRenderStateSet(9, 2);
    RwRenderStateSet(1, (int)cross.raster);
    quad(x, y, x + size, y + size, u1, 0.0f, u2, v2, 0xE0FFFFFFu);
    RwRenderStateSet(1, 0);
    RwRenderStateSet(6, 1);
    RwRenderStateSet(8, 1);
}

void __attribute__((used)) arrow_prep(struct frame *f)
{
    if (!hud_ready()) return;
    RwRenderStateSet(9, 2);
    f->arg[0] = (u32)&arrow.tex;
}

/* ---------------------------------------------------------------- help box rim: nine slices, gradient in the vertices */
static u32 pink(float t, u32 alpha)
{
    static const float at[5] = { 0.0f, 0.28f, 0.55f, 0.8f, 1.0f };
    static const u8 c[5][3] = { {255,179,224}, {255,92,184}, {224,36,143}, {255,79,176}, {181,18,110} };
    u32 out = alpha << 24;
    float k;
    int i, j;
    t = t < 0.0f ? 0.0f : t > 1.0f ? 1.0f : t;
    for (i = 0; i < 3 && t > at[i + 1]; i++) ;
    k = (t - at[i]) / (at[i + 1] - at[i]);
    for (j = 0; j < 3; j++)
        out |= (u32)(c[i][j] + (c[i + 1][j] - c[i][j]) * k) << (16 - 8 * j);
    return out;
}

/* one slice; flat != 0: that colour, else the pink gradient across the whole frame (gx, gy, gw, gh) */
struct grad { float x, y, w, h; u32 alpha, flat; float dx, dy; };
static void slice(const struct grad *g, float x1, float y1, float x2, float y2, float u1, float v1, float u2, float v2)
{
    float x[4], y[4], u[4], v[4];
    int i;
    x[0] = x1; x[1] = x2; x[2] = x2; x[3] = x1;
    y[0] = y1; y[1] = y1; y[2] = y2; y[3] = y2;
    u[0] = u1; u[1] = u2; u[2] = u2; u[3] = u1;
    v[0] = v1; v[1] = v1; v[2] = v2; v[3] = v2;
    for (i = 0; i < 4; i++) {
        u32 c = g->flat ? g->flat
                        : pink(((x[i] - g->x) * g->w + (y[i] - g->y) * g->h) / (g->w * g->w + g->h * g->h), g->alpha);
        vertex(i, x[i] + g->dx, y[i] + g->dy, c, u[i], v[i]);
    }
    Im2DDraw(7, VERTS, 4);
}

static void frame_pass(const struct grad *g, float s)
{
    float x[4], y[4];
    static const float u[4] = { 0.0f, 0.25f, 0.25f, 0.5f }, v[4] = { 0.0f, 0.5f, 0.5f, 1.0f };
    int i, j, k, n, m;
    x[0] = g->x - 2 * s; x[1] = g->x + 14 * s; x[2] = g->x + g->w - 14 * s; x[3] = g->x + g->w + 2 * s;
    y[0] = g->y - 2 * s; y[1] = g->y + 14 * s; y[2] = g->y + g->h - 14 * s; y[3] = g->y + g->h + 2 * s;
    for (j = 0; j < 3; j++)
        for (i = 0; i < 3; i++) {
            if (i == 1 && j == 1) continue;              /* the middle is the game's black box */
            n = i == 1 ? 4 : 1;                          /* long edges in four pieces, for the gradient */
            m = j == 1 ? 4 : 1;
            for (k = 0; k < n * m; k++) {
                int a = k % n, b = k / n;
                slice(g, x[i] + (x[i + 1] - x[i]) * a / n, y[j] + (y[j + 1] - y[j]) * b / m,
                         x[i] + (x[i + 1] - x[i]) * (a + 1) / n, y[j] + (y[j + 1] - y[j]) * (b + 1) / m,
                         u[i], v[j], u[i + 1], v[j + 1]);
            }
        }
}

void __attribute__((used)) help_box(struct frame *f)
{
    const float *r = (const float *)f->eax;
    const u8 *col = (const u8 *)f->ecx;
    float x1 = r[0] < r[2] ? r[0] : r[2], x2 = r[0] < r[2] ? r[2] : r[0];
    float y1 = r[1] < r[3] ? r[1] : r[3], y2 = r[1] < r[3] ? r[3] : r[1];
    float s = SCREEN_H / 720.0f, end;
    struct grad g;
    u32 a = col[3] * 255u / 229u;                        /* the game fades the box up to alpha 229 */

    if (a > 255) a = 255;
    g.x = x1 - 4 * s;                                    /* far enough out to hide the box's square corners */
    g.y = y1 - 4 * s;
    g.w = x2 - x1 + 8 * s;
    g.h = y2 - y1 + 8 * s;
    if (!a || g.w < 32 * s || g.h < 32 * s || !hud_ready()) return;

    RwRenderStateSet(6, 0);
    RwRenderStateSet(8, 0);
    RwRenderStateSet(12, 1);
    RwRenderStateSet(9, 2);
    RwRenderStateSet(1, (int)helpbox.raster);
    g.alpha = a;
    g.flat = (a * 4 / 5) << 24;                          /* shadow */
    g.dx = g.dy = 2 * s;
    frame_pass(&g, s);
    g.flat = 0;
    g.dx = g.dy = 0;
    frame_pass(&g, s);
    g.flat = a << 24 | 0xFFFFFF;                         /* gloss: corner arc, then the line along the top */
    slice(&g, g.x - 2 * s, g.y - 2 * s, g.x + 14 * s, g.y + 14 * s, 0.5f, 0.0f, 0.75f, 0.5f);
    end = g.x + 0.55f * g.w;
    if (end > g.x + 17 * s)
        slice(&g, g.x + 17 * s, g.y - 2 * s, end, g.y + 14 * s, 0.875f, 0.0f, 0.875f, 0.5f);
    RwRenderStateSet(1, 0);
    RwRenderStateSet(6, 1);
    RwRenderStateSet(8, 1);
    RwRenderStateSet(12, col[3] != 255);                 /* as the game's rectangle left it */
}

/* ---------------------------------------------------------------- stubs */
#define SAVE    "  pushfl\n  pushal\n  subl $236, %esp\n  fnsave (%esp)\n" \
                "  movups %xmm0, 108(%esp)\n  movups %xmm1, 124(%esp)\n  movups %xmm2, 140(%esp)\n  movups %xmm3, 156(%esp)\n" \
                "  movups %xmm4, 172(%esp)\n  movups %xmm5, 188(%esp)\n  movups %xmm6, 204(%esp)\n  movups %xmm7, 220(%esp)\n"
#define RESTORE "  movups 108(%esp), %xmm0\n  movups 124(%esp), %xmm1\n  movups 140(%esp), %xmm2\n  movups 156(%esp), %xmm3\n" \
                "  movups 172(%esp), %xmm4\n  movups 188(%esp), %xmm5\n  movups 204(%esp), %xmm6\n  movups 220(%esp), %xmm7\n" \
                "  frstor (%esp)\n  addl $236, %esp\n  popal\n  popfl\n"
#define CALLC(fn) SAVE "  pushl %esp\n  call " #fn "\n  addl $4, %esp\n" RESTORE

/* ---------------------------------------------------------------- cutscene bars and subtitles */
#define BYTE(a)         (*(volatile u8 *)(a))
#define WORD32(a)       (*(volatile u32 *)(a))
#define BAR_MODE        0x5D4C7F                 /* 0 original, 1 adaptive, 2 off */
#define SUB_BG          0xA0000000u              /* black, alpha 160 (r, g, b, a) */

static const unsigned short *sub_str;
unsigned char __attribute__((used)) sub_on;
static u8 sub_keep_bg, sub_keep_only;
static u32 sub_keep_col;

/* replaces the call to the bar fitting routine: adaptive mode gets two bars of one height (same total as stock) */
void __attribute__((used)) bars_even(struct frame *f)
{
    float *r = (float *)f->arg[0];                /* r[1] = top bar's height, r[3] = where the bottom bar starts */
    int shown = ((int (*)(float *))0x5E3803)(r);
    float h = (float)SCREEN_H;
    f->eax = (u32)shown;
    if (!shown) return;
    if (BYTE(BAR_MODE) == 1) {
        float each = (r[1] + h - r[3]) * 0.5f;
        r[1] = each;
        r[3] = h - each;
    }
}

/* height of the strip at the foot of a cutscene that subtitles are set into. Off uses the adaptive bar's place, so
   switching the bars off does not move them. Stock bars at full travel are H * (0.15 - 22/480) and (0.15 + 14/480). */
static float sub_band(float h)
{
    u8 mode = BYTE(BAR_MODE);
    float ratio;
    if (mode == 0) return h * (0.15f + 14.0f / 480.0f);
    BYTE(BAR_MODE) = 1;
    ratio = ((float (*)(void))0x5DEC72)();         /* the aspect's share of the stock height */
    BYTE(BAR_MODE) = mode;
    return h * (0.15f - 4.0f / 480.0f) * ratio;
}

/* the game's own helpers: width of the next word, the next space, width of one character */
static float word_width(const unsigned short *s)
{
    float w;
    u32 a = (u32)s;
    __asm__ volatile("pushl $1\n pushl $0\n movl $0x1145CA, %%ecx\n call *%%ecx\n addl $8, %%esp\n movss %%xmm0, %1"
                     : "+a"(a), "=m"(w) : : "ecx", "edx", "memory");
    return w;
}

static const unsigned short *next_space(const unsigned short *s)
{
    u32 a = (u32)s;
    __asm__ volatile("pushl $1\n pushl $0\n movl $0x11462D, %%ecx\n call *%%ecx\n addl $8, %%esp"
                     : "+a"(a) : : "ecx", "edx", "memory");
    return (const unsigned short *)a;
}

static float char_width(int c)
{
    float w;
    u32 a, k = (u32)c;
    __asm__ volatile("movl $0x114568, %%eax\n call *%%eax\n movss %%xmm0, %2"
                     : "=&a"(a), "+c"(k), "=m"(w) : : "edx", "memory");
    return w;
}

/* lines and widest line, wrapped the way CFont::PrintString wraps centred text */
static int measure(const unsigned short *s, float *widest)
{
    float wrap = F32(BYTE(0x518601) ? 0x518618 : 0x518614), x = 0.0f, most = 0.0f;
    int lines = 0, guard = 0;
    while (*s && ++guard < 200) {
        float w = word_width(s);
        if (x + w > wrap && x > 0.0f) {
            x = 0.0f;
            lines++;
        } else {
            const unsigned short *t = next_space(s);
            x += w;
            if (x > most) most = x;
            if (!*t) { lines++; break; }
            x += char_width(*t - ' ');
            s = t + 1;
        }
    }
    *widest = most;
    return lines;
}

/* the calibration screen's subtitle size, applied by the print hook (0x5DC142) after sub_prep has run */
static float subtitle_size(void)
{
    u32 res = WORD32(0x5D408C);
    const volatile u8 *rec;
    int i;
    if (res > 7) return 1.0f;
    rec = (const volatile u8 *)(WORD32(0x5D4FF0) ? 0x5D4C78 : WORD32(0x5DA980 + res * 4));
    i = rec[5] & 15;
    return i ? F32(0x5DA940 + i * 4) : 1.0f;
}

/* before the subtitle print: stack x, y in arg[0], arg[1] */
void __attribute__((used)) sub_prep(struct frame *f)
{
    const unsigned short *s = (const unsigned short *)f->eax;
    sub_on = 0;
    if (!s || !s[0]) return;
    /* cutscene path: low on the screen, inside the bottom bar when there is one */
    if (f->ret == 0x11B9D8) {
        float band, edge, wide, block, y, h = (float)SCREEN_H, sx = F32(0x5185EC), sy = F32(0x5185F0), k = subtitle_size();
        int lines;
        F32(0x5185EC) = sx * k;                       /* the size the print is about to use */
        lines = measure(s, &wide);
        F32(0x5185EC) = sx;
        block = (float)lines * 18.0f * sy * k;
        band = sub_band(h);
        y = h - band + (band - block) * 0.5f;
        if (block > band - 4.0f) y = h - block - 4.0f;             /* no room to spare: hang from the screen edge */
        edge = h + F32(0x5D4D54) * h / 480.0f - block - 2.0f;      /* a calibrated bottom margin still holds */
        if (F32(0x5D4D54) < 0.0f && y > edge) y = edge;
        union { float v; u32 u; } out;
        /* the print adds the calibration screen's subtitle height afterwards: take it back off, cutscenes ignore it */
        if (WORD32(0x5D408C) <= 7)
            y -= ((float)*(volatile short *)(0x5D4E3A + WORD32(0x5D408C) * 0x18) + F32(0x5D4D54)) * h / 480.0f;
        out.v = y;
        f->arg[1] = out.u;
    }
    sub_str = s;
    sub_keep_bg = BYTE(0x518603);
    sub_keep_only = BYTE(0x518604);
    sub_keep_col = WORD32(0x518610);
    BYTE(0x518603) = 1;
    BYTE(0x518604) = 1;
    WORD32(0x518610) = SUB_BG;
    sub_on = 1;
}

void __attribute__((used)) sub_done(struct frame *f)
{
    (void)f;
    if (!sub_on) return;
    BYTE(0x518603) = sub_keep_bg;
    BYTE(0x518604) = sub_keep_only;
    WORD32(0x518610) = sub_keep_col;
    sub_on = 0;
}

/* the game's text-only box forgets to measure the text (8 px wide): give it the widest line */
void __attribute__((used)) sub_rect(struct frame *f)
{
    float *r = (float *)f->eax;                   /* x1, y2, x2, y1 */
    float squeeze = F32(0x5D4438), x = (r[0] + r[2]) * 0.5f, wide;
    float pad = (float)SCREEN_H * (10.0f / 720.0f) / (squeeze > 0.1f ? squeeze : 1.0f);   /* same on screen at any aspect */
    measure(sub_str, &wide);
    r[0] = x - wide * 0.5f - pad;
    r[2] = x + wide * 0.5f + pad;
    r[1] += 2.0f;
    r[3] -= 2.0f;
}

/* ---------------------------------------------------------------- calibration screen: the mission title sample
   Drawn as the game draws a mission title (CHud, big message 1): the cursive font, gold, a 2 px black shadow, right
   aligned, with the same position, size and calibration offsets as the real thing (the title follows this handle). */
#define S16(a)      (*(volatile short *)(a))
#define GAME_W      (*(volatile int *)0x2C090C)
#define TITLE_FONT  0x51866C                                /* the cursive font's sprite (font2) */
#define TITLE_WIDTH ((const short *)0x2C48D8)               /* its proportional widths, from ' ' */
struct glyph { float x, y, w, h; u32 colour, ch; };
unsigned char __attribute__((used)) title_drawn;

/* the title's anchor: right edge and top of the text. off_x / off_y: the handle's offset as the screen holds it */
static void title_anchor(const struct frame *f, float *x, float *y)
{
    float w = (float)GAME_W, h = (float)SCREEN_H;          /* the numbers the title code itself uses */
    float ox = *(float *)(f->ebp - 0x164), oy = *(float *)(f->ebp - 0x160);
    *x = w - w * (BYTE(0x3D0050) ? 90.0f : 60.0f) / 640.0f + (ox + F32(0x5D4D48)) * w / 640.0f;
    *y = h - h * 125.0f / 480.0f + (oy + F32(0x5D4D54)) * h / 480.0f;
}

static int glyphs(u32 ctx, struct glyph *g, int n)
{
    u32 a = ctx, c = (u32)g, d = TITLE_FONT;
    __asm__ volatile("pushl %3\n movl $0x5E0C01, %%ebx\n call *%%ebx\n addl $4, %%esp"
                     : "+a"(a), "+c"(c), "+d"(d) : "g"(n)
                     : "ebx", "memory", "cc", "st", "st(1)", "st(2)", "st(3)", "st(4)", "st(5)", "st(6)", "st(7)");
    return a != 0;
}

void __attribute__((used)) cal_title(struct frame *f)      /* arguments of the call it replaces: x, y, size, 1, text, ... */
{
    const char *s = (const char *)f->arg[4];
    u32 ctx = f->arg[5], set = WORD32(0x5D408C);
    float h = (float)SCREEN_H, w = (float)GAME_W, x, y, sx, sy, squeeze, width = 0;
    struct glyph g[10];
    int pass, i, n;
    title_drawn = 0;
    squeeze = F32(0x5D4438) != 0.0f ? F32(0x5D4438) : F32(0x52A8EC);
    if (!(squeeze > 0.1f)) squeeze = 1.0f;
    sx = h / 480.0f * (WORD32(0x2C07DC) ? 1.5f : 1.6f) / squeeze;
    sy = h / 480.0f * 1.7f / (BYTE(0x3D0050) ? w * 0.5625f / h : 1.0f);
    if (set <= 7) {                                         /* the handle's size setting */
        const u8 *rec = (const u8 *)(WORD32(0x5D4FF0) ? 0x5D4C78 : WORD32(0x5DA980 + 4 * set));
        int k = rec[6] >> 4;
        if (k) { float m = F32(0x5DA940 + 4 * k); sx *= m; sy *= m; }
    }
    title_anchor(f, &x, &y);
    for (i = 0; s[i]; i++) width += (float)TITLE_WIDTH[s[i] - ' '] * sx;
    x -= width;
    for (pass = 0; pass < 2; pass++) {
        float at = x + (pass ? 0.0f : 2.0f), top = y + (pass ? 0.0f : 2.0f);
        for (i = 0, n = 0; s[i]; i++) {
            if (s[i] != ' ') {
                g[n].x = at; g[n].y = top; g[n].w = 32.0f * sx; g[n].h = 20.0f * sy;
                g[n].colour = pass ? 0xFFDCAC02u : 0xFF000000u;       /* a r g b: the game's title gold */
                g[n].ch = (u32)(s[i] - ' ');
                n++;
            }
            at += (float)TITLE_WIDTH[s[i] - ' '] * sx;
            if (n == 10 || (!s[i + 1] && n)) {
                if (!glyphs(ctx, g, n)) return;
                n = 0;
            }
        }
    }
    title_drawn = 1;
}

/* the handle's marker (call to 0x5E3A2D: context, id, x, y) sits on the same anchor */
void __attribute__((used)) cal_title_mark(struct frame *f)
{
    title_anchor(f, (float *)&f->arg[2], (float *)&f->arg[3]);
}

__asm__(
    ".text\n"
    ".globl hud_cal_title_stub\n"     /* replaces: call 0x5DBC31 (the sample in the screen's own block letters) */
    "hud_cal_title_stub:\n"
    CALLC(cal_title)
    "  cmpb $0, title_drawn\n"
    "  je game_cal_text\n"             /* font not ready: the old sample */
    "  ret\n"
    ".globl hud_cal_mark_stub\n"
    "hud_cal_mark_stub:\n"
    CALLC(cal_title_mark)
    "  jmp game_cal_mark\n"
);

__asm__(
    ".text\n"
    ".globl hud_font_stub\n"          /* replaces: call 0x124FAF (sprite, name, mask; callee pops) */
    "hud_font_stub:\n"
    "  pushl 12(%esp)\n  pushl 12(%esp)\n  pushl 12(%esp)\n"
    "  call game_load_sprite\n"
    CALLC(hud_font)
    "  ret $12\n"
    ".globl hud_xlu_stub\n"           /* replaces: call 0x5ECDA0 (10 stack args, x in xmm1) */
    "hud_xlu_stub:\n"
    CALLC(wpn_xlu)
    "  .rept 10\n  pushl 40(%esp)\n  .endr\n"
    "  call game_icon_xlu\n"
    "  addl $40, %esp\n"
    CALLC(rim_xlu)
    "  ret\n"
    ".globl hud_rect_stub\n"          /* replaces: call 0x5ECDD0 (eax rect, ecx colour, sprite on stack; callee pops) */
    "hud_rect_stub:\n"
    CALLC(wpn_rect)
    "  pushl %eax\n"
    "  pushl 8(%esp)\n"
    "  call game_icon_rect\n"
    CALLC(rim_rect)
    "  addl $4, %esp\n"
    "  ret $4\n"
    ".globl hud_cal_rim_stub\n"      /* calibration screen, in place of the four sample box lines */
    "hud_cal_rim_stub:\n"
    CALLC(cal_rim)
    "  ret\n"
    ".globl hud_cross_stub\n"         /* replaces: call 0x5DC92B (eax rect, sprite + uvs on stack) */
    "hud_cross_stub:\n"
    CALLC(cross_prep)
    "  jmp game_sight\n"
    ".globl hud_arrow_stub\n"         /* replaces: call 0xA19B2 (sprite, x, y, angle, alpha) */
    "hud_arrow_stub:\n"
    CALLC(arrow_prep)
    "  jmp game_arrow\n"
    ".globl hud_help_stub\n"          /* replaces: call 0x5DC7AE (eax string, x, y) */
    "hud_help_stub:\n"
    "  movb $1, help_flag\n"
    "  pushl 8(%esp)\n  pushl 8(%esp)\n"
    "  call game_help_print\n"
    "  addl $8, %esp\n"
    "  movb $0, help_flag\n"
    "  ret\n"
    ".globl hud_draw_stub\n"         /* replaces: call 0x118232 (CHud::Draw) */
    "hud_draw_stub:\n"
    "  call game_hud_draw\n"
    CALLC(ots_cross)
    "  ret\n"
    ".globl hud_bars_stub\n"          /* replaces: call 0x5E3803 (rect on the stack, returns "draw bars") */
    "hud_bars_stub:\n"
    CALLC(bars_even)
    "  ret\n"
    ".globl hud_sub_stub\n"           /* replaces: call 0x5DBB55 (eax string, x, y): the two subtitle prints */
    "hud_sub_stub:\n"
    CALLC(sub_prep)
    "  pushl 8(%esp)\n  pushl 8(%esp)\n"
    "  movl $0x5DBB55, %ecx\n  call *%ecx\n"
    "  addl $8, %esp\n"
    CALLC(sub_done)
    "  ret\n"
    ".globl hud_rotor_up_stub\n"      /* replaces: addss xmm0, 0.001 (per frame) with 0.001 per 1/30 s */
    "hud_rotor_up_stub:\n"
    "  subl $4, %esp\n  movss %xmm1, (%esp)\n"
    "  movss 0x373954, %xmm1\n  mulss rotor_k1, %xmm1\n  addss %xmm1, %xmm0\n"
    "  movss (%esp), %xmm1\n  addl $4, %esp\n  ret\n"
    ".globl hud_rotor_rc_stub\n"      /* replaces: addss xmm0, 0.003 */
    "hud_rotor_rc_stub:\n"
    "  subl $4, %esp\n  movss %xmm1, (%esp)\n"
    "  movss 0x373954, %xmm1\n  mulss rotor_k3, %xmm1\n  addss %xmm1, %xmm0\n"
    "  movss (%esp), %xmm1\n  addl $4, %esp\n  ret\n"
    ".globl hud_rotor_down_stub\n"    /* replaces: movss xmm0, 0.0005 (the wind-down step) */
    "hud_rotor_down_stub:\n"
    "  movss 0x373954, %xmm0\n  mulss rotor_k5, %xmm0\n  ret\n"
    "  .p2align 2\n"
    "rotor_k1: .float 0.0006\n"
    "rotor_k3: .float 0.0018\n"
    "rotor_k5: .float 0.0003\n"
    ".globl hud_box_stub\n"           /* replaces: call 0x1259D5 (eax rect, ecx colour) */
    "hud_box_stub:\n"
    "  cmpb $0, sub_on\n  je 2f\n"
    CALLC(sub_rect)
    "2:\n"
    "  pushl %eax\n  pushl %ecx\n"
    "  call game_draw_rect\n"
    "  popl %ecx\n  popl %eax\n"
    "  cmpb $0, help_flag\n"
    "  je 1f\n"
    CALLC(help_box)
    "1:ret\n"
);
