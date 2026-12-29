/* Trails, split into its parts (included by crystal_menu.c).
 *
 * The game's Trails flag (0x2C5258) drives two separate things:
 *   lighting  TimeCycle picks a brighter ambient set (0x12EFB1)
 *   the pass  (0x11D566) redraws the PREVIOUS frame, twice, tinted by the blur colour c, over the current one:
 *                 out = (1 - a) * now + (1 + 2a) c * prev1 + c * prev2,   a = 30/255
 *             The ghosting is the previous frame.  The rich colour is the same loop feeding on itself: on a still
 *             picture it settles at out = now * (1 - a) / (1 - 2c(1 + a)).
 * So the colour can be had without ghosting by multiplying the frame by that factor once (trl_tint), and the
 * ghosting without the colour by feeding the pass a grey of the same strength (trl_const).
 * The three bytes below are "part turned off", so zero keeps the game's Trails exactly as it was.
 */
#define TRAILS    U8(0x2C5258)
#define NOLIGHT   U8(0x600F54)
#define NOCOL     U8(0x600F55)
#define NOBLUR    U8(0x600F56)

#define TA   (30.0f / 255.0f)
#define GAIN (2.0f * (1.0f + TA))

static float trl_share(float c)                     /* how much of the settled picture comes from the loop */
{
    float s = GAIN * c;
    return s < 0.0f ? 0.0f : s > 0.6f ? 0.6f : s;
}

/* one untextured full-screen quad, out = frame * (colour + alpha): no texture reads, no earlier frame */
static void trl_tint(const unsigned char *bp)
{
    void (*rs)(int, int) = (void (*)(int, int))0x1CE490;
    void (*draw)(int, const void *, int, const void *, int) = (void (*)(int, const void *, int, const void *, int))0x1CE510;
    static const unsigned char at[3] = { 0x54, 0x5C, 0x58 };         /* red, green, blue of the blur colour */
    unsigned argb = 225;                                             /* alpha 225/255 = 1 - a */
    int i;
    for (i = 0; i < 3; i++) {
        float k = (1.0f - TA) / (1.0f - trl_share((float)*(const int *)(bp + at[i]) / 255.0f)) - (1.0f - TA);
        argb = argb << 8 | (unsigned)(k < 0.0f ? 0 : k > 1.0f ? 255 : (int)(k * 255.0f + 0.5f));
    }
    for (i = 0; i < 4; i++) U32(0x398038 + i * 0x1C) = argb;
    rs(1, 0);                                       /* no texture */
    rs(10, 9);                                      /* source x destination colour ... */
    rs(11, 5);                                      /* ... + destination x source alpha */
    draw(3, (const void *)0x398028, 4, (const void *)0x2C5268, 6);
    rs(10, 5);                                      /* as the routine had them */
    rs(11, 6);
    rs(1, *(const int *)(bp + 0x70));
}

/* 1: run the game's own pass */
__attribute__((used)) int trl_pick(const unsigned char *bp)
{
    if (TRAILS != 1) return 0;
    if (*(const int *)(bp + 0x78) == 1) return 1;   /* sniper view: the game draws nothing full-screen here anyway */
    if (!NOBLUR) return 1;
    if (!NOCOL) trl_tint(bp);
    return 0;
}

/* blur without the colour boost: the same share of earlier frames, in grey */
__attribute__((used)) void trl_const(unsigned char *bp)
{
    float *c0 = (float *)(bp - 0x48), *c1 = (float *)(bp - 0x58), s, w, g;
    int i;
    if (!NOCOL) return;
    s = trl_share((c0[0] + c0[1] + c0[2]) / 3.0f);
    w = s / (1.0f - TA + s);
    g = w / GAIN;
    for (i = 0; i < 3; i++) { c0[i] = g; c1[i] = g * 2.0f * TA; }
    c0[3] = w;
}

__asm__(
    ".text\n"
    ".globl trl_light\n"            /* replaces "mov al, [TRAILS]" in TimeCycle */
    "trl_light:\n"
    "  movb 0x2C5258, %al\n"
    "  cmpb $0, 0x600F54\n"
    "  je 1f\n"
    "  xorb %al, %al\n"
    "1: ret\n"
    ".globl trl_pass\n"             /* replaces "cmp byte [TRAILS], bl": equal = draw the pass */
    "trl_pass:\n"
    "  pushal\n"
    "  pushl %ebp\n"
    "  call trl_pick\n"
    "  addl $4, %esp\n"
    "  cmpl $1, %eax\n"
    "  popal\n"
    "  ret\n"
    ".globl trl_const_stub\n"       /* in front of the first SetPixelShaderConstant of the pass */
    "trl_const_stub:\n"
    "  pushal\n"
    "  pushl %ebp\n"
    "  call trl_const\n"
    "  addl $4, %esp\n"
    "  popal\n"
    "  pushl $0x278090\n"
    "  ret\n"
);
