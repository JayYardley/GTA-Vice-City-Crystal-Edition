/* Crystal Config: full-screen tabbed menu.
 *
 * Replaces the drawing and input of the old scrolling popup (mode 1).  Screen calibration (mode 2) is untouched.
 * Compiled freestanding and linked at a fixed address inside .crx by build_crystal.py.  No .data / .bss: the few
 * bytes of runtime state live in spare bytes of .crmods.  Every game address below is for the US Rev0 executable
 * with the Crystal patches already applied.
 *
 * Buttons: up/down move, left/right change (stops at the ends), A select, B back, LT/RT switch tab.
 */
#define U8(a)  (*(volatile unsigned char *)(a))
#define U32(a) (*(volatile unsigned *)(a))
#define I32(a) (*(volatile int *)(a))

/* menu state */
#define TAB   U8(0x600F48)
#define SEL   U8(0x600F49)
#define HUB   U8(0x600F4A)      /* 1 = mod pack list is showing, 2 = asking whether to make the modpacks folder */
#define HSEL  U8(0x600F4B)
#define FAIL  U8(0x600F4C)      /* last save failed */
#define PICKED U8(0x600F4D)     /* a pack was chosen: remind to restart */
#define AFROM U8(0x600F57)      /* tab change: the tab left behind, +0x80 when going left (LT) */
#define ATIME U32(0x600F5C)     /* ... and when, in ms; 0 = nothing to animate */
#define OTSV  U8(0x600F4F)      /* shoulder camera (ots.c; controls.c keeps it in the ini) */
#define AAV   U8(0x600F4E)      /* 720p anti-aliasing (controls.c keeps it in the ini) */
#define VPA   U8(0x670F0C)      /* aim assist, 0..10 (ots.c; controls.c keeps it in the ini) */
#define VPR   U8(0x670F0D)      /* reticle: 0 the game's, 1 dot, 2 crystal (hud.c; likewise) */

/* option bytes owned by Crystal (see build_crystal.py) */
#define FLG   U8(0x600F40)
#define SPD   U8(0x600F41)
#define FOVV  U8(0x600F42)
#define FOL   U8(0x600F43)
#define RDB   U8(0x600F44)
#define PDB   U8(0x600F45)
#define TDB   U8(0x600F46)
#define SAVE_STATUS U32(0x5D4FF4)
#include "trails.c"
#include "display_page.c"

typedef struct {
    void *ctx;
    int  (*begin)(void *);
    void (*end)(void *);
    void (*fill)(void *, float x1, float y1, float x2, float y2, unsigned argb);
    void (*text)(void *, float x, float y, float sx, float sy, unsigned argb, int right, const char *s);
    void *line, *hud;
} Drawer;

/* register-convention calls into the game / the options block (preserves every register) */
unsigned call_fn(unsigned fn, unsigned eax, unsigned ecx);
void set_brightness(unsigned value);
/* Brightness, Subtitles, HUD and Radar live in T:\Preferences.cfg, which the game only writes when its front end closes.
 * A restart from inside the menu would skip that, so the menu writes it itself. */
void save_prefs(void);

/* controller mapping (controls.c, in the upper part of .crx) */
int ctl_rows(int set);
int ctl_row(int set, int i);
const char *ctl_label(int r);
const char *ctl_value(int r);
int ctl_changed(int r);
int ctl_set(int v);
const char *ctl_note(void);
int ctl_reset(void);
void ctl_capture(int r);
void ctl_cancel(void);
int ctl_busy(void);
int ctl_tick(int *r);

#define NTABS 5
#define CTL_EXTRA 3             /* Deadzone Fix, the list selector, Reset to Default */
#define T_CTL 4                 /* its rows are: which set, one per action, Reset to Default */

/* ------------------------------------------------------------------------------------------------ settings */
enum { I_CAL, I_RES, I_BRT, I_RADAR, I_HUD, I_SUB, I_CUT, I_CAM, I_OTS, I_SPD, I_FOL, I_FOV,
       I_FPS, I_AA, I_RD, I_PED, I_TRF, I_TLT, I_TCO, I_TBL, I_DZ, I_HUB, I_RST, I_CHEAT, I_ASEN, I_ASM, I_AAC, I_CNT, I_AST, I_RET, I_END = 255 };
#define AIMV(k) U8(0x600FD0 + (k))      /* aim sensitivity (tens of percent), smoothing, acceleration (aim.c) */
enum { K_ACT, K_RADIO, K_BAR, K_HUB };

static const unsigned char TABS[4][10] = {
    { I_CAL, I_RES, I_BRT, I_HUD, I_RADAR, I_RET, I_SUB, I_CUT, I_END },
    { I_FPS, I_CNT, I_AA, I_TLT, I_TCO, I_TBL, I_END },
    { I_RD, I_PED, I_TRF, I_CHEAT, I_END },
    { I_CAM, I_OTS, I_AST, I_SPD, I_FOL, I_FOV, I_ASEN, I_ASM, I_AAC, I_END },
};                                                  /* Deadzone Fix (I_DZ) heads the Controls tab */
static const char *const TAB_NAME[NTABS] = { "Screen", "Graphics", "World", "Camera", "Controls" };
static const char *const SET_NAME[3] = { "On Foot", "Vehicle", "Aircraft" };

static const struct { const char *label, *help; unsigned char kind, n; const char *opt[3]; } ITEM[] = {
    [I_CAL]   = { "Screen Calibration", "Screen Calibration: line up the HUD with your TV.", K_ACT, 0, {0} },
    [I_RES]   = { "Resolution *", "Resolution: video mode used from the next start.", K_RADIO, 2, { "Auto 720p", "Auto SD" } },
    [I_BRT]   = { "Brightness", "Brightness: how light or dark the picture is.", K_BAR, 9, {0} },
    [I_RADAR] = { "Radar", "Radar: what the minimap shows.", K_RADIO, 3, { "Off", "Blips", "Map+Blips" } },
    [I_HUD]   = { "HUD", "HUD: health, money, weapon and radar display.", K_RADIO, 2, { "Off", "On" } },
    [I_SUB]   = { "Subtitles", "Subtitles: text for spoken lines.", K_RADIO, 2, { "Off", "On" } },
    [I_CUT]   = { "Cutscene Bars", "Cutscene Bars: black bars during cutscenes.", K_RADIO, 3, { "Off", "Original", "Adaptive" } },
    [I_CAM]   = { "Camera Mode", "Camera Mode: Modern looks and aims with the right stick.", K_RADIO, 2, { "Vanilla", "Modern" } },
    [I_OTS]   = { "Shoulder Camera", "Experimental: over the shoulder, the only view on foot (Modern).", K_RADIO, 2, { "Off", "On" } },
    [I_AST]   = { "Aim Assist", "Aim Assist: gentle help onto people while you hold LT.", K_BAR, 11, {0} },
    [I_RET]   = { "Reticle", "Reticle: the aiming mark over the shoulder and in rifle sights.", K_RADIO, 3, { "Vanilla", "Dot", "Crystal" } },
    [I_SPD]   = { "Camera Speed", "Camera Speed: right stick turn speed in Modern mode.", K_BAR, 25, {0} },
    [I_FOL]   = { "Camera Follow", "Camera Follow: how tightly the camera follows you.", K_BAR, 10, {0} },
    [I_FOV]   = { "FOV", "FOV: how wide the view is in normal play.", K_BAR, 5, {0} },
    [I_ASEN]  = { "Aim Sensitivity", "Aim Sensitivity: scope and first-person aim speed (Modern).", K_BAR, 25, {0} },
    [I_ASM]   = { "Aim Smoothing", "Aim Smoothing: evens out stick movement while aiming (Modern).", K_BAR, 11, {0} },
    [I_AAC]   = { "Aim Acceleration", "Aim Acceleration: speeds up while the stick is held fully (Modern).", K_BAR, 11, {0} },
    [I_FPS]   = { "Frame Rate *", "Frame Rate: 30 or 60 frames per second.", K_RADIO, 2, { "30 FPS", "60 FPS" } },
    [I_AA]    = { "Anti-Aliasing *", "Anti-Aliasing: smoother edges, lower frame rate.", K_RADIO, 2, { "Off", "On" } },
    [I_RD]    = { "Render Distance", "Render Distance: how far out objects draw.", K_BAR, 11, {0} },
    [I_PED]   = { "Ped Density", "Ped Density: how many people are on the streets.", K_BAR, 9, {0} },
    [I_TRF]   = { "Traffic Density", "Traffic Density: how many vehicles are on the roads.", K_BAR, 9, {0} },
    [I_TLT]   = { "Rich Lighting", "Rich Lighting: the brighter Trails ambient light. Free to run.", K_RADIO, 2, { "Off", "On" } },
    [I_TCO]   = { "Colour Boost", "Colour Boost: the Trails colours. Cheap with Motion Blur off.", K_RADIO, 2, { "Off", "On" } },
    [I_TBL]   = { "Motion Blur", "Motion Blur: ghosting of past frames. Costs frame rate.", K_RADIO, 2, { "Off", "On" } },
    [I_DZ]    = { "Deadzone Fix", "Deadzone Fix: helps sticks that cannot reach full diagonal.", K_RADIO, 2, { "Off", "On" } },
    [I_CHEAT] = { "Cheat Menu", "Cheat Menu: click both sticks in game. Move it in Screen Calibration.", K_RADIO, 2, { "Off", "On" } },
    [I_CNT]   = { "FPS Counter", "FPS Counter: frame rate and memory. Move it in Screen Calibration.", K_RADIO, 3, { "Off", "Basic", "Advanced" } },
    [I_HUB]   = { "Mod Hub", "Mod Hub: pick a mod pack, then restart the game.", K_HUB, 0, {0} },
    [I_RST]   = { "Restart Game", "Restart Game: applies the changes marked *.", K_ACT, 0, {0} },
};

static int rows_in(int tab) { int n = 0; while (TABS[tab][n] != I_END) n++; return n; }
static int item_at(int tab, int row)
{
    int n = rows_in(tab);
    return row < n ? TABS[tab][row] : row == n ? I_HUB : I_RST;
}

/* a row that does nothing until something else is switched on: drawn faint, and the buttons pass it by */
static int dimmed(int id) { return id == I_AST && !(OTSV && (FLG & 4)); }

static int clampi(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }

/* A Trails part shows On when the game's Trails flag is on and the part is not switched off.  The flag follows the
 * parts (any one on = Trails on), so the game's Trails flag still turns the lot off and back. */
static int trail_on(int k) { return U8(0x2C5258) && !(&NOLIGHT)[k]; }

static int get(const unsigned *st, int id)
{
    switch (id) {
    case I_RES:   return (U8(0x5D401F) & 2) && !U8(0x5D4017) ? 0 : 1;
    case I_BRT:   return clampi((int)(U32(0x5A4BE0) >> 5), 0, 8);
    case I_RADAR: return st[0x10 / 4] ? 2 - (int)st[0x14 / 4] : -1;     /* shown Off first: the game's order backwards */
    case I_HUD:   return U8(0x440E7A) ? 1 : 0;
    case I_SUB:   return U8(0x5A4BDC) ? 1 : 0;
    case I_CUT:   return (clampi(U8(0x5D4C7F), 0, 2) + 1) % 3;       /* stored 0 original, 1 adaptive, 2 off */
    case I_CAM:   return (FLG >> 2) & 1;
    case I_OTS:   return OTSV ? 1 : 0;
    case I_AST:   return clampi(VPA, 0, 10);
    case I_RET:   return clampi(VPR, 0, 2);
    case I_SPD:   return clampi((int)SPD - 3, 0, 24);
    case I_FOL:   return clampi((int)FOL - 1, 0, 9);
    case I_FOV:   return clampi(((int)FOVV - 70) / 5, 0, 4);
    case I_FPS:   return (FLG >> 1) & 1;
    case I_AA:    return AAV ? 1 : 0;
    case I_RD:    return clampi(((int)RDB - 100) / 10, 0, 10);
    case I_PED:   return clampi((int)PDB / 25, 0, 8);
    case I_TRF:   return clampi((int)TDB / 25, 0, 8);
    case I_TLT: case I_TCO: case I_TBL: return trail_on(id - I_TLT);
    case I_DZ:    return (FLG & 8) ? 1 : 0;
    case I_CHEAT: return U8(0x609FF0) ? 1 : 0;
    case I_CNT: return U8(0x609FF4) > 2 ? 0 : U8(0x609FF4);
    case I_ASEN:  return clampi((int)AIMV(0) - 3, 0, 24);
    case I_ASM: case I_AAC: return clampi((int)AIMV(id - I_ASM + 1), 0, 10);
    }
    return 0;
}

/* store a byte option in CrystalHD.ini, putting it back if that fails */
static void put(volatile unsigned char *p, int v, int apply)
{
    unsigned char old = *p;
    *p = (unsigned char)v;
    SAVE_STATUS = call_fn(SAVE_FN, 0, 0);
    if (!SAVE_STATUS) { *p = old; FAIL = 1; }
    if (apply) call_fn(APPLY_FN, 0, 0);
}
static void flip(unsigned fn)           /* a toggle routine that saves by itself */
{
    SAVE_STATUS = 1;
    call_fn(fn, 0, 0);
    if (!SAVE_STATUS) FAIL = 1;
}

static void set_trail(int k, int v)
{
    unsigned char flg = FLG, flag = U8(0x2C5258), copy = U8(0x5A4BF1), off[3], on[3];
    int i, any;
    for (i = 0; i < 3; i++) { off[i] = (&NOLIGHT)[i]; on[i] = (unsigned char)trail_on(i); }
    on[k] = (unsigned char)v;
    any = on[0] | on[1] | on[2];
    if (any)                                        /* all off: keep the choice for when Trails comes back on */
        for (i = 0; i < 3; i++) (&NOLIGHT)[i] = !on[i];
    FLG = (unsigned char)((flg & ~0x10) | (any ? 0x10 : 0));
    U8(0x2C5258) = U8(0x5A4BF1) = (unsigned char)any;
    SAVE_STATUS = call_fn(SAVE_FN, 0, 0);
    if (!SAVE_STATUS) {
        FLG = flg; U8(0x2C5258) = flag; U8(0x5A4BF1) = copy;
        for (i = 0; i < 3; i++) (&NOLIGHT)[i] = off[i];
        FAIL = 1;
    }
}

/* returns the value the input hook should return (5 = radar change requested) */
static int set(unsigned *st, int id, int v)
{
    FAIL = 0;
    switch (id) {
    case I_RES:
        if (U8(0x5D401F) & 2) flip(0x5E395F);
        break;
    case I_BRT:   set_brightness((unsigned)v << 5); break;
    case I_RADAR:
        st[0x18 / 4] = (unsigned)(2 - v); st[0x08 / 4] = 1;
        /* the game's apply step (0x5D8ABC) only finishes the request while the old popup's cursor is on its radar row;
         * left anywhere else the request stays pending and the popup ignores every button */
        st[0x04 / 4] = 1;
        return 5;
    case I_HUD:
        flip(TOGH_FN);
        if (FAIL) call_fn(TOGH_FN, 0, 0);                   /* that routine does not undo itself */
        break;
    case I_SUB:   call_fn(TOGS_FN, 0, 0); break;
    case I_CUT: {
        unsigned char old = U8(0x5D4C7F);
        U8(0x5D4C7F) = (unsigned char)((v + 2) % 3);
        SAVE_STATUS = call_fn(0x5E1426, 2, 0);
        if (!SAVE_STATUS) { U8(0x5D4C7F) = old; FAIL = 1; }
        break;
    }
    case I_CAM:   flip(TOG4_FN); break;
    case I_OTS:   put(&OTSV, v, 0); break;
    case I_AST:   put(&VPA, v, 0); break;
    case I_RET:   put(&VPR, v, 0); break;
    case I_CHEAT: put((volatile unsigned char *)0x609FF0, v, 0); break;
    case I_CNT: put((volatile unsigned char *)0x609FF4, v, 0); break;
    case I_SPD:   put(&SPD, v + 3, 0); break;
    case I_ASEN:  put(&AIMV(0), v + 3, 0); break;
    case I_ASM: case I_AAC: put(&AIMV(id - I_ASM + 1), v, 0); break;
    case I_FOL:   put(&FOL, v + 1, 0); break;
    case I_FOV:   put(&FOVV, 70 + 5 * v, 0); break;
    case I_FPS:   flip(TOG2_FN); break;
    case I_AA:    put(&AAV, v, 0); break;
    case I_RD:    put(&RDB, 100 + 10 * v, 1); break;
    case I_PED:   put(&PDB, 25 * v, 1); break;
    case I_TRF:   put(&TDB, 25 * v, 1); break;
    case I_TLT: case I_TCO: case I_TBL: set_trail(id - I_TLT, v); break;
    case I_DZ:    flip(TOG8_FN); break;
    }
    return 0;
}

static int choices(int id)
{
    if (id == I_RES && !(U8(0x5D401F) & 2)) return 1;      /* no 720p output available */
    return ITEM[id].n;
}

/* ------------------------------------------------------------------------------------------------ mod packs */
static int pack_count(void) { return clampi(I32(0x5ED004), 0, 32); }
static const char *pack_name(int i)
{
    return i <= 0 || i > pack_count() ? "Vanilla" : (const char *)(0x5ED0A2 + i * 0x2B);
}
static int pack_saved(void) { return clampi(I32(0x5ED00C), 0, pack_count()); }
/* The game blanks the Mod= line as it loads a pack (so a broken pack cannot loop), which makes a choice last one start.
 * [0x5ED010] is 3 while the choice is written and waiting. */
static int pack_armed(void) { return U32(0x5ED010) == 3; }
static int arm_pack(int i)
{
    U32(0x5F37EC) = 0;
    I32(0x5ED008) = i;
    call_fn(0x5E2C6B, 0, 0);                                /* writes the choice to CrystalHD.ini */
    return pack_armed() && pack_saved() == i;
}

/* The game does not create D:\modpacks at start-up (on an Xbox 360 that may crash), so Mod Hub asks first. */
static const char PACK_DIR[] = "D:\\modpacks";

typedef int (__attribute__((stdcall)) *NtCreate)(void **, unsigned, void *, void *, void *, unsigned, unsigned, unsigned,
                                                 unsigned);
typedef int (__attribute__((stdcall)) *NtClose_t)(void *);

/* open only, never creates */
static int pack_dir_exists(void)
{
    volatile struct { unsigned short len, max; const char *buf; } name;
    volatile struct { int root; const volatile void *name; unsigned attr; } oa;
    volatile unsigned iosb[2];
    void *h = 0;

    name.len = sizeof PACK_DIR - 1; name.max = sizeof PACK_DIR; name.buf = PACK_DIR;
    oa.root = -3; oa.name = &name; oa.attr = 0x40;
    if ((*(NtCreate *)0x28DF68)(&h, 0x100001, (void *)&oa, (void *)iosb, 0, 0x10, 3, 1, 0x21) != 0 || !h) return 0;
    (*(NtClose_t *)0x28DF6C)(h);
    return 1;
}

/* ------------------------------------------------------------------------------------------------ input */
/* events: 0 up, 1 down, 2 left, 3 right, 4 A, 5 B, 7 RT, 8 LT.
 * returns: 0 nothing, 1 open screen calibration, 4 close the menu, 5 radar change requested */
__attribute__((used)) int menu_input(unsigned *st, int ev)
{
    int tab = TAB < NTABS ? TAB : 0;
    int n = tab == T_CTL ? ctl_rows(ctl_set(-1)) + CTL_EXTRA : rows_in(tab) + 2;
    int sel = SEL < n ? SEL : 0;
    int id, v;

    if (ctl_busy()) return 0;                               /* the next button press is the new mapping */

    TAB = (unsigned char)tab;
    SEL = (unsigned char)sel;

    if (HUB == 2) {                                         /* row 0 = No (the default), row 1 = Yes */
        if (ev <= 3) { HSEL = (unsigned char)(ev == 0 || ev == 2 ? 0 : 1); FAIL = 0; }
        else if (ev == 5 || (ev == 4 && HSEL != 1)) { HUB = 0; FAIL = 0; }
        else if (ev == 4) {
            FAIL = 0;
            if (call_fn(MKDIR_FN, (unsigned)PACK_DIR, 0)) { HUB = 1; HSEL = 0; }
            else FAIL = 1;
        }
        return 0;
    }

    if (HUB) {
        int count = pack_count() + 1;
        int h = HSEL < count ? HSEL : 0;
        if (ev == 0) HSEL = (unsigned char)((h + count - 1) % count);
        else if (ev == 1) HSEL = (unsigned char)((h + 1) % count);
        else if (ev == 4 && count > 1 && (h != pack_saved() || (h && !pack_armed()))) {
            FAIL = 0;
            if (arm_pack(h)) PICKED = 1; else FAIL = 1;
        } else if (ev == 5) {
            HUB = 0;
            call_fn(0x5E7CCB, 0, 0);
        }
        return 0;
    }

    switch (ev) {
    case 0: SEL = (unsigned char)((sel + n - 1) % n); FAIL = 0; return 0;
    case 1: SEL = (unsigned char)((sel + 1) % n); FAIL = 0; return 0;
    case 5: save_prefs(); call_fn(0x5E7CCB, 0, 0); return 4;
    case 7: case 8:
        TAB = (unsigned char)((tab + (ev == 7 ? 1 : NTABS - 1)) % NTABS);
        AFROM = (unsigned char)(tab | (ev == 8 ? 0x80 : 0));
        ATIME = ((unsigned (*)(void))0x19982D)() | 1u;
        SEL = 0; FAIL = 0; ctl_cancel();
        return 0;
    case 2: case 3: case 4: break;
    default: return 0;
    }

    if (tab == T_CTL && sel > 0) {                          /* row 0 is Deadzone Fix, an ordinary setting */
        int set_ = ctl_set(-1);
        if (sel == 1) {
            FAIL = 0;
            ctl_set(ev == 4 ? (set_ + 1) % 3 : clampi(set_ + (ev == 3 ? 1 : -1), 0, 2));
        } else if (ev == 4) {
            FAIL = 0;
            if (sel == n - 1) { if (!ctl_reset()) FAIL = 1; }
            else ctl_capture(ctl_row(set_, sel - 2));
        }
        return 0;
    }

    id = tab == T_CTL ? I_DZ : item_at(tab, sel);
    if (dimmed(id)) return 0;
    switch (ITEM[id].kind) {
    case K_ACT:
        if (ev != 4) return 0;
        if (id == I_CAL) return 1;
        FAIL = 0;                                           /* restarting must keep the pack that is in use */
        if (pack_saved() && !pack_armed() && !arm_pack(pack_saved())) { FAIL = 1; return 0; }
        save_prefs();
        call_fn(0x5E0B75, 0, 0);                            /* restart */
        return 0;
    case K_HUB:
        if (ev == 4) {
            FAIL = 0;
            if (!pack_count() && !pack_dir_exists()) { HUB = 2; HSEL = 0; }
            else { HUB = 1; HSEL = (unsigned char)pack_saved(); }
        }
        return 0;
    default:
        v = get(st, id);
        if (v < 0) return 0;                                /* radar not available */
        if (ev == 4) {                                      /* A steps through radio buttons */
            if (ITEM[id].kind != K_RADIO || choices(id) < 2) return 0;
            return set(st, id, (v + 1) % choices(id));
        }
        {
            int nv = clampi(v + (ev == 3 ? 1 : -1), 0, choices(id) - 1);
            return nv == v ? 0 : set(st, id, nv);
        }
    }
}

/* ------------------------------------------------------------------------------------------------ drawing */
/* glyph advances of RwFont.met for ' '..'~', in 1/30 of the text size */
static const unsigned char ADV[95] = {
    11,5,11,14,10,13,12,5,6,6,14,9,5,6,5,11,11,5,11,11,12,11,11,11,11,11,5,5,7,6,7,11,10,11,11,11,11,11,11,11,11,5,11,11,10,
    22,11,11,11,17,17,11,12,11,12,19,11,11,11,6,11,6,10,17,10,11,11,11,11,11,11,11,11,5,11,11,8,17,11,11,11,17,11,11,12,11,
    12,19,11,11,11,6,2,6,12 };

#define PINK  0xFFF4A1D0u
#define TEXT  0xFFDBE4EDu
#define WHITE 0xFFFFFFFFu
#define DIM   0x60BCD0DCu
#define HINT  0xFFA0AFBEu
#define WARNEDGE 0xFFFFC83Cu
#define WARNBG   0xFF7A1E28u

typedef struct {
    Drawer *d;
    float W, H, L, R, px;
    float dx;                       /* sideways offset and opacity (0..256) of what is being drawn: the slide-in */
    unsigned a;
    int since, way;                 /* ms since the tab changed, and which side the rows come from (+1 right) */
} Ctx;

static unsigned fade(const Ctx *c, unsigned col)
{
    return c->a >= 256u ? col : (col & 0x00FFFFFFu) | ((col >> 24) * c->a >> 8) << 24;
}

/* 0..256, quick at first and settling */
static int ease(int t, int dur)
{
    int q = t <= 0 ? 256 : t >= dur ? 0 : 256 - t * 256 / dur;
    return 256 - (q * q * q >> 16);
}

/* row i of a page slides and fades in, a moment after the one above it; rest() ends that */
static void slide(Ctx *c, int i)
{
    int e = ease(c->since - i * 18, 170);
    c->a = (unsigned)e;
    c->dx = (float)(c->way * (256 - e)) * c->W * 0.22f / 256.0f;
}
static void rest(Ctx *c) { c->a = 256; c->dx = 0.0f; }

/* R and M draw stray marks as capitals, and the capital L has a long foot (Jay prefers the lowercase shape) */
static char fix(char c) { return c == 'R' ? 'r' : c == 'M' ? 'm' : c == 'L' ? 'l' : c; }
/* extra space after every glyph, in 1/30 of the text size: the font's own advances leave the letters touching */
#define TRACK 2
static int adv(char c) { c = fix(c); return ((c >= ' ' && c <= '~') ? ADV[c - ' '] : 10) + TRACK; }
static float width(const char *s, float px)
{
    int w = 0;
    while (*s) w += adv(*s++);
    return (float)(w ? w - TRACK : 0) * px / 30.0f;
}

static void rect(Ctx *c, float x, float y, float w, float h, unsigned col)
{
    x += c->dx;
    if (w > 0.4f && h > 0.4f) c->d->fill(c->d->ctx, x, y, x + w, y + h, fade(c, col));
}

/* y is the baseline.  align: 0 left, 1 right, 2 centre.  One call per glyph, so the spacing is ours. */
static float text(Ctx *c, float x, float y, float px, unsigned col, const char *s, int align)
{
    float w = width(s, px), s_ = px / 1.34f, yg = y + 0.12f * px;
    char one[2];
    one[1] = 0;
    if (align == 1) x -= w;
    else if (align == 2) x -= w * 0.5f;
    for (; *s; s++) {
        float step = (float)adv(*s) * px / 30.0f;
        if (*s != ' ') {   /* while sliding, a glyph is drawn only once all of it is on the screen */
            float at = x + c->dx;
            one[0] = fix(*s);
            if (c->a >= 256u || (c->a > 8u && at >= 0.0f && at + step <= c->W))
                c->d->text(c->d->ctx, at, yg, s_, s_, fade(c, col), 0, one);
        }
        x += step;
    }
    return w;
}

static float fsqrt_(float v)
{
    float r;
    __asm__("fsqrt" : "=t"(r) : "0"(v));
    return r;
}
#include "menu_art.c"

/* the Display page's A button (display_page.c), as round and green as the ones along the bottom of the menu */
__attribute__((used)) int dsp_icon(const unsigned *st, Drawer *d)
{
    Ctx c;
    union { unsigned u; float f; } x, y;
    float r;
    if (!d || !d->begin || !d->end || !d->fill || !d->text) return 0;
    c.d = d; c.W = (float)U32(0x2C090C); c.H = (float)U32(0x2C0908);
    c.dx = 0.0f; c.a = 256;
    if (!d->begin(d->ctx)) return 0;
    x.u = st[1]; y.u = st[2];
    r = c.H * 0.025f;
    button(&c, x.f + r * 0.12f, y.f + r * 0.14f, r * 1.06f, INK, INK);
    button(&c, x.f, y.f, r, RGBA(122, 224, 88, 255), RGBA(72, 140, 52, 255));
    text(&c, x.f, y.f + r * 0.42f, r * 1.875f, WHITE, "A", 2);
    d->end(d->ctx);
    return 1;
}

static void radio(Ctx *c, float x, float cy, int on)
{
    gem(c, x + c->px * 0.30f, cy, c->px * 0.34f, on);
}

static char *num(char *o, unsigned v)
{
    char t[8];
    int i = 0;
    do { t[i++] = (char)('0' + v % 10); v /= 10; } while (v);
    while (i) *o++ = t[--i];
    *o = 0;
    return o;
}
static void value_text(int id, int v, char *o)
{
    switch (id) {
    case I_BRT: num(o, (unsigned)v); break;
    case I_SPD: o = num(o, SPD / 10u); *o++ = '.'; o = num(o, SPD % 10u); *o++ = 'x'; *o = 0; break;
    case I_FOL: num(o, FOL); break;
    case I_ASEN: o = num(o, AIMV(0) / 10u); *o++ = '.'; o = num(o, AIMV(0) % 10u); *o++ = 'x'; *o = 0; break;
    case I_ASM: case I_AAC:
        if (v) num(o, (unsigned)v); else { o[0] = 'O'; o[1] = 'f'; o[2] = 'f'; o[3] = 0; }
        break;
    case I_FOV: num(o, FOVV); break;
    case I_RD:  o = num(o, RDB); *o++ = '%'; *o = 0; break;
    case I_PED: o = num(o, PDB); *o++ = '%'; *o = 0; break;
    case I_TRF: o = num(o, TDB); *o++ = '%'; *o = 0; break;
    default: *o = 0;
    }
}

/* copy s into o, shortened with ".." if wider than maxw */
static void fit(char *o, const char *s, float px, float maxw)
{
    int n = 0;
    while (s[n] && n < 46) { o[n] = s[n]; n++; }
    o[n] = 0;
    while (n > 1 && width(o, px) > maxw) { n--; o[n - 1] = '.'; o[n] = '.'; o[n + 1] = 0; }
}

static void row(Ctx *c, const unsigned *st, int id, float y, float h, int sel)
{
    float px = c->px, L = c->L, R = c->R;
    float base = y + h * 0.5f + px * 0.33f, cx = L + (R - L) * 0.385f, cy = y + h * 0.5f;
    const char *label = ITEM[id].label;
    char buf[48];
    int v, i;

    if (sel) highlight(c, L, y + 1.0f, R, y + h - 1.0f);
    if (dimmed(id)) c->a = c->a * 90u >> 8;         /* slide() sets this afresh for the next row */
    text(c, L + px * 0.5f, base, px, sel ? WHITE : TEXT, label, 0);
    switch (ITEM[id].kind) {
    case K_RADIO: {
        float x = cx, rr = px * 0.30f;
        v = get(st, id);
        if (id == I_RES && choices(id) == 1) {
            radio(c, x, cy, 1);
            text(c, x + 2.0f * rr + px * 0.25f, base, px * 0.86f, WHITE, ITEM[id].opt[1], 0);
            break;
        }
        for (i = 0; i < ITEM[id].n; i++) {
            radio(c, x, cy, i == v);
            x += 2.0f * rr + px * 0.25f;
            x += text(c, x, base, px * 0.86f, i == v ? WHITE : HINT, ITEM[id].opt[i], 0) + px * 0.85f;
        }
        break;
    }
    case K_BAR: {
        int total = ITEM[id].n;
        float bw = (R - L) * 0.43f, p = bw / (float)total, gap = 1.5f;
        v = get(st, id);
        if (total < 15) { gap = p * 0.18f; if (gap < 2.0f) gap = 2.0f; }
        for (i = 0; i < total; i++)
            segment(c, cx + (float)i * p, cy - px * 0.28f, cx + (float)i * p + p - gap, cy + px * 0.28f, i <= v);
        value_text(id, v, buf);
        text(c, R - px * 0.5f, base, px * 0.86f, WHITE, buf, 1);
        break;
    }
    case K_HUB: {
        float hintw = width("A: choose pack", px * 0.86f);
        fit(buf, pack_name(pack_saved()), px * 0.86f, R - px * 0.5f - hintw - px - cx);
        text(c, cx, base, px * 0.86f, TEXT, buf, 0);
        text(c, R - px * 0.5f, base, px * 0.86f, HINT, "A: choose pack", 1);
        break;
    }
    }
}

/* the Controls page: which set, a scrolling list of actions with their buttons, and Reset to Default */
__attribute__((section(".mx"), noinline))
static const char *controls(Ctx *c, const unsigned *st, int sel, float y0, float h, float bottom)
{
    static const char *const HELP = "A: change, then press the new button within 3 seconds. Start cancels.";
    float px = c->px, L = c->L, R = c->R, cx = L + (R - L) * 0.55f, x, y, base;
    int set_ = ctl_set(-1), n = ctl_rows(set_), vis, first, i, r, got = 0, left, crow = 0;
    char buf[48];

    left = ctl_tick(&crow);
    if (left < 0) FAIL = 1;

    slide(c, 0);
    row(c, st, I_DZ, y0, h, sel == 0);
    slide(c, 1);
    y0 += h; sel--;                                 /* from here on: 0 = the list selector */

    if (sel == 0) highlight(c, L, y0 + 1.0f, R, y0 + h - 1.0f);
    base = y0 + h * 0.5f + px * 0.33f;
    text(c, L + px * 0.5f, base, px, sel == 0 ? WHITE : TEXT, "Controls for", 0);
    x = L + (R - L) * 0.3f;
    for (i = 0; i < 3; i++) {
        float rr = px * 0.30f;
        radio(c, x, y0 + h * 0.5f, i == set_);
        x += 2.0f * rr + px * 0.25f;
        x += text(c, x, base, px * 0.86f, i == set_ ? WHITE : HINT, SET_NAME[i], 0) + px * 0.85f;
    }
    rule(c, L, y0 + h + 1.0f, R);
    rest(c);

    y = y0 + h + 4.0f;
    vis = (int)((bottom - h - 6.0f - y) / h);
    if (vis < 1) vis = 1;
    first = clampi((sel > 0 ? sel - 1 : 0) - vis / 2, 0, n > vis ? n - vis : 0);
    if (sel == n + 1) first = n > vis ? n - vis : 0;
    for (i = 0; i < vis && first + i < n; i++) {
        int on = sel == first + i + 1;
        float ry = y + (float)i * h;
        slide(c, 2 + i);
        r = ctl_row(set_, first + i);
        base = ry + h * 0.5f + px * 0.33f;
        if (on) highlight(c, L, ry + 1.0f, R - px * 0.4f, ry + h - 1.0f);
        text(c, L + px * 0.5f, base, px, on ? WHITE : TEXT, ctl_label(r), 0);
        if (left > 0 && r == crow) {
            static const char ask[] = "Press a button...  ";
            for (got = 0; ask[got]; got++) buf[got] = ask[got];
            num(buf + got, (unsigned)left);
            text(c, cx, base, px, PINK, buf, 0);
            got = 1;
        } else text(c, cx, base, px, ctl_changed(r) ? PINK : on ? WHITE : HINT, ctl_value(r), 0);
    }
    rest(c);
    if (n > vis) {
        float track = (float)vis * h;
        rect(c, R - px * 0.2f, y, px * 0.2f, track, DIM);
        rect(c, R - px * 0.2f, y + track * (float)first / (float)n, px * 0.2f, track * (float)vis / (float)n, PINK);
    }
    y = bottom - h;
    rule(c, L, y - 4.0f, R);
    slide(c, 2 + vis);
    if (sel == n + 1) highlight(c, L, y + 1.0f, R, y + h - 1.0f);
    text(c, L + px * 0.5f, y + h * 0.5f + px * 0.33f, px, sel == n + 1 ? WHITE : TEXT, "Reset to Default", 0);
    rest(c);

    if (FAIL) return "Could not save that setting.";
    if (got) return "Press the button to use. Start cancels.";
    if (sel < 0) return ITEM[I_DZ].help;
    if (sel == 0) return "Choose which controls to show. Changes apply straight away.";
    if (sel == n + 1) return "Reset to Default: puts every button back, in all three lists.";
    return ctl_note() ? ctl_note() : HELP;              /* say what else moved */
}

__attribute__((used)) void menu_opened(void)
{
    AFROM = 0;
    ATIME = ((unsigned (*)(void))0x19982D)() | 1u;
    ctl_cancel();
}

__attribute__((used)) int menu_draw(const unsigned *st, Drawer *d)
{
    Ctx c;
    float W, H, mx, my, px, L, R, ty, th, tw, y0, h, bottom;
    int tab, sel, i, n, from, glide;
    const char *help;

    if (!st || !d || !d->begin || !d->end || !d->fill || !d->text) return 0;
    W = (float)U32(0x2C090C);
    H = (float)U32(0x2C0908);
    if (W < 320.0f || H < 240.0f) return 0;
    if (!d->begin(d->ctx)) return 0;

    mx = W * 0.06f; my = H * 0.055f; px = H * 0.046f;
    L = mx; R = W - mx;
    if (W / H > 1.5f) { L = W * 0.11f; R = W * 0.89f; }
    c.d = d; c.W = W; c.H = H; c.L = L; c.R = R; c.px = px;

    tab = TAB < NTABS ? TAB : 0;
    n = tab == T_CTL ? ctl_rows(ctl_set(-1)) : rows_in(tab);
    sel = SEL < n + (tab == T_CTL ? CTL_EXTRA : 2) ? SEL : 0;

    c.dx = 0.0f; c.a = 256;
    c.way = AFROM & 0x80 ? -1 : 1;
    {
        /* (ATIME has its low bit set, so it can be 1 ms ahead of the clock: hence the + 1) */
        unsigned gone = ATIME ? ((unsigned (*)(void))0x19982D)() - ATIME + 1u : 100000u;
        c.since = gone > 10000u ? 10000 : (int)gone;
        from = (AFROM & 7) < NTABS && ATIME ? AFROM & 7 : tab;
        glide = ease(c.since, 300);
    }
    background(&c, from, tab, glide, c.since);
    {
        float k = H / 720.0f, base = my + px * 1.15f;
        text(&c, L + 3.0f * k, base + 3.0f * k, px * 1.45f, 0xFF3A1234u, "Crystal Config", 0);
        tw = text(&c, L, base, px * 1.45f, PINK, "Crystal Config", 0);
        cluster(&c, L + tw + 16.0f * k, base - 38.0f * k, 50.0f * k);
    }
    ty = my + px * 1.75f; th = px * 1.5f; tw = (R - L) / (float)NTABS;
    h = px * 1.47f; y0 = ty + th + px * 0.35f;
    bottom = H - my - px * 1.9f;

    if (HUB == 2) {
        float mid = (L + R) * 0.5f, y, bh = px * 4.3f;
        tab_face(&c, L + 2.0f, ty, R - 2.0f, ty + th, 1);
        underline(&c, L + 2.0f, R - 2.0f, ty + th);
        text(&c, mid, ty + th * 0.5f + px * 0.33f, px, WHITE, "Mod Hub", 2);
        y = y0 + px * 0.9f;
        text(&c, mid, y, px, TEXT, "There is no modpacks folder yet. Create it?", 2);
        y += px * 0.7f;
        rect(&c, L, y, R - L, bh, WARNEDGE);
        rect(&c, L + 4.0f, y + 4.0f, R - L - 8.0f, bh - 8.0f, WARNBG);
        text(&c, mid, y + px * 1.5f, px * 1.2f, WHITE, "If running from an ISO, please create the", 2);
        text(&c, mid, y + px * 2.8f, px * 1.2f, WHITE, "folder yourself manually.", 2);
        text(&c, mid, y + px * 3.8f, px * 0.75f, WHITE, "Name it modpacks, next to default.xbe (ISO: inside the image)", 2);
        y += bh + px * 0.5f;
        for (i = 0; i < 2; i++) {
            int s = i == (HSEL == 1);
            float ry = y + (float)i * h;
            if (s) highlight(&c, L, ry + 1.0f, R, ry + h - 1.0f);
            radio(&c, L + px * 0.5f, ry + h * 0.5f, s);
            text(&c, L + px * 1.5f, ry + h * 0.5f + px * 0.33f, px, s ? WHITE : TEXT,
                 i ? "Yes, create it" : "No, go back", 0);
        }
        help = FAIL ? "Could not create the folder." : "Original Xbox hard drive: Yes creates it for you.";
    } else if (HUB) {
        int count = pack_count() + 1, hs = HSEL < count ? HSEL : 0, saved = pack_saved();
        int vis = (int)((bottom - y0) / h), first;
        char name[48];
        tab_face(&c, L + 2.0f, ty, R - 2.0f, ty + th, 1);
        underline(&c, L + 2.0f, R - 2.0f, ty + th);
        text(&c, (L + R) * 0.5f, ty + th * 0.5f + px * 0.33f, px, WHITE, "Mod Hub", 2);
        if (vis < 1) vis = 1;
        first = hs - vis / 2;
        first = clampi(first, 0, count > vis ? count - vis : 0);
        for (i = 0; i < vis && first + i < count; i++) {
            int k = first + i, on = k == saved, s = k == hs;
            float y = y0 + (float)i * h;
            if (s) highlight(&c, L, y + 1.0f, R - px * 0.4f, y + h - 1.0f);
            radio(&c, L + px * 0.5f, y + h * 0.5f, on);
            fit(name, pack_name(k), px, R - L - px * 3.0f);
            text(&c, L + px * 1.5f, y + h * 0.5f + px * 0.33f, px, s ? WHITE : TEXT, name, 0);
        }
        if (count > vis) {
            float track = (float)vis * h;
            rect(&c, R - px * 0.2f, y0, px * 0.2f, track, DIM);
            rect(&c, R - px * 0.2f, y0 + track * (float)first / (float)count, px * 0.2f,
                 track * (float)vis / (float)count, PINK);
        }
        help = FAIL ? "Could not save that choice."
             : count == 1 ? "No mod packs found. Put each pack in its own folder in modpacks."
             : PICKED ? "Saved. Choose Restart Game to load it."
             : "A: use this pack from the next start.";
    } else {
        for (i = 0; i < NTABS; i++) {
            float x = L + (float)i * tw;
            tab_face(&c, x + 2.0f, ty, x + tw - 2.0f, ty + th, i == tab);
            text(&c, x + tw * 0.5f, ty + th * 0.5f + px * 0.33f, px, i == tab ? WHITE : HINT, TAB_NAME[i], 2);
        }
        {   /* the pink line travels to the new tab */
            float x = L + tw * ((float)from + (float)((tab - from) * ease(c.since, 190)) / 256.0f);
            underline(&c, x + 2.0f, x + tw - 2.0f, ty + th);
        }
        text(&c, L - 4.0f, ty + th * 0.5f + px * 0.3f, px * 0.7f, HINT, "LT", 1);
        text(&c, R + 4.0f, ty + th * 0.5f + px * 0.3f, px * 0.7f, HINT, "RT", 0);
        if (tab == T_CTL) help = controls(&c, st, sel, y0, h, bottom);
        else {
            float py = bottom - 2.0f * h;
            int vis = (int)((py - px * 0.3f - y0) / h), first;
            if (vis < 1) vis = 1;
            first = n > vis ? clampi((sel < n ? sel : n) - vis / 2, 0, n - vis) : 0;
            if (n > vis) c.R = R - px * 0.4f;
            for (i = 0; i < vis && first + i < n; i++) {
                slide(&c, i);
                row(&c, st, TABS[tab][first + i], y0 + (float)i * h, h, first + i == sel);
            }
            rest(&c);
            c.R = R;
            if (n > vis) {
                float track = (float)vis * h;
                rect(&c, R - px * 0.2f, y0, px * 0.2f, track, DIM);
                rect(&c, R - px * 0.2f, y0 + track * (float)first / (float)n, px * 0.2f, track * (float)vis / (float)n, PINK);
            }
        {
            float py = bottom - 2.0f * h;
            rule(&c, L, py - px * 0.3f, R);
            row(&c, st, I_HUB, py, h, sel == n);
            row(&c, st, I_RST, py + h, h, sel == n + 1);
        }
            help = FAIL ? "Could not save that setting."
                 : st[0x1C / 4] ? "Radar change failed."
                 : dimmed(item_at(tab, sel)) ? "Aim Assist: switch Shoulder Camera on to change it."
                 : ITEM[item_at(tab, sel)].help;
        }
    }

    text(&c, L, H - my - px * 0.85f, px * 0.72f, TEXT, help, 0);
    footer(&c, L, H - my, px * 0.72f,
           HUB ? "\1 select  \2 back" : tab == T_CTL && sel ? "\1 select  \2 back  \3 change list  \4 page"
               : "\1 select  \2 back  \3 change  \4 page   * restart needed");
    d->end(d->ctx);
    return 1;
}

/* ------------------------------------------------------------------------------------------------ glue */
__asm__(
    ".text\n"
    /* unsigned call_fn(fn, eax, ecx) */
    ".globl call_fn\n"
    "call_fn:\n"
    "  push %ebp\n  mov %esp,%ebp\n  pushal\n"
    "  mov 12(%ebp),%eax\n  mov 16(%ebp),%ecx\n  call *8(%ebp)\n"
    "  mov %eax,-4(%ebp)\n"
    "  popal\n  pop %ebp\n  ret\n"
    /* void save_prefs(void): the game's own writer (stdcall, skips itself if saving is switched off) */
    ".globl save_prefs\n"
    "save_prefs:\n"
    "  pushal\n  push $0x5A4BDC\n  mov $0x183851,%eax\n  call *%eax\n  popal\n  ret\n"
    /* void set_brightness(value): the same steps as the stock slider */
    ".globl set_brightness\n"
    "set_brightness:\n"
    "  pushal\n  mov 36(%esp),%eax\n  mov $0x5A4B68,%esi\n  mov %eax,0x78(%esi)\n"
    "  push $0xAC\n  xor %eax,%eax\n  call G_SOUND\n"
    "  mov 0x78(%esi),%ecx\n  call G_BRIGHT\n"
    "  popal\n  ret\n"
    /* replaces the jump at 0x5D95ED (popup draw entry) */
    ".globl menu_draw_entry\n"
    "menu_draw_entry:\n"
    "  mov 4(%esp),%eax\n  test %eax,%eax\n  je 0f\n  cmpl $0x41427574,(%eax)\n  je dsp_icon\n"
    "0:\n"
    "  cmpl $6,0x5D4FFC\n  je 1f\n"
    "  mov 4(%esp),%eax\n  test %eax,%eax\n  je 1f\n  cmpl $1,(%eax)\n  jne 1f\n"
    "  jmp menu_draw\n"
    "1: jmp G_DRAW_STOCK\n"
    /* replaces "cmp [ebp+0xC],1 ; ja" at 0x5D86AA inside the popup input routine (ebx = popup state) */
    ".globl menu_input_entry\n"
    "menu_input_entry:\n"
    "  pushl 12(%ebp)\n  push %ebx\n  call menu_input\n  add $8,%esp\n"
    "  cmp $1,%eax\n  jne 2f\n"
    "  mov %ebx,%eax\n  call G_CAL_BEGIN\n  test %eax,%eax\n  je G_IN_NONE\n  jmp G_CAL_ENTER\n"
    "2: cmp $4,%eax\n  jne 3f\n  movl $0,(%ebx)\n  mov $4,%esi\n  jmp G_IN_RET\n"
    "3: cmp $5,%eax\n  jne G_IN_NONE\n  mov $5,%esi\n  jmp G_IN_RET\n"
    /* replaces "bt eax,8 ; jae" at 0x5D7EAE in the pad reader: adds LT (button bit 7) as event 8 while the menu is up */
    ".globl menu_pad_entry\n"
    "menu_pad_entry:\n"
    "  bt $8,%eax\n  jc G_PAD_RT\n"
    "  cmpl $1,0x5D4240\n  jne G_PAD_NEXT\n"
    "  bt $7,%eax\n  jnc G_PAD_NEXT\n"
    "  movl $8,(%edx)\n  jmp G_PAD_DONE\n"
    /* replaces the call that fills in a freshly opened popup: start on the first tab */
    ".globl menu_open_entry\n"
    "menu_open_entry:\n"
    "  movl $0,0x600F48\n  movw $0,0x600F4C\n"
    "  pushal\n  call menu_opened\n  popal\n"
    "  jmp G_OPEN\n"
);
