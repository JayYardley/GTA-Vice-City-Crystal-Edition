/* display_page.c - the game's own Display page, included by crystal_menu.c.
 *
 * Every setting on it now lives in Crystal Config, so the page only leads there: the top row (where the cursor
 * starts) opens Crystal Config, the four rows under it are lines of text the cursor cannot reach, and the value
 * widgets are not shown.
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

static unsigned menu_scene(void)
{
    unsigned m = U32(0x5A4B6C);
    if (U32(0x5A4B68) != 0x2B2690 || !IS_PTR(m)) return 0;
    return kids(U32(m + 0x24), 0x158);
}

/* The text being drawn: the string to draw, or 0 to draw nothing.  Objects (of the 344): 300-304 and 307-311 are
 * the five row labels and their second copies; 298, 299, 305 and 306 hold the On/Off and radar value texts. */
__attribute__((used)) const void *dsp_text(unsigned obj, const void *str)
{
    static const unsigned short ROW[5][24] = {      /* R, M and L lower case: see fix() */
        u"CrYSTAl CONFIG", u"SCrEEN, HUD & GrAPHICS", u"WOrlD & CAmErA", u"CONTrOlS & mOD HUB", u"PrESS A TO OPEN" };
    static const unsigned short VALUES[4][2] = { { 298, 4 }, { 299, 4 }, { 305, 4 }, { 306, 6 } };
    unsigned base = menu_scene(), d, i;
    if (!base) return str;
    d = obj - base;
    if (d % OBJ == 0) {
        unsigned n = d / OBJ;
        if (n - 300 < 5) return ROW[n - 300];
        if (n - 307 < 5) return ROW[n - 307];
    }
    for (i = 0; i < 4; i++) {
        unsigned k = kids(base + VALUES[i][0] * OBJ, VALUES[i][1]);
        if (k && obj - k < VALUES[i][1] * OBJ && (obj - k) % OBJ == 0) return 0;
    }
    return str;
}

__asm__(".text\n.globl dsp_text_entry\ndsp_text_entry:\n"      /* in place of the jmp to the text routine; ebx = object */
        "  pushal\n  pushl 40(%esp)\n  pushl %ebx\n  call dsp_text\n  addl $8, %esp\n"
        "  testl %eax, %eax\n  jz 1f\n  movl %eax, 40(%esp)\n  popal\n  jmp G_TEXT\n"
        "1: popal\n  ret\n");

/* The scene draw: the brightness bar (object 297) is left out, and on the top row the highlight (objects 7 and 8,
 * narrow there to sit beside the bar) is made as wide as on the other rows. */
__attribute__((used)) unsigned dsp_draw(void *arg)
{
    unsigned base = menu_scene(), r, bar = 0, wide = 0, i;
    float was[2][2];
    if (base && (U32(base + 297 * OBJ + 8) & 4)) {
        bar = base + 297 * OBJ;
        U32(bar + 8) &= ~4u;
    }
    if (base && U32(0x5A5218) == 6)
        for (i = 0; i < 2; i++) {
            unsigned o = base + (7 + i) * OBJ;
            volatile float *m = (volatile float *)(o + 0x10);       /* m[0] width, m[12] x, m[13] y */
            if (m[0] > 0.99f && m[0] < 1.01f && m[12] > 195.6f && m[12] < 197.6f && m[13] > -160.2f && m[13] < -158.2f) {
                was[i][0] = m[0]; was[i][1] = m[12];
                m[0] = 3.0f; m[12] = 318.45f;
                U32(o + 8) |= 2;
                wide |= 1u << i;
            }
        }
    r = ((unsigned (*)(void *))0x1AF920)(arg);
    if (bar) U32(bar + 8) |= 4;
    for (i = 0; i < 2; i++)
        if (wide >> i & 1) {
            unsigned o = base + (7 + i) * OBJ;
            volatile float *m = (volatile float *)(o + 0x10);
            m[0] = was[i][0]; m[12] = was[i][1];
            U32(o + 8) |= 2;
        }
    return r;
}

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
