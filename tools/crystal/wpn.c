/* Weapon icons over the box (included by hud.c). The game's icon art has a pink frame painted into it, so drawing the
   crystal frame on top also covered the guns and items. A copy of each icon with that frame taken out is made the
   first time it is seen; the crystal frame is drawn first and the copy over it. An icon that does not carry the stock
   frame, or is in a layout not handled here, keeps the old order. */
#include "wpn_frame.h"

#define WPN       __attribute__((section(".wpn.text")))
#define WPN_BSS   __attribute__((section(".wpn.bss")))
#define WPN_SLOTS 40

struct icon { u32 hash; struct art art; };                  /* art.raster 0: looked at, left as the game has it */
static struct icon icons[WPN_SLOTS] WPN_BSS;
u8 *volatile __attribute__((used)) wpn_ras WPN_BSS;         /* the raster the game is about to draw the icon with */
static int wpn_done WPN_BSS;                                /* the frame is already down: nothing to draw after */

/* one 4x4 block as R,G,B,A words; fmt: the raster's code, 0x0C DXT1, 0x0E DXT3, 0x0F DXT5 */
WPN static void wpn_block(const u8 *b, int fmt, u32 *out)
{
    u32 col[4], al = 0, bits, c0, c1;
    int rgb[2][3], i, k, n;
    const u8 *cb = fmt == 0x0C ? b : b + 8;
    c0 = cb[0] | cb[1] << 8;
    c1 = cb[2] | cb[3] << 8;
    for (i = 0; i < 2; i++) {
        u32 c = i ? c1 : c0;
        rgb[i][0] = (c >> 11) << 3 | c >> 13;
        rgb[i][1] = (c >> 5 & 63) << 2 | (c >> 9 & 3);
        rgb[i][2] = (c & 31) << 3 | (c >> 2 & 7);
    }
    for (k = 0; k < 4; k++) {
        col[k] = 0;
        for (i = 0; i < 3; i++) {
            int a = rgb[0][i], z = rgb[1][i], v;
            if (k < 2) v = k ? z : a;
            else if (fmt == 0x0C && c0 <= c1) v = k == 2 ? (a + z) / 2 : 0;
            else v = k == 2 ? (2 * a + z) / 3 : (a + 2 * z) / 3;
            col[k] |= (u32)v << (8 * i);
        }
        if (!(fmt == 0x0C && c0 <= c1 && k == 3)) col[k] |= 0xFF000000u;
    }
    bits = cb[4] | cb[5] << 8 | cb[6] << 16 | (u32)cb[7] << 24;
    for (n = 0; n < 16; n++) {
        u32 p = col[bits >> (2 * n) & 3];
        if (fmt != 0x0C) {
            if (fmt == 0x0E) al = (b[n >> 1] >> (4 * (n & 1)) & 15) * 17;
            else {
                const u8 *s = b + 2 + 3 * (n >> 3);             /* 8 three-bit indices in each 3 bytes */
                int a0 = b[0], a1 = b[1];
                k = (s[0] | s[1] << 8 | s[2] << 16) >> (3 * (n & 7)) & 7;
                if (k < 2) al = k ? a1 : a0;
                else if (a0 > a1) al = ((8 - k) * a0 + (k - 1) * a1) / 7;
                else al = k == 6 ? 0 : k == 7 ? 255 : ((6 - k) * a0 + (k - 1) * a1) / 5;
            }
            p = (p & 0x00FFFFFFu) | al << 24;
        }
        out[n] = p;
    }
}

/* the whole 64x64 icon into an RwImage; twiddled only matters for the uncompressed layout */
WPN static void wpn_decode(const u8 *src, int fmt, int twiddled, u8 *pix, int stride)
{
    u32 px[16];
    int x, y, i;
    if (fmt) {
        for (y = 0; y < 16; y++)
            for (x = 0; x < 16; x++) {
                wpn_block(src + (y * 16 + x) * (fmt == 0x0C ? 8 : 16), fmt, px);
                for (i = 0; i < 16; i++) ((u32 *)(pix + (y * 4 + (i >> 2)) * stride))[x * 4 + (i & 3)] = px[i];
            }
        return;
    }
    for (y = 0; y < 64; y++)
        for (x = 0; x < 64; x++) {
            int at = y * 64 + x;
            const u8 *s;
            if (twiddled)
                for (at = 0, i = 0; i < 6; i++) at |= (x >> i & 1) << (2 * i) | (y >> i & 1) << (2 * i + 1);
            s = src + 4 * at;                               /* stored blue, green, red, alpha */
            ((u32 *)(pix + y * stride))[x] = s[2] | s[1] << 8 | (u32)s[0] << 16 | (u32)s[3] << 24;
        }
}

static u8 mark[64 * 64] WPN_BSS;                            /* 1 the art, 2 inside the frame's outline and not yet claimed */

WPN static int wpn_beside_art(int x, int y)
{
    int i, j;
    for (j = y > 0 ? y - 1 : 0; j <= y + 1 && j < 64; j++)
        for (i = x > 0 ? x - 1 : 0; i <= x + 1 && i < 64; i++)
            if (mark[j * 64 + i] == 1) return 1;
    return 0;
}

/* Clears the painted frame's pixels. 1: the stock frame was there and is gone; 0: the icon has no frame (nothing
   where one would be); -1: something else is there, so the icon is best left alone. */
WPN static int wpn_strip(u8 *pix, int stride)
{
    const u8 *run = wpn_runs;
    int at, ring = 0, hit = 0, empty = 0, left = 0, idx = 0, i, more;
    for (at = 0; at < 64 * 64; at++) {
        const u8 *ref;
        u8 *p = pix + (at >> 6) * stride + 4 * (at & 63);
        int far = 0;
        if (!left) { left = run[0]; idx = run[1]; run += 2; }
        left--;
        mark[at] = !idx && p[3] >= 96;
        if (!idx) continue;
        ref = wpn_pal + 4 * idx;
        for (i = 0; i < 4; i++) {
            int v = i < 3 ? p[i] * p[3] / 255 : p[3], d = v - ref[i];
            if (d < 0) d = -d;
            if (d > far) far = d;
        }
        {                                                    /* compression greys the pink; the art is vivid */
            int lo = p[0], hi = p[0];
            for (i = 1; i < 3; i++) { if (p[i] < lo) lo = p[i]; if (p[i] > hi) hi = p[i]; }
            if (hi - lo < 56 && lo > 90) far = 0;
        }
        if (ref[3] >= 128) {
            ring++;
            if (p[3] < 8) empty++;
            else if (far < 48) hit++;
        }
        if (far < 48) p[3] = 0;
        else mark[at] = 2;
    }
    if (4 * hit < ring) return 2 * empty >= ring ? 0 : -1;
    /* compression leaves odd pixels of the frame behind: whatever does not join up with the art inside goes too */
    do {
        more = 0;
        for (i = 0; i < 2 * 64 * 64; i++) {                  /* one sweep down, one back up */
            at = i < 64 * 64 ? i : 2 * 64 * 64 - 1 - i;
            if (mark[at] != 2 || pix[(at >> 6) * stride + 4 * (at & 63) + 3] < 96) continue;
            if (wpn_beside_art(at & 63, at >> 6)) { mark[at] = 1; more = 1; }
        }
    } while (more);
    for (at = 0; at < 64 * 64; at++)
        if (mark[at] == 2 && !wpn_beside_art(at & 63, at >> 6)) pix[(at >> 6) * stride + 4 * (at & 63) + 3] = 0;
    return 1;
}

WPN static void wpn_make(struct art *a, const u8 *src, int fmt)
{
    u8 *img, *pix;
    void *ras = 0;
    int stride, got, twiddled = 0, rw, rh, rd, rf;
    img = RwImageCreate(64, 64, 32);
    if (!img) return;
    if (!RwImageAllocatePixels(img)) { RwImageDestroy(img); return; }
    stride = *(int *)(img + 0x10);
    pix = *(u8 **)(img + 0x14);
    wpn_decode(src, fmt, 0, pix, stride);
    got = wpn_strip(pix, stride);
    if (got < 1 && !fmt) {                                  /* uncompressed: try the other pixel order */
        wpn_decode(src, fmt, 1, pix, stride);
        twiddled = 1;
        got = wpn_strip(pix, stride);
        if (got < 0) { twiddled = 0; wpn_decode(src, fmt, 0, pix, stride); got = wpn_strip(pix, stride); }
    }
    if (got == 0) wpn_decode(src, fmt, twiddled, pix, stride);   /* no frame: the icon exactly as it was */
    if (got >= 0 && RwImageFindRasterFormat(img, 4, &rw, &rh, &rd, &rf) && (rf & 7) == 4 && rw == 64 && rh == 64) {
        ras = RwRasterCreate(rw, rh, rd, rf);
        if (ras && !RwRasterSetFromImage(ras, img)) { RwRasterDestroy(ras); ras = 0; }
    }
    RwImageDestroy(img);
    a->raster = ras;
    a->tex = a;
}

/* The game's own icons have art redrawn at twice the size (build_crystal.py places it: hd_art.bin). It is looked up by
   what the game's texture holds, so a mod pack's icons never get it. Only a few are kept: the HUD shows one at a time. */
#define HD_ART   ((const u8 *)0x637000)     /* u32 count; count x {hash, offset, packed size}; each: palette, LZ4 indices */
#define HD_SLOTS 3                          /* a raster is rewritten only after two other weapons have been drawn */

struct hd { u32 hash, used; struct art art; };
static struct hd hds[HD_SLOTS] WPN_BSS;
static u32 hd_clock WPN_BSS;

/* one LZ4 block; returns the bytes written, or -1 if it does not fit */
WPN static int wpn_unlz4(const u8 *s, int len, u8 *out, int cap)
{
    const u8 *end = s + len;
    int at = 0, n, off, t;
    while (s < end) {
        t = *s++;
        n = t >> 4;
        if (n == 15) do { n += *s; } while (*s++ == 255 && s < end);
        if (n > cap - at || n > end - s) return -1;
        while (n--) out[at++] = *s++;
        if (s >= end) break;
        off = s[0] | s[1] << 8;
        s += 2;
        n = t & 15;
        if (n == 15) do { n += *s; } while (*s++ == 255 && s < end);
        n += 4;
        if (!off || off > at || n > cap - at) return -1;
        for (; n; n--, at++) out[at] = out[at - off];
    }
    return at;
}

WPN static int wpn_hd_make(struct hd *h, const u8 *rec, int size)
{
    u8 *img, *pix, *idx;
    void *ras;
    int x, y, stride, rw, rh, rd, rf, ok = 0;
    img = RwImageCreate(128, 128, 32);
    if (!img) return 0;
    if (!RwImageAllocatePixels(img)) { RwImageDestroy(img); return 0; }
    pix = *(u8 **)(img + 0x14);
    stride = *(int *)(img + 0x10);
    idx = pix + stride * 128 - 128 * 128;       /* the indices wait at the end and are widened from the front */
    if (stride >= 4 * 128 && wpn_unlz4(rec + 1024, size, idx, 128 * 128) == 128 * 128) {
        for (y = 0; y < 128; y++)
            for (x = 0; x < 128; x++) ((u32 *)(pix + y * stride))[x] = ((const u32 *)rec)[*idx++];
        ras = h->art.raster;
        if (!ras && RwImageFindRasterFormat(img, 4, &rw, &rh, &rd, &rf) && (rf & 7) == 4 && rw == 128 && rh == 128)
            h->art.raster = ras = RwRasterCreate(rw, rh, rd, rf);
        if (ras && RwRasterSetFromImage(ras, img)) ok = 1;
    }
    RwImageDestroy(img);
    return ok;
}

WPN static struct art *wpn_hd(u32 hash)
{
    u32 n = *(const u32 *)HD_ART, i;
    const u32 *rec = (const u32 *)HD_ART + 1;
    struct hd *h, *old = hds;
    for (i = 0; i < n && rec[0] != hash; i++) rec += 3;
    if (i >= n) return 0;
    for (h = hds; h < hds + HD_SLOTS; h++) {
        if (h->hash == hash) { h->used = ++hd_clock; return &h->art; }
        if (h->used < old->used) old = h;
    }
    old->hash = 0;
    old->art.tex = &old->art;
    if (!wpn_hd_make(old, HD_ART + rec[1], rec[2])) return 0;
    old->hash = hash;
    old->used = ++hd_clock;
    return &old->art;
}

/* the frameless copy of this icon, or 0. Copies are kept by what the pixels are, and never freed: the card may still
   be drawing from one */
WPN static struct art *wpn_copy(u8 *ras)
{
    const u8 *src;
    u32 hash = 2166136261u;
    int fmt, words, i;
    struct icon *c;
    struct art *hd;
    if (!ras || *(int *)(ras + 0xC) != 64 || *(int *)(ras + 0x10) != 64) return 0;
    fmt = ras[RASTER_EXT + 0x11];
    if (fmt != 0x0C && fmt != 0x0E && fmt != 0x0F) {
        if (fmt || *(int *)(ras + 0x14) != 32) return 0;
    }
    words = fmt == 0x0C ? 512 : fmt ? 1024 : 4096;
    src = RwRasterLock(ras, 0, 2);
    if (!src) return 0;
    for (i = 0; i < words; i += 3) hash = (hash ^ ((const u32 *)src)[i]) * 16777619u;
    if (!hash) hash = 1;
    hd = wpn_hd(hash);
    if (hd) { RwRasterUnlock(ras); return hd; }
    for (c = icons; c < icons + WPN_SLOTS && c->hash && c->hash != hash; c++) ;
    if (c < icons + WPN_SLOTS && !c->hash) {
        c->hash = hash;
        wpn_make(&c->art, src, fmt);
    }
    RwRasterUnlock(ras);
    return c < icons + WPN_SLOTS && c->art.raster ? &c->art : 0;
}

/* before the weapon path's icon: x in xmm1; y, -, half width, half height on the stack */
WPN void __attribute__((used)) wpn_xlu(struct frame *f)
{
    struct art *a;
    u8 *ras = wpn_ras;
    float cx, y, hw, hh;
    wpn_ras = 0;
    wpn_done = 0;
    if (!hud_ready()) return;
    cx = as_float(*(const u32 *)(f->xmm + 16));
    y = as_float(f->arg[0]);
    hw = as_float(f->arg[2]);
    hh = as_float(f->arg[3]);
    a = wpn_copy(ras);
    if (!a) return;
    weapon_rim(cx - hw, y - hh, 2.0f * hw, 2.0f * hh);
    RwRenderStateSet(1, (int)a->raster);
    wpn_done = 1;
}

/* before the fist (a sprite): eax = its rectangle, first argument = the sprite */
WPN void __attribute__((used)) wpn_rect(struct frame *f)
{
    const float *r = (const float *)f->eax;
    struct art *a;
    u8 **tex;
    float x1, x2, y1, y2;
    wpn_done = 0;
    if (!hud_ready()) return;
    tex = *(u8 ***)f->arg[0];
    a = tex ? wpn_copy(*tex) : 0;
    if (!a) return;
    x1 = r[0] < r[2] ? r[0] : r[2]; x2 = r[0] < r[2] ? r[2] : r[0];
    y1 = r[1] < r[3] ? r[1] : r[3]; y2 = r[1] < r[3] ? r[3] : r[1];
    weapon_rim(x1, y1, x2 - x1, y2 - y1);
    f->arg[0] = (u32)&a->tex;
    wpn_done = 1;
}

__asm__(
    ".pushsection .wpn.text,\"ax\"\n"
    ".globl hud_ras_stub\n"           /* replaces: call 0x1CE490 (1 = texture raster, the icon's) */
    "hud_ras_stub:\n"
    "  pushl %eax\n  movl 12(%esp), %eax\n  movl %eax, wpn_ras\n  popl %eax\n"
    "  jmp game_set_state\n"
    ".popsection\n"
);
