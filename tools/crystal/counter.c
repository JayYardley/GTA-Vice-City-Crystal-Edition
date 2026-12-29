/* The frame rate and memory counter.  Off unless Counter=1 (basic) or 2 (advanced) in CrystalHD.ini.  It has a row of
 * its own in screen calibration, handled with the cheat menu's (cheats.c).
 * Drawn at the end of the 2D pass, during play only. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed char s8;
#define U8(a)   (*(volatile u8 *)(a))
#define U16(a)  (*(volatile u16 *)(a))
#define U32(a)  (*(volatile u32 *)(a))
#define I32(a)  (*(volatile int *)(a))
#define F32(a)  (*(volatile float *)(a))
/* A game address the compiler must not fold into other arithmetic: the 1.1 port rewrites addresses as it finds them. */
#define GAME(a) __extension__({ u32 g_; __asm__("movl $" #a ",%0" : "=r"(g_)); g_; })

/* the settings, at a fixed place for the Crystal Config menu */
#define MODE    U8(0x609FF4)            /* 0 off, 1 basic, 2 advanced */
#define OFF_X   S8(0x609FF5)            /* offset from the top middle, percent of the screen */
#define OFF_Y   S8(0x609FF6)
#define SIZE    U8(0x609FF7)            /* percent, 0 = 100 */
#define S8(a)   (*(volatile s8 *)(a))

static u32 ticks(void) { return ((u32 (*)(void))0x19982D)(); }                  /* real milliseconds */
static u32 bits(float f) { union { float f; u32 u; } v; v.f = f; return v.u; }

/* ------------------------------------------------------------------------------------------------ figures */
static struct {
    u32 fps, frame, worst;              /* frame and worst: tenths of a millisecond, milliseconds */
    u32 free, total, used, budget;      /* tenths of a megabyte */
    u32 peds, cars;
} now;

static u32 pool_count(u32 pool)
{
    u32 n = 0;
    int i, size;
    if (!pool) return 0;
    size = I32(pool + 8);
    for (i = 0; i < size && i < 1000; i++) n += !(U8(U32(pool + 4) + i) & 0x80);
    return n;
}

static void gather(void)
{
    u32 m[9], i;
    for (i = 0; i < 9; i++) m[i] = 0;
    m[0] = sizeof m;                                                    /* MM_STATISTICS */
    ((int (__attribute__((stdcall)) *)(u32 *))U32(GAME(0x28E060)))(m);  /* MmQueryStatistics */
    now.total = m[1] * 10u / 256u;                                      /* 4 KB pages */
    now.free = m[2] * 10u / 256u;
    now.used = (U32(GAME(0x39BE98)) >> 10) * 10u / 1024u;               /* what streaming holds, and may */
    now.budget = (U32(GAME(0x2C56E8)) >> 10) * 10u / 1024u;
    now.peds = pool_count(U32(GAME(0x3CFCBC)));
    now.cars = pool_count(U32(GAME(0x3CFCC0)));
}

/* once a frame: the figures shown change twice a second, so they can be read */
static void sample(void)
{
    static u32 last, sum, frames, worst;
    u32 t = ticks(), d = t - last;
    if (last && d < 1000u) {                                            /* longer is a load, not a frame */
        sum += d;
        frames++;
        if (d > worst) worst = d;
    }
    last = t;
    if (sum < 500u) return;
    now.fps = (frames * 1000u + sum / 2u) / sum;
    now.frame = (sum * 10u + frames / 2u) / frames;
    now.worst = worst;
    sum = frames = worst = 0;
    gather();
}

/* ------------------------------------------------------------------------------------------------ drawing */
#define RGBA(r, g, b, a) ((u32)(r) | (u32)(g) << 8 | (u32)(b) << 16 | (u32)(a) << 24)
#define WHITE RGBA(255, 255, 255, 255)
#define SOFT  RGBA(196, 184, 214, 255)
#define GREEN RGBA(122, 224, 88, 255)
#define AMBER RGBA(255, 196, 64, 255)
#define RED   RGBA(255, 84, 104, 255)

static float ux, uy;                                        /* screen pixels per unit */

static void box(float x1, float y1, float x2, float y2, u32 rgba)
{
    float rect[4] = { x1, y2, x2, y1 };
    u32 c = rgba, a = (u32)rect, d = (u32)&c;
    __asm__ volatile("call *%2" : "+a"(a), "+c"(d) : "r"(0x1259D5u) : "edx", "memory", "cc");
}

static void text(float x, float y, float size, u32 rgba, int right, const char *s)
{
    static u16 w[32];
    u32 a, fn = 0x113D9F, px = bits(x), py = bits(y);
    int i;
    for (i = 0; s[i] && i < 31; i++) w[i] = (u8)s[i];
    w[i] = 0;
    F32(0x5185EC) = 0.56f * size * ux;
    F32(0x5185F0) = 0.90f * size * uy;
    U32(0x5185E8) = rgba;
    U8(0x518600) = 0; U8(0x518601) = 0; U8(0x518602) = (u8)right;
    a = (u32)w;
    __asm__ volatile("pushl %3\n pushl %2\n call *%1\n add $8,%%esp" : "+a"(a) : "r"(fn), "m"(px), "m"(py)
                     : "ecx", "edx", "memory", "cc");
}

/* how wide the game will print it: its own advance table, scaled as text() scales */
static float width(const char *s, float size)
{
    const short *adv = (const short *)GAME(0x2C4A7C);
    int w = 0;
    while (*s) w += adv[(u8)*s++ - ' '];
    return (float)w * 0.56f * size * ux;
}

/* "123" or, with one decimal, "12.3", followed by tail */
static char *num(u32 v, int decimal, const char *tail)
{
    static char out[4][24];
    static int turn;
    char *o = out[turn = (turn + 1) & 3], d[12];
    int n = 0, i = 0;
    if (decimal) { d[n++] = (char)('0' + v % 10u); d[n++] = '.'; v /= 10u; }
    do { d[n++] = (char)('0' + v % 10u); v /= 10u; } while (v && n < 11);
    while (n) o[i++] = d[--n];
    while (*tail && i < 23) o[i++] = *tail++;
    o[i] = 0;
    return o;
}

/* a small cut stone, built from slices */
static void gem(float x, float y)
{
    int i;
    for (i = -5; i <= 5; i++) {
        float half = (float)(5 - (i < 0 ? -i : i)) * 0.62f + 0.35f, top = y + (float)i * uy;
        box(x - half * ux, top, x, top + uy, RGBA(255, 176, 220, 255));
        box(x, top, x + half * ux, top + uy, RGBA(224, 62, 148, 255));
    }
}

static u32 fps_colour(u32 f) { return f >= 28u ? GREEN : f >= 20u ? AMBER : RED; }

static void frame_box(float x, float y, float w, float h)
{
    box(x, y, x + w, y + h, RGBA(14, 8, 24, 206));
    box(x, y, x + w, y + 1.5f * uy, RGBA(214, 52, 138, 255));
    box(x, y + h - 1.0f * uy, x + w, y + h, RGBA(120, 90, 150, 200));
}

static void panel(int demo, u32 ctx)
{
    float W = (float)I32(0x2C090C), H = (float)I32(0x2C0908), squeeze, unit, w, h, x, y;
    u32 keep[22];
    volatile u32 *font = (volatile u32 *)GAME(0x5185E8);             /* the game's text settings */
    int i, full = MODE == 2;
    squeeze = F32(0x5D4438) != 0.0f ? F32(0x5D4438) : F32(0x52A8EC);
    if (!(squeeze > 0.1f)) squeeze = 1.0f;
    unit = H / 480.0f * (float)(SIZE ? SIZE : 100) * 0.01f;
    uy = unit; ux = unit / squeeze;
    w = (full ? 158.0f : 164.0f) * ux;
    h = (full ? 124.0f : 23.0f) * uy;
    x = (W - w) * 0.5f + (float)OFF_X * W * 0.01f;
    y = 12.0f * H / 480.0f + (float)OFF_Y * H * 0.01f;
    if (x > W - w) x = W - w;
    if (y > H - h) y = H - h;
    if (x < 0.0f) x = 0.0f;
    if (y < 0.0f) y = 0.0f;

    for (i = 0; i < 22; i++) keep[i] = font[i];                      /* put back after */
    U8(0x518603) = 0; U8(0x518604) = 0; U8(0x518605) = 1;
    F32(0x5185F4) = 0.0f; F32(0x51860C) = 255.0f;
    F32(0x518614) = W * 2.0f; F32(0x518618) = W * 2.0f; F32(0x51861C) = 0.0f;
    U16(0x518620) = 1; U8(0x518622) = 0;
    U16(0x518628) = 0;

    frame_box(x, y, w, h);
    gem(x + 10.0f * ux, y + (full ? 10.0f : 11.0f) * uy);
    if (!full) {
        text(x + 44.0f * ux, y + 3.5f * uy, 0.86f, fps_colour(now.fps), 1, num(now.fps, 0, ""));
        text(x + 47.0f * ux, y + 7.0f * uy, 0.55f, SOFT, 0, "FPS");
        box(x + 70.0f * ux, y + 5.0f * uy, x + 71.0f * ux, y + h - 5.0f * uy, RGBA(120, 90, 150, 220));
        text(x + 108.0f * ux, y + 3.5f * uy, 0.86f, WHITE, 1, num(now.free, 1, ""));
        text(x + 111.0f * ux, y + 7.0f * uy, 0.55f, SOFT, 0, "MB FREE");
    } else {
        static const char *const label[7] = { "FPS", "Frame", "Worst", "RAM free", "Streaming", "People", "Vehicles" };
        const char *value[7];
        u32 colour[7];
        float ty = y + 4.0f * uy, right = x + w - 7.0f * ux;
        text(x + 20.0f * ux, ty, 0.62f, WHITE, 0, "PERFORMANCE");
        box(x, y + 19.0f * uy, x + w, y + 20.0f * uy, RGBA(214, 52, 138, 150));
        for (i = 0; i < 7; i++) colour[i] = WHITE;
        colour[0] = fps_colour(now.fps);
        if (now.used > now.budget) colour[4] = AMBER;
        value[0] = num(now.fps, 0, "");
        value[1] = num(now.frame, 1, " ms");
        value[2] = num(now.worst, 0, " ms");
        ty = y + 23.0f * uy;
        for (i = 0; i < 7; i++, ty += 14.0f * uy) {
            if (i == 3 || i == 4) {                     /* two figures: "free of fitted", "held of allowed" */
                const char *of = num(i == 3 ? (now.total + 5u) / 10u : (now.budget + 5u) / 10u, 0, " MB");
                float at = right - width(of, 0.62f) - 3.0f * ux;
                text(right, ty, 0.62f, SOFT, 1, of);
                text(at, ty, 0.62f, SOFT, 1, "/");
                text(at - width("/", 0.62f) - 3.0f * ux, ty, 0.62f, i == 4 ? colour[4] : WHITE, 1,
                     num(i == 3 ? now.free : now.used, 1, ""));
            } else
                text(right, ty, 0.62f, colour[i], 1, i < 3 ? value[i] : num(i == 5 ? now.peds : now.cars, 0, ""));
            text(x + 7.0f * ux, ty, 0.62f, SOFT, 0, label[i]);
        }
    }
    ((void (*)(void))0x113705)();                           /* CFont::DrawFonts */
    for (i = 0; i < 22; i++) font[i] = keep[i];
    if (demo) ((void (*)(u32, u32, float, float))0x5E3A2D)(ctx, 20, x + w * 0.5f, y + h * 0.5f);      /* selected */
}

/* ------------------------------------------------------------------------------------------------ from cheats.c */
void __attribute__((used)) cnt_frame(int show)
{
    if (!MODE) return;
    sample();
    if (show) panel(0, 0u);
}

void __attribute__((used)) cnt_sample(u32 ctx)              /* on the screen calibration screen */
{
    if (MODE) panel(1, ctx);
}

/* ------------------------------------------------------------------------------------------------ CrystalHD.ini */
void __attribute__((used)) cnt_ini_reset(void) { MODE = 0; OFF_X = 0; OFF_Y = 0; SIZE = 100; }

static void put_signed(char *o, int v)
{
    int m = v < 0 ? -v : v;
    o[0] = v < 0 ? '-' : '+';
    o[1] = (char)('0' + m / 10);
    o[2] = (char)('0' + m % 10);
}

/* at[]: where the four values sit in the section being written */
void __attribute__((used)) cnt_ini_write(char *buf, const u16 *at)
{
    int size = SIZE ? SIZE : 100;
    buf[at[0]] = (char)('0' + (MODE > 2 ? 0 : MODE));
    put_signed(buf + at[1], OFF_X);
    put_signed(buf + at[2], OFF_Y);
    buf[at[3]] = (char)('0' + size / 100);
    buf[at[3] + 1] = (char)('0' + size / 10 % 10);
    buf[at[3] + 2] = (char)('0' + size % 10);
}

static int number(const char *s, const char *end, const char *key, int lo, int hi, int *out)
{
    int neg = 0, v = 0, digits = 0;
    while (*key && s < end && *s == *key) { key++; s++; }
    if (*key) return 0;
    while (s < end && *s == ' ') s++;
    if (s < end && (*s == '+' || *s == '-')) neg = *s++ == '-';
    while (s < end && *s >= '0' && *s <= '9' && digits < 4) { v = v * 10 + (*s++ - '0'); digits++; }
    if (!digits || (s < end && *s != ' ' && *s != '\r' && *s != ';')) return 0;
    if (neg) v = -v;
    if (v < lo || v > hi) return 0;
    *out = v;
    return 1;
}

void __attribute__((used)) cnt_ini_line(const char *s, const char *end)
{
    int v;
    if (number(s, end, "Counter=", 0, 2, &v)) MODE = (u8)v;
    if (number(s, end, "CounterX=", -50, 50, &v)) OFF_X = (s8)v;
    if (number(s, end, "CounterY=", -5, 95, &v)) OFF_Y = (s8)v;
    if (number(s, end, "CounterSize=", 60, 160, &v)) SIZE = (u8)v;
}

__asm__(
    ".section .entry,\"ax\"\n"
    "  jmp cnt_ini_write\n"             /* 0: at CNT_VA, see cheats.c and controls.c */
    "  jmp cnt_ini_line\n"              /* 5 */
    "  jmp cnt_ini_reset\n"             /* 10 */
    "  jmp cnt_frame\n"                 /* 15 */
    "  jmp cnt_sample\n"                /* 20 */
);
