/* display_page.c - the game's own Display page, included by crystal_menu.c.
 *
 * Every setting on it now lives in Crystal Config, so the page only leads there: a short welcome with the prompt
 * on the bottom line, which is the line that is highlighted.  (The cursor itself stays on the top slot, where A
 * opens Crystal Config.)  The page heading and the value widgets are not drawn.
 *
 * Nothing is changed unless the game's stock menu scene is there (344 objects); a mod pack with a menu of its
 * own is left exactly as it is.  Changes to scene objects last only while the scene is being drawn. */

#define OBJ 0x110u
#define IS_PTR(p) (((p) & 3u) == 0 && (p) - 0x10000u <= 0x7FFCFFFFu)

/* the children of a scene group, if it is one and has exactly n */
static unsigned kids(unsigned group, unsigned n)
{
    unsigned list, base;
    if (!IS_PTR(group) || U32(group) != 1 || U32(group + 0xB4) != n) return 0;
    list = U32(group + 0xB0);
    if (!IS_PTR(list) || U32(list + 4) != n || U32(list + 0xC) != OBJ) return 0;
    base = U32(list);
    return IS_PTR(base) ? base : 0;
}

void popup_render(const unsigned *st, unsigned font);

static unsigned menu_scene(void)
{
    unsigned m = U32(0x5A4B6C);
    if (U32(0x5A4B68) != 0x2B2690 || !IS_PTR(m)) return 0;
    return kids(U32(m + 0x24), 0x158);
}

#define F32(a) (*(volatile float *)(a))
#define PROMPT_ROW 4
#define PROMPT_OBJ U32(0x5D4094)        /* the prompt line's object, while the scene being drawn has drawn it */

static int on_display_page(void) { return U32(0x5A5218) == 6 && U32(0x5A521C) == 6; }

/* the page heading, as the game's text files have it (English, French, German, Italian, Spanish) */
static int is_heading(const unsigned short *s)
{
    static const char NAME[5][10] = { "DISPLAY", "AFFICHAGE", "ANZEIGE", "VIDEO", "PANTALLA" };
    int i, k;
    if (!IS_PTR((unsigned)s & ~3u)) return 0;
    for (i = 0; i < 5; i++) {
        for (k = 0; NAME[i][k] && (s[k] < 128 && (s[k] & ~32) == NAME[i][k]); k++) ;
        if (!NAME[i][k] && !s[k]) return 1;
    }
    return 0;
}

/* The text being drawn: the string to draw, or 0 to draw nothing.  Objects (of the 344): 300-304 and 307-311 are
 * the five row labels and their second copies; 298, 299, 305 and 306 hold the On/Off and radar value texts. */
__attribute__((used)) const void *dsp_text(unsigned obj, const void *str, unsigned font)
{
    static const unsigned short ROW[5][32] = {      /* R, M and L lower case: see fix() */
        u"WElCOmE TO CrYSTAl EDITION", u"All SETTINGS NOW lIVE IN", u"CrYSTAl CONFIG", u"ENJOY YOUr STAY IN VICE CITY",
        u"PrESS    TO ENTEr" };                     /* the gap is for the A button, drawn over the page */
    static const unsigned short VALUES[4][2] = { { 298, 4 }, { 299, 4 }, { 305, 4 }, { 306, 6 } };
    unsigned base = menu_scene(), d, i;
    if (!base) return str;
    d = obj - base;
    if (d % OBJ == 0) {
        unsigned n = d / OBJ, row_no = n - 307 < 5 ? n - 307 : n - 300;
        if (row_no < 5) {
            if (row_no != PROMPT_ROW) return ROW[row_no];
            if (!on_display_page()) return 0;   /* the prompt line waits until the page is entered */
            PROMPT_OBJ = obj;                   /* its A button is drawn after the scene, in the line's own font */
            if (IS_PTR(font) && U32(font + 0x12C) == 0x1A76F0) U32(0x5D4068) = font;
            return ROW[row_no];
        }
    }
    for (i = 0; i < 4; i++) {
        unsigned k = kids(base + VALUES[i][0] * OBJ, VALUES[i][1]);
        if (k && obj - k < VALUES[i][1] * OBJ && (obj - k) % OBJ == 0) return 0;
    }
    if ((U32(0x5A5218) == 6 || U32(0x5A521C) == 6) && is_heading(str)) return 0;
    return str;
}

__asm__(".text\n.globl dsp_text_entry\ndsp_text_entry:\n"      /* in place of the jmp to the text routine; ebx = object */
        "  pushal\n  pushl 36(%esp)\n  pushl 44(%esp)\n  pushl %ebx\n  call dsp_text\n  addl $12, %esp\n"
        "  testl %eax, %eax\n  jz 1f\n  movl %eax, 40(%esp)\n  popal\n  jmp G_TEXT\n"
        "1: popal\n  ret\n");

/* The A button on the bottom line.  The popup's renderer sets up the 2D state for us: it is handed a state block
 * that starts with PROMPT_MAGIC, which keeps its backdrop off (popup_fill) and lands in dsp_icon (menu_draw_entry)
 * with the button's place in the two words after. */
#define PROMPT_MAGIC 0x41427574u

static void prompt_button(void)
{
    unsigned st[62];                                /* the menu may have no writable data of its own */
    volatile unsigned *clear = st;
    unsigned i;
    unsigned row = PROMPT_OBJ, font = U32(0x5D4068);
    union { float f; unsigned u; } x, y;
    if (!row || !font || U32(0x5D4240)) return;                             /* (the line was not drawn) */
    for (i = 0; i < 62; i++) clear[i] = 0;
    /* the scene is 640 x 480 stretched over the screen, y negative downwards; the gap in the line starts 55 font
     * units in and is 33 wide, a font unit being 1.25; on screen the space left between the words is centred a little to
     * the right of that, and their middle a little higher (measured off a 720p picture of the page) */
    x.f = (F32(row + 0x10 + 48) + (55.0f + 16.5f) * 1.25f + 5.75f) * (float)U32(0x2C090C) / 640.0f;
    y.f = -(F32(row + 0x10 + 52) + 19.0f) * (float)U32(0x2C0908) / 480.0f;
    st[0] = PROMPT_MAGIC; st[1] = x.u; st[2] = y.u;
    /* the renderer fits its text to a panel given here (left, right, x and y scale): wide and 1:1, so it can't
     * squeeze the letter or divide by nothing */
    st[0xCC / 4] = 0x461C4000u; st[0xE4 / 4] = st[0xE8 / 4] = 0x3F800000u;      /* 10000.0, 1.0 */
    popup_render(st, font);
}

/* The scene draw: the brightness bar (object 297) is left out, the highlight (objects 7 and 8) is drawn on the
 * bottom line wherever the game has it among the rows, and then the A button goes on. */
__attribute__((used)) unsigned dsp_draw(void *arg)
{
    unsigned base = menu_scene(), r, bar = 0, moved = 0, i;
    float was[2][3];
    if (base && (U32(base + 297 * OBJ + 8) & 4)) {
        bar = base + 297 * OBJ;
        U32(bar + 8) &= ~4u;
    }
    if (base && U32(0x5A5218) == 6)
        for (i = 0; i < 2; i++) {
            unsigned o = base + (7 + i) * OBJ;
            volatile float *m = (volatile float *)(o + 0x10);       /* m[0] width, m[12] x, m[13] y */
            if (m[0] > 0.99f && m[12] > 190.0f && m[12] < 340.0f && m[13] > -360.0f && m[13] < -150.0f) {
                was[i][0] = m[0]; was[i][1] = m[12]; was[i][2] = m[13];
                m[0] = 3.2f; m[12] = 329.75f; m[13] = -338.2f;
                U32(o + 8) |= 2;
                moved |= 1u << i;
            }
        }
    PROMPT_OBJ = 0;
    r = ((unsigned (*)(void *))0x1AF920)(arg);
    if (bar) U32(bar + 8) |= 4;
    for (i = 0; i < 2; i++)
        if (moved >> i & 1) {
            unsigned o = base + (7 + i) * OBJ;
            volatile float *m = (volatile float *)(o + 0x10);
            m[0] = was[i][0]; m[12] = was[i][1]; m[13] = was[i][2];
            U32(o + 8) |= 2;
        }
    if (base) prompt_button();
    return r;
}

/* replaces "call 0x5D65E5" at 0x5D69A9, the renderer's full screen backdrop (ebp-0x104 = its copy of the state) */
__asm__(".text\n.globl popup_fill\npopup_fill:\n"
        "  cmpl $0x41427574, -0x104(%ebp)\n  je 1f\n  jmp G_FILL\n1: ret\n"
        /* void popup_render(state, font): the popup's renderer, with registers and the FPU put back */
        ".globl popup_render\npopup_render:\n"
        "  push %ebp\n  mov %esp, %ebp\n  pushal\n  sub $528, %esp\n  and $-16, %esp\n  fxsave (%esp)\n  fninit\n  cld\n"
        "  push 12(%ebp)\n  push 8(%ebp)\n  mov $0x5D6634, %eax\n  call *%eax\n  add $8, %esp\n"
        "  fxrstor (%esp)\n  lea -32(%ebp), %esp\n  popal\n  pop %ebp\n  ret\n");

/* A button on its way to the menu: non-zero keeps it from the game.  0 up, 1 down, 2 left, 3 right, 4 A, 5 B.
 * Only while A would open Crystal Config (0x5D4080); otherwise the buttons stay the game's, so the page can't stick. */
__attribute__((used)) int dsp_pad(int index, int value)
{
    int r = ((int (*)(int, int))0x5D5CAA)(index, value);    /* what was already there: it also notes the A press */
    if (value != 0x80 || (unsigned)index > 4 || U32(0x5D4230)) return r;
    if (!U32(0x5D4080) || U32(0x5A5218) != 6 || U32(0x5A521C) != 6 || !menu_scene()) return r;
    if (index == 0 && U32(0x5D4410) - 0x29 < 4) return r;       /* somehow below the top row: let it go back up */
    return 1;
}

/* One press in, one press out.  Entering the page is only a doorway: on the first frame its row is live Crystal Config
 * is opened as if A had been pressed there, and when Crystal Config closes the page is backed out of with a B of our
 * own.  DSP_STEP: 0 nothing yet, 1 asked to open, 2 open (or just closed), 3 done, waiting for the page to be left.
 * If it will not open, the page is left as it was, A and B working as before. */
#define DSP_STEP (*(volatile unsigned char *)0x600FF0)
#define DSP_AWAY (*(volatile unsigned char *)0x600FF1)

/* Start while Crystal Config is open goes straight back to the game.  The settings are written as B would write them,
 * the popup is dropped by the game's own reset, and the pause menu is ended as its EVENT_EndMenu (0x1853B5) does.
 * Pad slot 14 is Start (the slot the game reads to pause).  A Start that cancels a button capture stays that. */
#define START_NOW  (*(volatile short *)0x44108C)
#define START_WAS  (*(volatile short *)0x4410BA)
#define FE_OPEN    (*(volatile unsigned char *)0x5A4BB4)     /* frontend +0x4C */
#define FE_PAUSED  (*(volatile unsigned char *)0x5A4BD9)     /* +0x71: opened from the game */
#define FE_CREDITS (*(volatile unsigned char *)0x5A4BFC)     /* +0x94 */

void save_prefs(void);
int ctl_busy(void);
unsigned call_fn(unsigned fn, unsigned eax, unsigned ecx);

static int dsp_resume(void)
{
    if (U32(0x5D4230) != 2 || !START_NOW || START_WAS || ctl_busy()) return 0;
    if (!FE_OPEN || !FE_PAUSED || FE_CREDITS) return 0;
    save_prefs();
    call_fn(0x5E7CCB, 0, 0);
    __asm__ volatile("pushal\n xor %%eax, %%eax\n mov $0x5D52EB, %%ecx\n call *%%ecx\n"     /* popup: closed */
                     " mov $0x18928B, %%eax\n call *%%eax\n movl $10, 0x10(%%eax)\n"        /* as the game's Start */
                     " mov $0x5A4B68, %%ecx\n mov $0x1853B5, %%eax\n call *%%eax\n popal"
                     : : : "memory", "cc");
    DSP_STEP = 3;                                   /* done with this visit: no A, no B of our own */
    return 1;
}

__attribute__((used)) void dsp_auto(void)
{
    if (dsp_resume()) { ((void (*)(void))0x5D5D47)(); return; }
    int here = U32(0x5A5218) == 6 && U32(0x5A521C) == 6;
    int live = here && U32(0x5D4080) && U32(0x5D4410) == 0x28 && menu_scene();
    if (U32(0x5D4230)) { DSP_STEP = 2; DSP_AWAY = 0; }
    else if (!here) { DSP_STEP = 0; DSP_AWAY = 0; }
    else if (!live) { if (DSP_STEP && ++DSP_AWAY > 8) { DSP_STEP = 0; DSP_AWAY = 0; } }
    else {
        DSP_AWAY = 0;
        if (DSP_STEP == 0) {            /* opening takes A both noted and held: the pad's own A is long released */
            U32(0x5D4070) = 4; U32(0x5D4074) = 0x10; DSP_STEP = 1; }
        else if (DSP_STEP == 2) {
            DSP_STEP = 3;                   /* 0x1832E8: the menu's own button routine; 5 is B */
            __asm__ volatile("pushal\n push $0x80\n mov $5, %%edx\n mov $0x5A4B68, %%eax\n"
                             " mov $0x1832E8, %%ecx\n call *%%ecx\n popal" : : : "memory", "cc");
        } else if (DSP_STEP == 1) DSP_STEP = 3;
    }
    ((void (*)(void))0x5D5D47)();           /* what was here: it acts on the press */
}
