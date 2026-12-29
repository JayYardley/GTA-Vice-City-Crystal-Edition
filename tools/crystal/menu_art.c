/* The Amethyst look (included by crystal_menu.c): everything is drawn as coloured shapes, so there is nothing to load.
 *
 * The popup's renderer keeps a batch of up to 12 quads at 0x5D44E0 (4 vertices of 0x24 bytes: x, y from the bottom,
 * colour at +0x18; vertex order top-left, bottom-left, top-right, bottom-right).  quad() asks the game's own fill for
 * the next slot, then moves its four corners.  Text drawing flushes the batch first, so paint order is kept. */
#include "menu_art.h"

#define QUADS   ((unsigned char *)0x5D44E0)
#define INK     0xFF0A050Fu
#define RGBA(r, g, b, a) (((unsigned)(a) << 24) | ((unsigned)(r) << 16) | ((unsigned)(g) << 8) | (unsigned)(b))
#define CLEAR(col) ((col) & 0x00FFFFFFu)

typedef struct { float x, y; unsigned c; } V;

static V v(float x, float y, unsigned col) { V r; r.x = x; r.y = y; r.c = col; return r; }

static void vert(unsigned char *q, const V *p, const Ctx *c)
{
    *(volatile float *)q = p->x + c->dx;
    *(volatile float *)(q + 4) = c->H - p->y;
    *(volatile unsigned *)(q + 0x18) = fade(c, p->c);
}

/* corners clockwise on screen: top-left, top-right, bottom-right, bottom-left */
static void quad(Ctx *c, V tl, V tr, V br, V bl)
{
    const volatile unsigned *ctx = c->d->ctx;
    unsigned char *q;
    unsigned n;
    c->d->fill(c->d->ctx, 0.0f, 0.0f, 1.0f, 1.0f, 0);
    n = ctx[3];
    if (!n || n > 12) return;
    q = QUADS + (n - 1) * 0x90;
    vert(q, &tl, c);
    vert(q + 0x24, &bl, c);
    vert(q + 0x48, &tr, c);
    vert(q + 0x6C, &br, c);
}

/* any three points */
static void tri(Ctx *c, V a, V b, V d)
{
    if ((b.x - a.x) * (d.y - a.y) - (b.y - a.y) * (d.x - a.x) < 0.0f) quad(c, a, d, b, b);
    else quad(c, a, b, d, d);
}

/* one pixel of fade outside the edge a->b of a clockwise shape */
static void soft(Ctx *c, V a, V b)
{
    float dx = b.x - a.x, dy = b.y - a.y, len = fsqrt_(dx * dx + dy * dy), nx, ny;
    if (len < 0.5f) return;
    nx = dy / len; ny = -dx / len;
    quad(c, v(a.x + nx, a.y + ny, CLEAR(a.c)), v(b.x + nx, b.y + ny, CLEAR(b.c)), b, a);
}

/* convex, clockwise; bit i of edges fades the edge from p[i] to the next point */
static void shape(Ctx *c, const V *p, int n, unsigned edges)
{
    int i;
    for (i = 1; i < n - 1; i += 2) quad(c, p[0], p[i], p[i + 1], p[i + 2 < n ? i + 2 : i + 1]);
    for (i = 0; i < n; i++)
        if (edges >> i & 1) soft(c, p[i], p[i + 1 < n ? i + 1 : 0]);
}

static void box(Ctx *c, float x0, float y0, float x1, float y1, unsigned tl, unsigned tr, unsigned br, unsigned bl)
{
    quad(c, v(x0, y0, tl), v(x1, y0, tr), v(x1, y1, br), v(x0, y1, bl));
}

static void line(Ctx *c, float ax, float ay, float bx, float by, float w, unsigned col)
{
    float dx = bx - ax, dy = by - ay, len = fsqrt_(dx * dx + dy * dy), ox, oy;
    V a, b, d, e;
    if (len < 0.5f) return;
    ox = dy / len * w * 0.5f; oy = -dx / len * w * 0.5f;
    a = v(ax + ox, ay + oy, col); b = v(bx + ox, by + oy, col);
    d = v(bx - ox, by - oy, col); e = v(ax - ox, ay - oy, col);
    quad(c, a, b, d, e);
    soft(c, a, b);
    soft(c, d, e);
}

static unsigned mix(unsigned a, unsigned b, int t)          /* t 0..256 */
{
    unsigned r = 0, s;
    for (s = 0; s < 32; s += 8)
        r |= (unsigned)(((int)(a >> s & 255) * (256 - t) + (int)(b >> s & 255) * t) >> 8) << s;
    return r;
}

/* a box with the top left and bottom right corners cut, shaded from its four corner colours */
static void facet(Ctx *c, float x0, float y0, float x1, float y1, float cut,
                  unsigned tl, unsigned tr, unsigned br, unsigned bl)
{
    float xy[12], w = x1 - x0, h = y1 - y0;
    V p[6];
    int i;
    xy[0] = x0 + cut; xy[1] = y0;  xy[2] = x1; xy[3] = y0;       xy[4] = x1; xy[5] = y1 - cut;
    xy[6] = x1 - cut; xy[7] = y1;  xy[8] = x0; xy[9] = y1;       xy[10] = x0; xy[11] = y0 + cut;
    for (i = 0; i < 6; i++) {
        float x = xy[2 * i], y = xy[2 * i + 1];
        int u = (int)((x - x0) / w * 256.0f), t = (int)((y - y0) / h * 256.0f);
        p[i] = v(x, y, mix(mix(tl, tr, u), mix(bl, br, u), t));
    }
    shape(c, p, 6, 1u << 2 | 1u << 5);
}

/* ---------------------------------------------------------------------------------------------- the pieces */
/* Each tab has its own hand-placed arrangement, on a 1280 x 720 page: a gradient (corners TL TR BR BL) and eight
 * shards (three points and an alpha).  A tab change glides one arrangement into the next. */
static const unsigned SKY[NTABS][4] = {
    { RGBA(34, 20, 58, 255), RGBA(20, 16, 40, 255), RGBA(12, 10, 24, 255), RGBA(40, 16, 52, 255) },      /* Screen   */
    { RGBA(50, 18, 60, 255), RGBA(24, 16, 44, 255), RGBA(16, 10, 28, 255), RGBA(30, 16, 50, 255) },      /* Graphics */
    { RGBA(22, 22, 60, 255), RGBA(18, 24, 48, 255), RGBA(10, 12, 26, 255), RGBA(34, 18, 58, 255) },      /* World    */
    { RGBA(26, 14, 46, 255), RGBA(44, 20, 60, 255), RGBA(18, 10, 30, 255), RGBA(20, 14, 40, 255) },      /* Camera   */
    { RGBA(40, 18, 50, 255), RGBA(22, 14, 40, 255), RGBA(14, 8, 22, 255), RGBA(48, 18, 54, 255) } };     /* Controls */
static const short SHARD[NTABS][8][7] = {
    { { 1280, 0, 900, 0, 1180, 330, 22 },     { 1280, 0, 1180, 330, 1280, 520, 12 },   { 1180, 330, 990, 190, 1060, 90, 16 },
      { 0, 720, 0, 420, 170, 640, 20 },       { 0, 720, 170, 640, 430, 720, 12 },      { 170, 640, 90, 505, 250, 560, 14 },
      { 900, 0, 760, 0, 905, 95, 10 },        { 1280, 520, 1210, 720, 1280, 720, 16 } },
    { { 0, 0, 390, 0, 100, 270, 22 },         { 0, 0, 100, 270, 0, 450, 12 },          { 100, 270, 270, 130, 360, 260, 14 },
      { 1280, 720, 1280, 370, 1080, 610, 20 },{ 1280, 720, 1080, 610, 820, 720, 12 },  { 1080, 610, 1190, 440, 970, 530, 14 },
      { 470, 0, 640, 0, 530, 80, 10 },        { 0, 590, 70, 720, 0, 720, 16 } },
    { { 0, 720, 540, 720, 220, 540, 18 },     { 540, 720, 220, 540, 660, 600, 10 },    { 640, 720, 900, 550, 1030, 720, 14 },
      { 1280, 720, 1030, 720, 1280, 450, 22 },{ 1280, 0, 1140, 0, 1280, 250, 16 },     { 1280, 250, 1170, 320, 1280, 450, 12 },
      { 0, 120, 110, 240, 0, 380, 14 },       { 900, 550, 1140, 490, 1030, 720, 10 } },
    { { 1280, 0, 1060, 0, 1230, 440, 20 },    { 1060, 0, 960, 130, 1230, 440, 10 },    { 1280, 720, 1110, 720, 1220, 370, 22 },
      { 0, 720, 0, 230, 140, 550, 16 },       { 0, 720, 140, 550, 320, 720, 14 },      { 140, 550, 230, 390, 260, 610, 12 },
      { 0, 0, 220, 0, 0, 160, 14 },           { 690, 720, 800, 630, 920, 720, 12 } },
    { { 0, 0, 0, 340, 160, 150, 20 },         { 0, 340, 160, 150, 220, 390, 12 },      { 0, 340, 220, 390, 0, 570, 16 },
      { 1280, 0, 740, 0, 1130, 140, 14 },     { 1280, 0, 1130, 140, 1280, 320, 20 },   { 1130, 140, 1000, 260, 1190, 300, 14 },
      { 1280, 720, 1040, 720, 1280, 550, 12 },{ 320, 720, 430, 640, 580, 720, 12 } } };

/* a slow -1..1 swing, close enough to a sine */
static float wave(unsigned t, unsigned period, unsigned phase)
{
    float u = (float)((t + phase) % period) / (float)period;
    float s = u < 0.5f ? 4.0f * u - 1.0f : 3.0f - 4.0f * u;
    return s * (1.5f - 0.5f * s * s);
}

/* a shard point drifts a little; one that sits on the edge of the screen stays there */
static float drift(float at, float max, float by)
{
    float room = at < max - at ? at : max - at;
    float w = room / 60.0f;
    return at + by * (w < 0.0f ? 0.0f : w > 1.0f ? 1.0f : w);
}

/* one tab's eight shards.  grow (per shard, 0..256): 0 = flat against the nearest screen edge, 256 = in place */
static void shards(Ctx *c, int tab, int since, int leaving, unsigned now)
{
    float sx = c->W / 1280.0f, k = c->H / 720.0f;
    int i, j;
    for (i = 0; i < 8; i++) {
        const short *a = SHARD[tab][i];
        int grow = leaving ? 256 - ease(since - i * 6, 180) : ease(since - 40 - i * 10, 260);
        int mx = a[0] + a[2] + a[4], my = a[1] + a[3] + a[5];           /* three times the middle */
        int dl = mx * 9, dr = (3840 - mx) * 9, dt = my * 16, db = (2160 - my) * 16;
        int axis = 0, edge = 0, near = dl;                              /* which edge it grows out of */
        unsigned alpha = (unsigned)(a[6] * grow) >> 8;
        float p[6];
        if (dr < near) { near = dr; edge = 1280; }
        if (dt < near) { near = dt; axis = 1; edge = 0; }
        if (db < near) { axis = 1; edge = 720; }
        if (!alpha) continue;
        for (j = 0; j < 6; j++) {
            int n = j >> 1;
            float at = (float)a[j];
            float by = 14.0f * wave(now, 9000u + 800u * (unsigned)((i + n + (j & 1) * 2) % 5), (unsigned)(i * 6 + j) * 1900u);
            float max = j & 1 ? 720.0f : 1280.0f;
            at = drift(at, max, by);
            if ((j & 1) == axis) at = (float)edge + (at - (float)edge) * (float)grow / 256.0f;
            p[j] = at * (j & 1 ? k : sx);
        }
        tri(c, v(p[0], p[1], RGBA(196, 130, 255, alpha * 2)), v(p[2], p[3], RGBA(196, 130, 255, alpha / 3)),
            v(p[4], p[5], RGBA(255, 150, 220, alpha)));
    }
}

/* from, to: tabs; e: how far the colours have got, 0..256; since: ms since the change */
static void background(Ctx *c, int from, int to, int e, int since)
{
    unsigned G[4], now = ((unsigned (*)(void))0x19982D)();
    int i, j;
    for (i = 0; i < 4; i++) G[i] = mix(SKY[from][i], SKY[to][i], e);
    for (j = 0; j < 3; j++)                         /* a 4 x 3 grid so no diagonal seam shows */
        for (i = 0; i < 4; i++) {
            unsigned q[4];
            int n;
            for (n = 0; n < 4; n++) {
                int u = (i + (n == 1 || n == 2)) * 64, s = (j + (n >= 2)) * 256 / 3;
                q[n] = mix(mix(G[0], G[1], u), mix(G[3], G[2], u), s);
            }
            box(c, c->W * (float)i / 4.0f, c->H * (float)j / 3.0f, c->W * (float)(i + 1) / 4.0f,
                c->H * (float)(j + 1) / 3.0f, q[0], q[1], q[2], q[3]);
        }
    if (from != to && since < 240) shards(c, from, since, 1, now);
    shards(c, to, since, 0, now);
}

/* the crystal cluster beside the title, h pixels tall */
static void cluster(Ctx *c, float x, float y, float h)
{
    float s = h / (float)ART_H, w = h / 36.0f;
    const unsigned char *a = ART;
    V p[8], mid;
    int i, n;
    if (w < 1.0f) w = 1.0f;
    while (*a != 255) {
        unsigned col = ART_COL[*a++];
        n = *a++;
        for (i = 0; i < n; i++, a += 2) p[i] = v(x + a[0] * s, y + a[1] * s, col);
        shape(c, p, n, 0);
        for (i = 0; i < n; i++) {
            V *q = &p[i + 1 < n ? i + 1 : 0];
            line(c, p[i].x, p[i].y, q->x, q->y, w, INK);
        }
    }
    for (i = 0; i < 8; i++) p[i] = v(x + STAR[2 * i] * s, y + STAR[2 * i + 1] * s, 0xFFFFFFFFu);
    mid = v((p[0].x + p[4].x) * 0.5f, (p[0].y + p[4].y) * 0.5f, 0xFFFFFFFFu);
    for (i = 0; i < 8; i++) tri(c, mid, p[i], p[(i + 1) & 7]);
    for (i = 0; i < 8; i++) {
        soft(c, p[i], p[(i + 1) & 7]);
    }
}

static void tab_face(Ctx *c, float x0, float y0, float x1, float y1, int on)
{
    float k = c->H / 720.0f, cut = 14.0f * k;
    if (!on) {
        facet(c, x0, y0, x1, y1, cut, RGBA(255, 255, 255, 30), RGBA(255, 255, 255, 30),
              RGBA(255, 255, 255, 10), RGBA(255, 255, 255, 10));
        return;
    }
    facet(c, x0, y0, x1, y1, cut, RGBA(178, 84, 142, 255), RGBA(150, 66, 128, 255),
          RGBA(92, 40, 90, 255), RGBA(108, 50, 98, 255));
    box(c, x0 + cut, y0, x1, y0 + 1.6f * k, RGBA(255, 214, 240, 220), RGBA(255, 214, 240, 40),
        RGBA(255, 214, 240, 40), RGBA(255, 214, 240, 220));
}

static void underline(Ctx *c, float x0, float x1, float y1)
{
    float k = c->H / 720.0f;
    box(c, x0, y1 - 4.0f * k, x1 - 14.0f * k, y1, PINK, PINK, PINK, PINK);
}

/* the selected row, with a glint that crosses it every few seconds */
static void highlight(Ctx *c, float x0, float y0, float x1, float y1)
{
    float k = c->H / 720.0f, cut = 12.0f * k, h = y1 - y0, w = x1 - x0, bar = 4.0f * k;
    unsigned edge = RGBA(255, 190, 230, 255), t = ((unsigned (*)(void))0x19982D)() % 3200u;
    facet(c, x0, y0, x1, y1, cut, RGBA(196, 80, 148, 240), RGBA(120, 48, 104, 40),
          RGBA(120, 48, 104, 45), RGBA(188, 76, 144, 240));
    box(c, x0, y0 + cut, x0 + bar, y1, edge, edge, edge, edge);
    line(c, x0 + bar * 0.35f, y0 + cut + bar * 0.35f, x0 + cut + bar * 0.35f, y0 + bar * 0.35f, bar * 0.75f, edge);
    box(c, x0 + cut, y0, x0 + w * 0.6f, y0 + 1.6f * k, RGBA(255, 220, 244, 210), RGBA(255, 220, 244, 0),
        RGBA(255, 220, 244, 0), RGBA(255, 220, 244, 210));
    if (t < 1200u) {
        float s = h * 0.55f, span = w - 2.0f * cut - s - 48.0f * k;
        float gx = x0 + cut + span * (float)t / 1200.0f, wide = 26.0f * k;
        unsigned fade = t < 200u ? t : t > 1000u ? 1200u - t : 200u, i;
        for (i = 0; i < 2; i++) {
            V p[4];
            unsigned col = RGBA(255, 255, 255, (i ? 26u : 34u) * fade / 200u);
            p[0] = v(gx + s, y0, col); p[1] = v(gx + s + wide, y0, col);
            p[2] = v(gx + wide, y1, col); p[3] = v(gx, y1, col);
            shape(c, p, 4, 1u << 1 | 1u << 3);
            gx += 40.0f * k; wide = 8.0f * k;
        }
    }
}

static void rule(Ctx *c, float x0, float y, float x1)
{
    float k = c->H / 720.0f, h = 2.0f * k, mid = (x0 + x1) * 0.5f;
    unsigned a = RGBA(244, 161, 208, 230), b = RGBA(244, 161, 208, 110), z = RGBA(244, 161, 208, 0);
    if (h < 1.6f) h = 1.6f;
    box(c, x0, y, mid, y + h, a, b, b, a);
    box(c, mid, y, x1, y + h, b, z, z, b);
}

/* a cut gem: filled when chosen, an outline when not */
static void gem(Ctx *c, float cx, float cy, float r, int on)
{
    static const signed char D[5][2] = { { 0, -1 }, { 1, 0 }, { 0, 1 }, { -1, 0 }, { 0, -1 } };
    static const unsigned FACE[4] = { RGBA(255, 190, 228, 255), RGBA(214, 92, 160, 255),
                                      RGBA(236, 128, 190, 255), RGBA(255, 232, 248, 255) };
    float in = r * 0.72f;
    int i;
    for (i = 0; i < 4; i++) {
        unsigned col = on ? FACE[i] : RGBA(188, 208, 220, 140);
        V a = v(cx + r * D[i][0], cy + r * D[i][1], col), b = v(cx + r * D[i + 1][0], cy + r * D[i + 1][1], col);
        if (on) tri(c, v(cx, cy, col), a, b);
        else quad(c, a, b, v(cx + in * D[i + 1][0], cy + in * D[i + 1][1], col), v(cx + in * D[i][0], cy + in * D[i][1], col));
        soft(c, a, b);
    }
}

/* one step of a slider */
static void segment(Ctx *c, float x0, float y0, float x1, float y1, int on)
{
    float k = c->H / 720.0f, sk = 5.0f * k;
    V p[4];
    p[0] = v(x0 + sk, y0, on ? RGBA(255, 208, 236, 255) : RGBA(188, 208, 220, 72));
    p[1] = v(x1 + sk * 0.4f, y0, on ? RGBA(246, 162, 210, 255) : RGBA(188, 208, 220, 72));
    p[2] = v(x1 - sk * 0.6f, y1, on ? RGBA(196, 78, 148, 255) : RGBA(188, 208, 220, 40));
    p[3] = v(x0, y1, on ? RGBA(214, 96, 164, 255) : RGBA(188, 208, 220, 40));
    shape(c, p, 4, 1u << 1 | 1u << 3);
}

/* a round pad button in its own colour */
static void button(Ctx *c, float cx, float cy, float r, unsigned top, unsigned bottom)
{
    static const signed char U[17] = { 100, 92, 71, 38, 0, -38, -71, -92, -100, -92, -71, -38, 0, 38, 71, 92, 100 };
    V p[16];
    int i;
    for (i = 0; i < 16; i++) {
        float x = U[i] * r / 100.0f, y = U[(i + 12) & 15] * r / 100.0f;
        p[i] = v(cx + x, cy + y, mix(top, bottom, (int)((y + r) / (2.0f * r) * 256.0f)));
    }
    shape(c, p, 16, 0xFFFF);
}

/* the help line at the bottom: \1 = A, \2 = B, \3 = left and right, \4 = LT and RT */
static void footer(Ctx *c, float x, float y, float px, const char *s)
{
    float k = c->H / 720.0f;
    char run[96];
    int n;
    for (;;) {
        for (n = 0; *s && (unsigned char)*s > 4 && n < 95; ) run[n++] = *s++;
        run[n] = 0;
        if (n) x += text(c, x, y, px, HINT, run, 0);
        if (!*s) return;
        if (*s <= 2) {
            float r = px * 0.48f, cx = x + r;
            if (*s == 1) button(c, cx, y - px * 0.2f, r, RGBA(122, 224, 88, 255), RGBA(72, 140, 52, 255));
            else button(c, cx, y - px * 0.2f, r, RGBA(255, 88, 88, 255), RGBA(170, 46, 46, 255));
            text(c, cx, y, px * 0.9f, WHITE, *s == 1 ? "A" : "B", 2);
            x = cx + r;
        } else {
            const char *tag[2];
            int i;
            tag[0] = *s == 3 ? "<" : "LT";
            tag[1] = *s == 3 ? ">" : "RT";
            for (i = 0; i < 2; i++) {
                float w = width(tag[i], px), min = px * 0.67f;
                w = (w > min ? w : min) + px * 0.45f;
                facet(c, x, y - px * 0.66f, x + w, y + px * 0.27f, 6.0f * k, RGBA(255, 255, 255, 36),
                      RGBA(255, 255, 255, 36), RGBA(255, 255, 255, 36), RGBA(255, 255, 255, 36));
                text(c, x + w * 0.5f, y, px, WHITE, tag[i], 2);
                x += w + px * 0.19f;
            }
        }
        s++;
    }
}
