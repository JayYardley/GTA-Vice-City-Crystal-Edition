/* Crystal radar: our own ring and north marker, drawn from art embedded in this XBE (radar_atlas.h).
   Used when the active mod pack does not ship models\hud.txd; a pack that does keeps its own radar and N.
   Built by build_crystal.py and linked at RADAR_VA. RES2 (the mod loader's path redirect) comes in as a define. */
#include "radar_atlas.h"

typedef unsigned int u32;
typedef unsigned char u8;

#define RwImageCreate          ((void *(*)(int, int, int))0x1D1810)
#define RwImageAllocatePixels  ((int (*)(void *))0x1D1860)
#define RwImageDestroy         ((int (*)(void *))0x1D25C0)
#define RwImageFindRasterFormat ((int (*)(void *, int, int *, int *, int *, int *))0x1D4D10)
#define RwRasterCreate         ((void *(*)(int, int, int, int))0x1D4B10)
#define RwRasterSetFromImage   ((void *(*)(void *, void *))0x1D4CE0)
#define RwRasterDestroy        ((int (*)(void *))0x1D4990)
#define RwRenderStateSet       ((int (*)(int, int))0x1CE490)
#define Im2DDraw               ((void (*)(int, void *, int))0x12EEA6)
#define PackRedirect           ((int (*)(char *))RES2)

#define F32(a)      (*(volatile float *)(a))
#define VERTS       ((u8 *)0x39BC38)
#define STOCK_DISC  0x519B20u

/* a texture as the game's sprite code sees it: sprite -> texture -> raster (first field) */
struct art { void *raster; void *tex; };

static struct art disc, north;
static int owner;                 /* 0 not asked yet, 1 ours, 2 the mod pack's */
static int loaded;                /* 0 not tried, 1 ok, -1 failed */
static int fresh;                 /* the ring was drawn since the last north marker */
static float cx, cy, rx, ry;      /* centre and half size of the ring as last drawn, in screen pixels */

static int ours(void)
{
    if (!owner) {
        static const char name[] = "D:\\models\\hud.txd";
        char path[0x118];
        int i;
        for (i = 0; i < (int)sizeof name; i++) path[i] = name[i];
        owner = PackRedirect(path) ? 2 : 1;
    }
    return owner == 1;
}

static int make(struct art *a, const u8 *p, int w, int h)
{
    const u8 *pal = p;
    u8 *img, *pix, *row;
    void *ras = 0;
    int stride, x = 0, y = 0, n, rw, rh, rd, rf;

    img = RwImageCreate(w, h, 32);
    if (!img) return 0;
    if (!RwImageAllocatePixels(img)) { RwImageDestroy(img); return 0; }
    stride = *(int *)(img + 0x10);
    pix = *(u8 **)(img + 0x14);
    for (p += 1024; (n = *p) != 0 && y < h; p += 2) {
        u32 c = *(const u32 *)(pal + p[1] * 4);      /* R,G,B,A bytes: RwImage order */
        row = pix + y * stride;
        while (n-- && y < h) {
            ((u32 *)row)[x] = c;
            if (++x == w) { x = 0; y++; row += stride; }
        }
    }
    if (y == h && RwImageFindRasterFormat(img, 4, &rw, &rh, &rd, &rf) && (rf & 7) == 4 && rw == w && rh == h) {
        ras = RwRasterCreate(rw, rh, rd, rf);
        if (ras && !RwRasterSetFromImage(ras, img)) { RwRasterDestroy(ras); ras = 0; }
    }
    RwImageDestroy(img);
    a->raster = ras;
    a->tex = a;
    return ras != 0;
}

static int ready(void)
{
    if (!loaded)
        loaded = make(&disc, disc_art, DISC_W, DISC_H) && make(&north, north_art, NORTH_W, NORTH_H) ? 1 : -1;
    return loaded == 1;
}

/* HUD draw, both ring passes (shadow, then white): which sprite to use, 0 = leave the game's */
u32 __attribute__((used)) radar_disc_sprite(const u8 *ebp)
{
    float x1 = F32(ebp + 8), y1 = F32(ebp + 0xC), x2 = F32(ebp + 0x10), y2 = F32(ebp + 0x14);
    if (!ours() || !ready()) return 0;
    cx = (x1 + x2) * 0.5f;
    cy = (y1 + y2) * 0.5f;
    rx = (x2 > x1 ? x2 - x1 : x1 - x2) * 0.5f;
    ry = (y2 > y1 ? y2 - y1 : y1 - y2) * 0.5f;
    fresh = 1;                                        /* the white pass runs last and leaves its rect */
    RwRenderStateSet(9, 2);                           /* bilinear */
    return (u32)&disc.tex;
}

/* the sample radar on the calibration screen */
u32 __attribute__((used)) radar_cal_sprite(void)
{
    return ours() && ready() ? (u32)&disc.tex : STOCK_DISC;
}

static void vertex(int i, float x, float y, u32 colour, float u, float v)
{
    u8 *q = VERTS + i * 0x1C;
    F32(q) = x;
    F32(q + 4) = y;
    F32(q + 8) = F32(0x39BC30);
    F32(q + 0xC) = F32(0x39BC34);
    *(volatile u32 *)(q + 0x10) = colour;
    F32(q + 0x14) = u;
    F32(q + 0x18) = v;
}

/* (x, y) is where the game wants the N, on the radar's edge. Returns 1 if ours was drawn there instead: a needle that
   turns with the radar, and on it a badge whose N stays upright. The texture holds the needle and the badge side by
   side. */
int __attribute__((used)) radar_north(float x, float y)
{
    float ux, uy, len, t, r, px, py, sx, sy;
    int part, pass, i;

    if (!fresh) return 0;                             /* blips-only radar mode: no ring, keep the N */
    fresh = 0;
    if (rx < 1.0f || ry < 1.0f) return 0;
    ux = (x - cx) / rx;
    uy = (y - cy) / ry;
    len = __builtin_sqrtf(ux * ux + uy * uy);
    if (len < 0.01f) return 0;
    ux /= len;
    uy /= len;

    RwRenderStateSet(9, 2);
    RwRenderStateSet(12, 1);                          /* vertex alpha */
    RwRenderStateSet(1, (int)north.raster);
    for (part = 0; part < 2; part++)
        for (pass = 0; pass < 2; pass++) {            /* shadow, then the piece */
            sx = pass ? 0.0f : rx / 48.0f;
            sy = pass ? 0.0f : ry / 48.0f;
            for (i = 0; i < 4; i++) {                 /* TL, TR, BR, BL */
                int right = i == 1 || i == 2, low = i >= 2;
                if (part == 0) {                      /* the needle points outwards */
                    t = right ? NORTH_HALF_W : -NORTH_HALF_W;
                    r = low ? NORTH_R_IN : NORTH_R_OUT;
                    px = r * ux - t * uy;
                    py = r * uy + t * ux;
                } else {                              /* the badge stays upright */
                    px = BADGE_R * ux + (right ? BADGE_HALF : -BADGE_HALF);
                    py = BADGE_R * uy + (low ? BADGE_HALF : -BADGE_HALF);
                }
                vertex(i, cx + rx * px + sx, cy + ry * py + sy, pass ? 0xFFFFFFFFu : 0x73000000u,
                       (part ? 0.5f : 0.0f) + (right ? 0.5f : 0.0f), low ? 1.0f : 0.0f);
            }
            Im2DDraw(7, VERTS, 4);
        }
    return 1;
}

__asm__(
    ".text\n"
    ".globl radar_disc_stub\n"        /* replaces: call 0x1259C0 with eax = sprite, ebp = HUD frame */
    "radar_disc_stub:\n"
    "  pushal\n"
    "  pushl %ebp\n"
    "  call radar_disc_sprite\n"
    "  addl $4, %esp\n"
    "  testl %eax, %eax\n"
    "  jz 1f\n"
    "  movl %eax, 28(%esp)\n"
    "1:popal\n"
    "  jmp game_set_sprite\n"
    ".globl radar_north_stub\n"       /* replaces: call 0xA1AC2 (x, y, alpha; di = sprite id) */
    "radar_north_stub:\n"
    "  pushal\n"
    "  pushl 40(%esp)\n"
    "  pushl 40(%esp)\n"
    "  call radar_north\n"
    "  addl $8, %esp\n"
    "  testl %eax, %eax\n"
    "  popal\n"
    "  jz game_radar_sprite\n"
    "  ret\n"
    ".globl radar_cal_stub\n"         /* replaces: mov edx, 0x519B20 */
    "radar_cal_stub:\n"
    "  pushfl\n"
    "  pushal\n"
    "  subl $108, %esp\n"
    "  fnsave (%esp)\n"
    "  call radar_cal_sprite\n"
    "  frstor (%esp)\n"
    "  addl $108, %esp\n"
    "  movl %eax, 20(%esp)\n"
    "  popal\n"
    "  popfl\n"
    "  ret\n"
);
#include "hud.c"
