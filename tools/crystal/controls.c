/* Controller mapping for Crystal Config.
 *
 * The game looks up every gameplay button through one routine: action number -> control number, from a table it loads
 * from neo\ControlMapping#.txt (the Standard or Classic preset).  An override here is read in front of that table, so a
 * change works on the very next frame, survives the game reloading its preset, and leaves unchanged rows on whatever
 * the preset says.  Menus use their own actions, which have no rows, so they can never be remapped.
 *
 * Control numbers are also indices into the pad state (CPad NewState at 0x441070).
 * Linked at a fixed address in .crx by build_crystal.py; the menu calls in through the jump table at the start.
 */
#include "controls_gen.h"

#define U8(a)  (*(volatile unsigned char *)(a))
#define U32(a) (*(volatile unsigned *)(a))
#define PADNEW ((volatile short *)0x441070)
#define TABLE  ((const volatile unsigned *)0x52A4B8)
#define ACTIONS 145
#define CAPTURE_MS 3000u
#define INI_FROM 0x1F70
#define INI_SPAN 16384
#define AA      U8(0x600F4E)          /* 720p anti-aliasing, read by the start-up stub */
#define TRL_OFF(k) U8(0x600F54 + (k))  /* Trails parts switched off (trails.c) */

/* the cheat menu's settings live with it (cheats.c, jump table at its start) */
#define CHEAT_WRITE ((void (*)(char *, const unsigned short *))0x606000)
#define CHEAT_LINE  ((void (*)(const char *, const char *))0x606005)
#define CHEAT_RESET ((void (*)(void))0x60600A)
/* and the frame rate counter's (counter.c) */
#define CNT_WRITE ((void (*)(char *, const unsigned short *))0x62C700)
#define CNT_LINE  ((void (*)(const char *, const char *))0x62C705)
#define CNT_RESET ((void (*)(void))0x62C70A)


__attribute__((used)) unsigned char ctl_tab[ACTIONS];     /* 0 = the preset's button, else control + 1 */
static unsigned char val[NROWS];                          /* the same per row */
static unsigned char state, crow, set_, swapped, loaded;          /* capture: 0 idle, 1 wait for release, 2 listening, 3 release */
static unsigned deadline;
static char buf[TPL_LEN];

static unsigned ticks(void) { return ((unsigned (*)(void))0x19982D)(); }     /* milliseconds */

static int is_analog(int c)  { return (c >= 4 && c <= 7) || (c >= 16 && c <= 19); }
static int is_button(int c)  { return c >= 0 && c < 24 && BTN_NAME[c] != 0; }

static void rebuild(void)
{
    int r, i;
    for (i = 0; i < ACTIONS; i++) ctl_tab[i] = 0;
    for (r = 0; r < NROWS; r++)
        for (i = 0; i < ROW[r].n; i++)                     /* a second action follows only where the preset has */
            if (!i || TABLE[ROW[r].act[i]] == TABLE[ROW[r].act[0]]) ctl_tab[ROW[r].act[i]] = val[r];  /* it on the same button */
}

static int dflt(int r) { return (int)TABLE[ROW[r].act[0]]; }
static int effective(int r) { return val[r] ? val[r] - 1 : dflt(r); }
static void assign(int r, int c) { val[r] = (unsigned char)(c == dflt(r) || !is_button(c) ? 0 : c + 1); }

#include "ots.c"
#include "aim.c"

/* ------------------------------------------------------------------------------------------------ CrystalHD.ini */
typedef int (__attribute__((stdcall)) *NtCreate)(void **, unsigned, void *, void *, void *, unsigned, unsigned, unsigned,
                                                 unsigned);
typedef int (__attribute__((stdcall)) *NtClose_t)(void *);

static void *ini_open(unsigned access, unsigned share, unsigned disposition, unsigned options)
{
    volatile struct { unsigned short len, max; unsigned buf; } name;
    volatile struct { int root; const volatile void *name; unsigned attr; } oa;
    volatile unsigned iosb[2];
    void *h = 0;
    name.len = 16; name.max = 17; name.buf = 0x5EC2D4;                        /* "T:\CrystalHD.ini" */
    oa.root = -3; oa.name = &name; oa.attr = 0x40;
    if ((*(NtCreate *)0x28DF68)(&h, access, (void *)&oa, (void *)iosb, 0, 0x80, share, disposition, options) != 0 ||
        iosb[0] != 0) return 0;
    return h;
}

/* the game's own positioned read/write: eax = file, ecx = offset, edx = buffer; 1 = done in full */
static int ini_io(void *h, unsigned off, void *p, unsigned len, int write)
{
    unsigned r;
    __asm__ volatile("push %5\n push %4\n call *%6\n add $8,%%esp"
                     : "=a"(r), "+c"(off), "+d"(p)
                     : "0"(h), "r"(len), "r"(write), "r"(0x5DECDBu)
                     : "memory", "cc");
    return r & 1;
}

#define VPA U8(0x670F0C)                     /* aim assist strength (ots.c) */
#define VPR U8(0x670F0D)                     /* reticle choice (hud.c) */
#define SPOT ((volatile int *)0x668FF0)      /* the cheat menu's saved spot (experimental.c) */

static void put_digits(char *o, unsigned v, int n)
{
    while (n--) { o[n] = (char)('0' + v % 10); v /= 10; }
}

/* The game-side writer of CrystalHD.ini calls this with the file open, after the [Crystal] block, so both sections are
 * always written together.  Nothing is written until the file has been read once. */
__attribute__((used)) int ctl_write(void *h)
{
    int r, i;
    if (!loaded) return 1;
    for (i = 0; i < TPL_LEN; i++) buf[i] = TPL[i];
    for (r = 0; r < NROWS; r++) {
        const char *s = val[r] ? BTN_INI[val[r] - 1] : "Default";
        for (i = 0; i < 7; i++) buf[ROW[r].at + i] = *s ? *s++ : ' ';
    }
    buf[AA_AT] = AA ? '1' : '0';
    buf[OTS_AT] = OTS_ON ? '1' : '0';
    put_digits(buf + ASST_AT, VPA, 2);
    buf[RET_AT] = (char)('0' + VPR);
    for (i = 0; i < 3; i++) buf[TRL_AT[i]] = TRL_OFF(i) ? '0' : '1';
    put_digits(buf + AIM_AT[0], AIM_SENS * 10, 3);
    put_digits(buf + AIM_AT[1], AIM_SMOOTH, 2);
    put_digits(buf + AIM_AT[2], AIM_ACCEL, 2);
    CHEAT_WRITE(buf, CHEAT_AT);
    CNT_WRITE(buf, CNT_AT);
    for (i = 0; i < 3; i++) {                          /* the cheat menu's saved spot */
        int v = SPOT[i], at = SPOT_AT + 7 * i;
        buf[at] = v < 0 ? '-' : '+';
        put_digits(buf + at + 1, (unsigned)(v < 0 ? -v : v), 5);
    }
    return ini_io(h, CTL_INI_AT, buf, TPL_LEN, 1);
}

static int save(void) { return ((int (*)(void))CTL_SAVE)(); }

static int lower(int c) { return c >= 'A' && c <= 'Z' ? c + 32 : c; }

static void line(const char *s, const char *end, unsigned *seen)
{
    int r, c, n;
    for (r = 0; r < NROWS; r++) {
        const char *k = ROW[r].key, *p = s;
        while (*k && p < end && *p == *k) { k++; p++; }
        if (*k) continue;
        if (*seen & (1u << r)) return;
        while (p < end && *p == ' ') p++;
        for (n = 0; p + n < end && p[n] != ' ' && p[n] != '\r' && p[n] != '\n' && p[n] != ';'; n++) { }
        for (c = -1; c < 24; c++) {
            const char *w = c < 0 ? "Default" : BTN_INI[c];
            int i = 0;
            if (!w) continue;
            while (i < n && w[i] && lower(w[i]) == lower(p[i])) i++;
            if (i == n && !w[i]) { val[r] = (unsigned char)(c + 1); *seen |= 1u << r; return; }
        }
        return;                                             /* a value that is not a button: that line only is ignored */
    }
}

/* "Key=1" turns a flag on (or, with want = '0', "Key=0" sets an "is off" byte); anything else leaves it clear */
static void flag_line(const char *s, const char *end, const char *k, volatile unsigned char *flag, char want)
{
    while (*k && s < end && *s == *k) { k++; s++; }
    if (*k) return;
    while (s < end && *s == ' ') s++;
    if (s < end && *s == want && (s + 1 >= end || s[1] == ' ' || s[1] == '\r' || s[1] == ';')) *flag = 1;
}
/* "Key=123": stored divided by 'per', only if the number is lo..hi */
static void num_line(const char *s, const char *end, const char *k, volatile unsigned char *to, int lo, int hi, int per)
{
    int v = 0, n = 0;
    while (*k && s < end && *s == *k) { k++; s++; }
    if (*k) return;
    while (s < end && *s == ' ') s++;
    for (; s < end && *s >= '0' && *s <= '9' && n < 4; s++, n++) v = v * 10 + (*s - '0');
    if (n && n < 4 && v >= lo && v <= hi && (s >= end || *s == ' ' || *s == '\r' || *s == ';')) *to = (unsigned char)(v / per);
}
/* "TeleportSpot=+02242,-12669,+00099": all three or none */
static void spot_line(const char *s, const char *end)
{
    const char *k = "TeleportSpot=";
    int i, v[3];
    while (*k && s < end && *s == *k) { k++; s++; }
    if (*k) return;
    for (i = 0; i < 3; i++) {
        int n = 0, neg = 0;
        if (i) { if (s >= end || *s != ',') return; s++; }
        if (s < end && (*s == '+' || *s == '-')) neg = *s++ == '-';
        for (v[i] = 0; s < end && *s >= '0' && *s <= '9' && n < 5; s++, n++) v[i] = v[i] * 10 + (*s - '0');
        if (!n) return;
        if (neg) v[i] = -v[i];
    }
    if (s < end && *s != ' ' && *s != '\r' && *s != ';') return;
    for (i = 0; i < 3; i++) SPOT[i] = v[i];
}
static void flag_lines(const char *s, const char *end)
{
    spot_line(s, end);
    num_line(s, end, "AimSensitivity=", &AIM_SENS, 30, 270, 10);
    num_line(s, end, "AimSmoothing=", &AIM_SMOOTH, 0, 10, 1);
    num_line(s, end, "AimAcceleration=", &AIM_ACCEL, 0, 10, 1);
    flag_line(s, end, "AntiAliasing=", (volatile unsigned char *)0x600F4E, '1');
    flag_line(s, end, "ShoulderCamera=", (volatile unsigned char *)0x600F4F, '1');
    num_line(s, end, "AimAssist=", &VPA, 0, 10, 1);
    num_line(s, end, "Reticle=", &VPR, 0, 2, 1);
    flag_line(s, end, "TrailsLighting=", &TRL_OFF(0), '0');
    flag_line(s, end, "TrailsColour=", &TRL_OFF(1), '0');
    flag_line(s, end, "TrailsBlur=", &TRL_OFF(2), '0');
    CHEAT_LINE(s, end);
    CNT_LINE(s, end);
}

__attribute__((used)) void ctl_load(void)
{
    char chunk[256], ln[64];
    void *h;
    unsigned at = INI_FROM, got, i, seen = 0;
    int r, n = 0;
    for (r = 0; r < NROWS; r++) val[r] = 0;
    state = 0; swapped = 0;
    AA = 0;
    OTS_ON = 0;
    AIM_SENS = 4; AIM_SMOOTH = 5; AIM_ACCEL = 3;
    VPA = 4; VPR = 2;
    CHEAT_RESET();
    CNT_RESET();
    for (r = 0; r < 3; r++) SPOT[r] = 0;
    for (r = 0; r < 3; r++) TRL_OFF(r) = 0;
    h = ini_open(0x80100000, 1, 1, 0x60);
    if (h) {
        while (at < INI_FROM + INI_SPAN) {
            if (ini_io(h, at, chunk, sizeof chunk, 0)) got = sizeof chunk;
            else if (ini_io(h, at, chunk, 1, 0)) got = 1;              /* the last few bytes of the file */
            else break;
            at += got;
            for (i = 0; i < got; i++) {
                if (chunk[i] == '\n') { line(ln, ln + n, &seen); flag_lines(ln, ln + n); n = 0; }
                else if (n < (int)sizeof ln) ln[n++] = chunk[i];
            }
        }
        line(ln, ln + n, &seen);
        flag_lines(ln, ln + n);
        (*(NtClose_t *)0x28DF6C)(h);
    }
    loaded = 1;
    rebuild();
}

/* ------------------------------------------------------------------------------------------------ the menu's side */
/* The sniper zoom rows are the Vanilla camera's: in Modern the left stick zooms (aim.c), so they are not listed. */
static int listed(int r, int set)
{
    return ROW[r].set == set && !((U8(0x600F40) & 4) && (ROW[r].act[0] == 20 || ROW[r].act[0] == 21));
}
__attribute__((used)) int ctl_rows(int set)
{
    int r, n = 0;
    for (r = 0; r < NROWS; r++) n += listed(r, set);
    return n;
}
__attribute__((used)) int ctl_row(int set, int i)
{
    int r;
    for (r = 0; r < NROWS; r++)
        if (listed(r, set) && !i--) return r;
    return 0;
}
__attribute__((used)) const char *ctl_label(int r) { return ROW[r].label; }
__attribute__((used)) const char *ctl_value(int r)
{
    int c = effective(r);
    return is_button(c) ? BTN_NAME[c] : "none";
}
__attribute__((used)) int ctl_changed(int r) { return val[r] != 0; }
__attribute__((used)) int ctl_set(int v)                   /* v < 0 only asks */
{
    if (v >= 0 && v < 3) { set_ = (unsigned char)v; swapped = 0; }
    return set_;
}
/* "Swapped: <action> is now <button>." after a change that moved a second action, else 0 */
__attribute__((used)) const char *ctl_note(void)
{
    static char msg[80];
    const char *part[5];
    int i, n = 0;
    if (!swapped) return 0;
    part[0] = "Swapped: "; part[1] = ROW[swapped - 1].label; part[2] = " is now "; part[3] = ctl_value(swapped - 1); part[4] = ".";
    for (i = 0; i < 5; i++)
        for (; *part[i] && n < 79; part[i]++) msg[n++] = *part[i];
    msg[n] = 0;
    return msg;
}

/* put everything back to the preset.  0 = the ini could not be written (nothing changed) */
__attribute__((used)) int ctl_reset(void)
{
    unsigned char old[NROWS];
    int r;
    for (r = 0; r < NROWS; r++) { old[r] = val[r]; val[r] = 0; }
    swapped = 0;
    if (!save()) { for (r = 0; r < NROWS; r++) val[r] = old[r]; return 0; }
    rebuild();
    return 1;
}

static int bind(int r, int c)
{
    unsigned char old[NROWS];
    int s, was = effective(r);
    swapped = 0;
    if (c == was) return 1;
    for (s = 0; s < NROWS; s++) old[s] = val[s];
    if (ROW[r].group)
        for (s = 0; s < NROWS; s++)
            if (s != r && ROW[s].group == ROW[r].group && effective(s) == c) { assign(s, was); swapped = (unsigned char)(s + 1); }
    assign(r, c);
    if (!save()) { for (s = 0; s < NROWS; s++) val[s] = old[s]; swapped = 0; return 0; }
    rebuild();
    return 1;
}

static int held(void)                                       /* first button that is down, or -1 */
{
    int c;
    for (c = 0; c < 22; c++) {
        int v;
        if (!is_button(c) && c != 14) continue;
        v = PADNEW[c];
        if (is_analog(c) ? v > 60 : v != 0) return c;
    }
    return -1;
}

__attribute__((used)) void ctl_capture(int r) { crow = (unsigned char)r; state = 1; swapped = 0; }
__attribute__((used)) void ctl_cancel(void) { state = 0; swapped = 0; set_ = 0; }
__attribute__((used)) int ctl_busy(void) { return state; }

/* called once a frame while the menu draws.  Returns the seconds left (3..1) while a new button is awaited for the row
 * stored in *r, 0 otherwise, -1 if saving the new button failed. */
__attribute__((used)) int ctl_tick(int *r)
{
    int c = held();
    unsigned now = ticks();
    *r = crow;
    if (state == 1) {
        if (c < 0) { state = 2; deadline = now + CAPTURE_MS; }
        return 3;
    }
    if (state == 2) {
        int left = (int)(deadline - now);
        if (c >= 0) {
            state = 3;
            if (c != 14 && !bind(crow, c)) return -1;       /* Start cancels */
            return 0;
        }
        if (left <= 0) { state = 0; return 0; }
        return (left + 999) / 1000;
    }
    if (state == 3 && c < 0) state = 0;
    return 0;
}

/* ------------------------------------------------------------------------------------------------ the game's side */
/* A button that reports 0/1 (D-pad, stick clicks, Back) bound to an action that expects pressure, such as a throttle,
 * has to report full pressure, or the car would barely move. */
__attribute__((used)) void ctl_pad_fix(volatile short *pad)
{
    int a;
    rebuild();                                              /* the game may have switched preset since the last frame */
    if (pad == PADNEW && aim_age < 255) aim_age++;          /* once a frame, for the first pad (aim.c) */
    for (a = 0; a < ACTIONS; a++) {
        int c = ctl_tab[a] - 1;
        if (c >= 0 && !is_analog(c) && is_analog((int)TABLE[a]) && pad[c]) pad[c] = 255;
    }
}

__asm__(
    ".section .entry,\"ax\"\n"
    ".globl ctl_entry\n"
    "ctl_entry:\n"
    "  jmp ctl_load\n"       /* 0 */
    "  jmp ctl_rows\n"       /* 1 */
    "  jmp ctl_row\n"        /* 2 */
    "  jmp ctl_label\n"      /* 3 */
    "  jmp ctl_value\n"      /* 4 */
    "  jmp ctl_changed\n"    /* 5 */
    "  jmp ctl_set\n"        /* 6 */
    "  jmp ctl_note\n"       /* 7 */
    "  jmp ctl_reset\n"      /* 8 */
    "  jmp ctl_capture\n"    /* 9 */
    "  jmp ctl_cancel\n"     /* 10 */
    "  jmp ctl_busy\n"       /* 11 */
    "  jmp ctl_tick\n"       /* 12 */
    "  jmp ctl_write\n"      /* 13 */
    ".text\n"
    /* replaces the end of the game's action lookup (0x178909): esi = its mapping object, edx = action */
    ".globl ctl_lookup\n"
    "ctl_lookup:\n"
    "  mov (%esi,%edx,4),%eax\n"
    "  cmp $0x52A4B8,%esi\n  jne 1f\n"
    "  cmp $145,%edx\n  jae 1f\n"
    "  movzbl ctl_tab(%edx),%ecx\n  test %ecx,%ecx\n  jz 1f\n"
    "  lea -1(%ecx),%eax\n"
    "1: leave\n  ret\n"
    /* replaces the call at 0x93B96 in CPad::Update, once the frame's pad state is filled in (ebx = the pad) */
    ".globl ctl_pad\n"
    "ctl_pad:\n"
    "  pushal\n  cld\n  lea 0x18(%ebx),%ecx\n  push %ecx\n  call ctl_pad_fix\n  add $4,%esp\n  popal\n"
    "  push $0x93EA6\n  ret\n"
);
