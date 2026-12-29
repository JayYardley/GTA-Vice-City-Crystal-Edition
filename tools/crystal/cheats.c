/* Crystal cheat menu: an overlay opened by clicking both sticks.
 *
 * Folders of the game's own cheats plus a spawner for every vehicle the game (or a mod pack) has loaded.  The world runs
 * in slow motion and sounds muffled while it is open.  A row of its own in screen calibration.  Off unless CheatMenu=1.
 * Linked at 0x606000 by build_crystal.py.
 */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef short s16;

/* the module has outgrown its slot: these functions are linked higher up in .crx (build_crystal.py) */
#define FAR       __attribute__((section(".text.far"), noinline))
/* and the muffle, with its memory, has a page of its own above that */
#define MUF       __attribute__((section(".text.muf"), noinline))
#define MUFBSS    __attribute__((section(".muf.bss")))

#define U8(a)   (*(volatile u8 *)(a))
#define S8(a)   (*(volatile signed char *)(a))
#define U16(a)  (*(volatile u16 *)(a))
#define U32(a)  (*(volatile u32 *)(a))
#define I32(a)  (*(volatile int *)(a))
#define F32(a)  (*(volatile float *)(a))

/* the settings, at a fixed place for the Crystal Config menu */
#define CH_ON     U8(0x609FF0)
#define CH_X      S8(0x609FF1)          /* offset, percent of the screen */
#define CH_Y      S8(0x609FF2)
#define CH_SIZE   U8(0x609FF3)          /* percent, 0 = 100 */

/* the frame rate counter (counter.c): drawn, sampled and placed from here */
#define CNT_ON     U8(0x609FF4)
#define CNT_FRAME  ((void (*)(int))0x62C70F)
#define CNT_SAMPLE ((void (*)(u32))0x62C714)

/* A game address the compiler must not fold into other arithmetic: the 1.1 port rewrites addresses as it finds them. */
#define GAME(a) __extension__({ u32 g_; __asm__("movl $" #a ",%0" : "=r"(g_)); g_; })
#define TIMESCALE F32(0x37394C)
#define SLOW      0.10f
#define STYLE_STD 1

/* control numbers = indices into the pad state */
enum { P_LX, P_LY, P_RX, P_RY, P_LT, P_WHITE, P_RT, P_BLACK, P_UP, P_DOWN, P_LEFT, P_RIGHT, P_START, P_X13, P_X14, P_BACK,
       P_X, P_Y, P_A, P_B, P_L3, P_R3, P_N };

/* ------------------------------------------------------------------------------------------------ calls into the game */
struct regs { u32 eax, ecx, edx, ebx, esi; };
u32 gcall(u32 fn, const struct regs *r, const u32 *args, int n);
__asm__(
    ".text\n"
    ".globl gcall\n"                       /* works for callee-pop and caller-pop routines */
    "gcall:\n"
    "  push %ebp\n  mov %esp,%ebp\n  push %ebx\n  push %esi\n  push %edi\n  cld\n"
    "  mov 20(%ebp),%ecx\n  mov 16(%ebp),%esi\n"
    "1: test %ecx,%ecx\n  jz 2f\n  dec %ecx\n  pushl (%esi,%ecx,4)\n  jmp 1b\n"
    "2: mov 12(%ebp),%eax\n"
    "  mov 4(%eax),%ecx\n  mov 8(%eax),%edx\n  mov 12(%eax),%ebx\n  mov 16(%eax),%esi\n  mov (%eax),%eax\n"
    "  call *8(%ebp)\n"
    "  lea -12(%ebp),%esp\n  pop %edi\n  pop %esi\n  pop %ebx\n  pop %ebp\n  ret\n"
);

static u32 call0(u32 fn) { struct regs r = { 0, 0, 0, 0, 0 }; return gcall(fn, &r, 0, 0); }
static u32 bits(float f) { union { float f; u32 u; } x; x.f = f; return x.u; }
static u32 ticks(void) { return ((u32 (*)(void))0x19982D)(); }                  /* real milliseconds */

static const u16 *text_get(const char *key)                                     /* TheText.Get */
{
    struct regs r = { 0, 0, 0, 0, 0x51F870 };
    u32 a = (u32)key;
    return (const u16 *)gcall(0x132FD4, &r, &a, 1);
}

/* ------------------------------------------------------------------------------------------------ the menu's contents */
enum { K_FOLDER, K_CHEAT, K_VEHICLES,
       K_ARG,                                   /* full health: the routine takes "say so" as an argument */
       K_RIOT, K_ATTACK, K_BIG, K_GIRLS,        /* one-way in the game; the menu puts back what they changed */
       K_WEATHER_OFF, K_SPEED_OFF, K_SKIN,
       K_MONEY, K_PERSON, K_TP, K_TP_SAVE, K_TP_SAVED, K_TP_MARK, K_FLIP, K_SIDE, K_PACKS };
enum { M_MEDIC, M_FIRE, M_COP, M_TAXI, M_PIZZA };      /* the side missions (experimental.c) */
struct item { const char *label; u8 kind, sticky; u16 arg; u32 fn, flag; };
struct folder { const char *title; const struct item *items; u8 n, parent; };

enum { F_ROOT, F_VEHICLES, F_PLAYER, F_SKINS, F_WEATHER, F_WORLD, F_PEOPLE, F_MORE, F_SURE,
       F_WARN, F_EXP, F_TP, F_TP_SOUTH, F_TP_NORTH, F_TP_ISLANDS, F_TP_DOWNTOWN, F_TP_HAITI, F_SIDE, F_LIST };
enum { L_CARS = 0, L_BOATS = 1, L_HELIS = 3, L_BIKES = 5, L_PEDS = 9 };     /* what F_LIST is showing */

#define DIR(l, to)        { l, K_FOLDER, 0, to, 0, 0 }
#define VEH(l, type)      { l, K_VEHICLES, 0, type, 0, 0 }
#define DO(l, fn)         { l, K_CHEAT, 0, 0, fn, 0 }
#define SW(l, fn, flag)   { l, K_CHEAT, 0, 0, fn, flag }
#define ACT(l, kind)      { l, kind, 0, 0, 0, 0 }
#define SKIN(l, n)        { l, K_SKIN, 0, n, 0, 0 }

static const struct item ROOT[] = {
    DIR("Vehicles", F_VEHICLES), DIR("Player", F_PLAYER), DIR("Skins", F_SKINS), DIR("Weather", F_WEATHER),
    DIR("World", F_WORLD), DIR("People", F_PEOPLE), DIR("Experimental", F_WARN),
};
#define TPTO(l, n)        { l, K_TP, 0, n, 0, 0 }
#define SIDE(l, m)        { l, K_SIDE, 1, m, 0, 0 }
static const struct item EXP_WARN[] = {                 /* the same care: "No" already chosen */
    DIR("No, go back", F_ROOT), DIR("Yes, I understand", F_EXP),
};
static const struct item EXP_MENU[] = {
    DIR("Teleport", F_TP), ACT("Flip car upright", K_FLIP), DIR("Complete side missions", F_SIDE),
    ACT("Hidden packages on map", K_PACKS),
};
static const struct item EXP_TPM[] = {
    ACT("Save this spot", K_TP_SAVE), ACT("Go to saved spot", K_TP_SAVED), ACT("Go to mission marker", K_TP_MARK),
    DIR("Vice Beach south", F_TP_SOUTH), DIR("Vice Beach north", F_TP_NORTH), DIR("Islands", F_TP_ISLANDS),
    DIR("Downtown", F_TP_DOWNTOWN), DIR("Little Haiti and south", F_TP_HAITI),
};
/* the numbers are rows of EXP_TP (experimental.c) */
static const struct item EXP_SOUTH[] = {
    TPTO("Ocean View Hotel", 0), TPTO("Ammu-Nation", 1), TPTO("Hospital", 2), TPTO("1102 Washington Street", 3),
    TPTO("Ken Rosenberg's office", 4), TPTO("Police station", 5), TPTO("Colonel Cortez's yacht", 6), TPTO("Ocean Heights", 7),
};
static const struct item EXP_NORTH[] = {
    TPTO("Malibu Club", 8), TPTO("Police station", 9), TPTO("Hospital", 10), TPTO("Links View Apartment", 11),
    TPTO("El Swanko Casa", 12), TPTO("North Point Mall", 13), TPTO("3321 Vice Point", 14),
};
static const struct item EXP_ISLANDS[] = {
    TPTO("Vercetti mansion", 15), TPTO("Starfish Island", 16), TPTO("Film studio", 17),
};
static const struct item EXP_DOWNTOWN[] = {
    TPTO("Hyman Condo", 18), TPTO("Ammu-Nation", 19), TPTO("Skumole Shack", 20), TPTO("Biker bar", 21),
    TPTO("Hospital", 22), TPTO("Police station", 23), TPTO("Kaufman Cabs", 24), TPTO("Phil's Place", 25),
};
static const struct item EXP_HAITI[] = {
    TPTO("Auntie Poulet", 26), TPTO("Print Works", 27), TPTO("Hospital", 28), TPTO("Police station", 29),
    TPTO("Cuban cafe", 30), TPTO("Cherry Popper", 31), TPTO("Sunshine Autos", 32), TPTO("Airport", 33), TPTO("Boatyard", 34),
};
static const struct item EXP_SIDES[] = {
    SIDE("Paramedic", M_MEDIC), SIDE("Firefighter", M_FIRE), SIDE("Vigilante", M_COP), SIDE("Taxi driver", M_TAXI),
    SIDE("Pizza Boy", M_PIZZA),
};
/* no planes: the game's two plane models are scenery (building one crashes it), and "chopper" is the same */
static const struct item VEHICLES[] = {
    VEH("Cars", L_CARS), VEH("Bikes", L_BIKES), VEH("Boats", L_BOATS), VEH("Helicopters", L_HELIS),
};
static const struct item PLAYER[] = {
    { "Full health", K_ARG, 0, 0, 0x91C4C, 0 }, DO("Full armour", 0x922C5), DO("Weapons: set 1", 0x9181E),
    DO("Weapons: set 2", 0x9198F), DO("Weapons: set 3", 0x91AE7), DO("Wanted level up", 0x922FC),
    DO("Clear wanted level", 0x92353), ACT("$250,000", K_MONEY),
    DIR("Wasted", F_SURE),
};
static const struct item SURE[] = {                     /* too easy to pick by accident: ask, with "No" already chosen */
    DIR("No", F_PLAYER), DO("Yes", 0x92635),
};
static const char *const SKIN_NAME[] = {
    0, "igbuddy", "igcandy", "igken", "ighlary", "igjezz", "igphil", "igsonny", "igmerc", "igdick", "igdiaz",
    "igbudy2", "ighlry2", "igmerc2", "igphil2", "igphil3", "igcolon", "igalscb", "igmike2", "igpercy", "courier",
    "cmraman", "mserver", "floozya", "floozyb", "floozyc", "shootra", "shootrb", "sfrenda", "sfrendb",
    "spandxa", "spandxb", "printra", "printrb", "printrc",
};
static const struct item SKINS[] = {                    /* on foot only, as the game has it */
    SKIN("Tommy (back to normal)", 0), ACT("Random person", K_PERSON), SKIN("Lance Vance", 1), SKIN("Candy Suxxx", 2), SKIN("Ken Rosenberg", 3),
    SKIN("Hilary King", 4), SKIN("Jezz Torrent", 5), SKIN("Phil Cassidy", 6), SKIN("Sonny Forelli", 7),
    SKIN("Mercedes", 8), SKIN("Love Fist Dick", 9), SKIN("Ricardo Diaz", 10),
    DIR("More characters", F_MORE), VEH("Street people", L_PEDS),
};
static const struct item MORE[] = {
    /* 28 and 29 (sfrenda, sfrendb: "Friend 1" and "Friend 2") are left out: both crash the game, the others don't */
    SKIN("Lance Vance 2", 11), SKIN("Hilary King 2", 12), SKIN("Mercedes 2", 13), SKIN("Phil Cassidy 2", 14),
    SKIN("Phil Cassidy 3", 15), SKIN("Colonel Cortez", 16), SKIN("Alex Shrub", 17), SKIN("Mike", 18),
    SKIN("Percy", 19), SKIN("Courier", 20), SKIN("Cameraman", 21), SKIN("Server", 22), SKIN("Floozy 1", 23),
    SKIN("Floozy 2", 24), SKIN("Floozy 3", 25), SKIN("Shooter 1", 26), SKIN("Shooter 2", 27),
    SKIN("Spandex 1", 30), SKIN("Spandex 2", 31), SKIN("Printer 1", 32), SKIN("Printer 2", 33),
    SKIN("Printer 3", 34),
};
static const struct item WEATHER[] = {
    ACT("Normal weather", K_WEATHER_OFF), DO("Sunny", 0x92384), DO("Extra sunny", 0x923BB), DO("Cloudy", 0x923F5),
    DO("Rainy", 0x9242F), DO("Foggy", 0x92469), SW("Fast clock", 0x924A3, 0x3CFC98),
};
static const struct item WORLD[] = {
    DO("Blow up all cars", 0x92061), SW("Flying cars", 0x92510, 0x3CFF5F), SW("Flying boats", 0x92AD2, 0x3CFF65),
    SW("Cars drive on water", 0x92717, 0x3CFF64), SW("Perfect handling", 0x9254F, 0x3CFF60),
    SW("Invisible cars", 0x924D1, 0x3CFF5E), { "Big wheels (sports cars)", K_BIG, 0, 0, 0x9274C, 0x3CFF66 },
    SW("Green lights", 0x92671, 0x3CFBA4), SW("Aggressive drivers", 0x92697, 0x3CFB6C),
    SW("Pink traffic", 0x926BD, 0x3CFDFD), SW("Black traffic", 0x926EA, 0x3CFDFC),
    DO("Faster game speed", 0x92241), DO("Slower game speed", 0x92285), ACT("Normal game speed", K_SPEED_OFF),
};
static const struct item PEOPLE[] = {
    { "Pedestrians riot", K_RIOT, 1, 0, 0x92174, 0 }, { "People attack you", K_ATTACK, 1, 0, 0x921BC, 0 },
    { "Pedestrians armed", K_CHEAT, 1, 0, 0x92202, 0x3CFD47 }, SW("Women follow you", 0x92B07, 0x3CFD2E),
    { "Armed women gang", K_GIRLS, 0, 0, 0x925B7, 0 },
};
#define COUNT(a) (sizeof(a) / sizeof(a[0]))
static const struct folder FOLDER[] = {
    [F_ROOT]     = { "CHEATS", ROOT, COUNT(ROOT), F_ROOT },
    [F_VEHICLES] = { "VEHICLES", VEHICLES, COUNT(VEHICLES), F_ROOT },
    [F_PLAYER]   = { "PLAYER", PLAYER, COUNT(PLAYER), F_ROOT },
    [F_SKINS]    = { "SKINS", SKINS, COUNT(SKINS), F_ROOT },
    [F_WEATHER]  = { "WEATHER", WEATHER, COUNT(WEATHER), F_ROOT },
    [F_WORLD]    = { "WORLD", WORLD, COUNT(WORLD), F_ROOT },
    [F_PEOPLE]   = { "PEOPLE", PEOPLE, COUNT(PEOPLE), F_ROOT },
    [F_MORE]     = { "CHARACTERS", MORE, COUNT(MORE), F_SKINS },
    [F_SURE]     = { "ARE YOU SURE?", SURE, COUNT(SURE), F_PLAYER },
    [F_WARN]     = { "WARNING", EXP_WARN, COUNT(EXP_WARN), F_ROOT },
    [F_EXP]      = { "EXPERIMENTAL", EXP_MENU, COUNT(EXP_MENU), F_ROOT },
    [F_TP]       = { "TELEPORT", EXP_TPM, COUNT(EXP_TPM), F_EXP },
    [F_TP_SOUTH]    = { "BEACH SOUTH", EXP_SOUTH, COUNT(EXP_SOUTH), F_TP },
    [F_TP_NORTH]    = { "BEACH NORTH", EXP_NORTH, COUNT(EXP_NORTH), F_TP },
    [F_TP_ISLANDS]  = { "ISLANDS", EXP_ISLANDS, COUNT(EXP_ISLANDS), F_TP },
    [F_TP_DOWNTOWN] = { "DOWNTOWN", EXP_DOWNTOWN, COUNT(EXP_DOWNTOWN), F_TP },
    [F_TP_HAITI]    = { "HAITI AND SOUTH", EXP_HAITI, COUNT(EXP_HAITI), F_TP },
    [F_SIDE]     = { "SIDE MISSIONS", EXP_SIDES, COUNT(EXP_SIDES), F_EXP },
};

/* ------------------------------------------------------------------------------------------------ state */
#define VIS      12
#define LIST_MAX 192
#define NMODELS  6500
#define MODEL(i) U32(GAME(0x381AF8) + 4 * (i))

static u8 armed, is_open, was_inside;
static u32 carried, latched;            /* pad buttons, one bit each: see cheat_pad */
static float slowfx;                    /* 0..1, how far into the slow-motion look */
static u8 folder, sel[F_LIST + 1], top[F_LIST + 1], list_type;
static u16 list[LIST_MAX], nlist;
static u32 drawn_at, cal_at, note_at, rep_at, prev;
static const char *note;
static float saved_scale;

static int recent(u32 at) { return at && ticks() - at < 250u; }

/* ------------------------------------------------------------------------------------------------ vehicles */
static const u16 *wide(const char *s)
{
    static u16 buf[64];
    int i;
    for (i = 0; s[i] && i < 63; i++) buf[i] = (u8)s[i];
    buf[i] = 0;
    return buf;
}

/* the name the game would show, or the file's own key where the text is missing (mod pack vehicles) */
static const u16 *veh_name(int model)
{
    const char *key = (const char *)(MODEL(model) + 0x32);
    const u16 *t = text_get(key);
    int i;
    for (i = 0; t && t[i] && i < 40; i++)
        if (t[i] == ' ' && t[i + 1] == 'm' && t[i + 2] == 'i' && t[i + 3] == 's' && t[i + 4] == 's' && t[i + 5] == 'i') t = 0;
    return t && t[0] ? t : wide(key);
}

static int same2(const char *a, const char *b) { return (a[0] | 32) == b[0] && (a[1] | 32) == b[1]; }

/* "HFYBE" is (race) Female Young BEach; the gangs are two letters and a/b */
FAR static const u16 *ped_name(int model)
{
    static const char *const KIND[] = {
        "st", "street", "ri", "rich", "be", "beach", "bu", "business", "pr", "working", "tr", "tramp", "oc", "taxi",
        "bb", "busker", "jg", "jogger", "sk", "skater", "sh", "shopper", "cw", "worker", "go", "golfer",
        "lg", "lifeguard", "cr", "criminal",
    };
    static const char *const GANG[] = {
        "cb", "Cuban", "hn", "Haitian", "sg", "Shark", "cl", "Diaz gang", "gd", "Security guard", "bk", "Biker",
        "pg", "Vercetti man",
    };
    static const char *const ONE[] = { "Cop", "SWAT", "FBI agent", "Soldier", "Paramedic", "Firefighter", "Man" };
    const char *n = (const char *)(MODEL(model) + 4), *who = 0, *kind = 0;
    char out[48];
    int i, k = 0, len = 0;
    while (n[len] && len < 20) len++;
    if (model >= 1 && model <= 7) who = ONE[model - 1];
    else if (len == 3) { for (i = 0; i < 14; i += 2) if (same2(n, GANG[i])) who = GANG[i + 1]; }
    else if (len == 5 && (n[0] | 32) == 'j') who = "Tourist";
    else if (len == 5) {
        who = (n[1] | 32) == 'f' ? "Woman" : "Man";
        for (i = 0; i < 30; i += 2) if (same2(n + 3, KIND[i])) kind = KIND[i + 1];
    }
    if (!who) return wide(n);
    while (*who && k < 30) out[k++] = *who++;
    if (kind) { out[k++] = ','; out[k++] = ' '; while (*kind && k < 46) out[k++] = *kind++; }
    out[k] = 0;
    return wide(out);
}

static const u16 *list_name(int model) { return list_type == L_PEDS ? ped_name(model) : veh_name(model); }

static int name_less(const u16 *a, int model_b)
{
    u16 copy[32];
    const u16 *b;
    int i;
    for (i = 0; a[i] && i < 31; i++) copy[i] = a[i];
    copy[i] = 0;
    b = list_name(model_b);
    for (i = 0; copy[i] && copy[i] == b[i]; i++) { }
    return copy[i] < b[i];
}

/* hunter, sea sparrow, sparrow, maverick, news maverick, police maverick: cars to the game, helicopters to us */
static int heli(int m) { return m == 155 || m == 177 || m == 199 || m == 217 || m == 218 || m == 227; }

static void build_list(int type)
{
    u32 first = MODEL(130), vt;
    int m, i, j;
    nlist = 0;
    list_type = (u8)type;
    if (type == L_PEDS) {
        for (m = 1; m < 97; m++)
            if (MODEL(m) && m != 8 && m != 28) list[nlist++] = (u16)m;       /* the game's outfit cheat skips 28 too */
    } else {
        if (!first) return;
        vt = U32(first);                                    /* every vehicle's model info is of one class */
        for (m = 0; m < NMODELS && nlist < LIST_MAX; m++) {
            u32 mi = MODEL(m), t;
            if (!mi || U32(mi) != vt) continue;
            t = U32(mi + 0x3C);
            if (type == L_HELIS ? !(t == 0 && heli(m)) : t != (u32)type || (type == L_CARS && heli(m))) continue;
            list[nlist++] = (u16)m;
        }
    }
    for (i = 1; i < nlist; i++) {                           /* by name */
        u16 v = list[i];
        for (j = i; j > 0 && name_less(list_name(v), list[j - 1]); j--) list[j] = list[j - 1];
        list[j] = v;
    }
}

/* "Hotring Racer 2" for the second of a kind */
static const u16 *list_label(int k)
{
    static u16 buf[48];
    u16 mine[40];
    const u16 *s = list_name(list[k]);
    int i, j, same = 0;
    for (i = 0; s[i] && i < 39; i++) mine[i] = s[i];
    mine[i] = 0;
    for (j = k - 1; j >= 0; j--) {
        const u16 *t = list_name(list[j]);
        for (i = 0; mine[i] && mine[i] == t[i]; i++) { }
        if (mine[i] != t[i]) break;
        same++;
    }
    for (i = 0; mine[i]; i++) buf[i] = mine[i];
    if (same) { buf[i++] = ' '; buf[i++] = (u16)('1' + same); }
    buf[i] = 0;
    return buf;
}

/* ---------------------------------------------------------------- spawning */
static int find_node(const float *at)                       /* the built-in vehicle cheat's road search */
{
    u32 a[8] = { bits(at[0]), bits(at[1]), bits(at[2]), bits(100.0f), 0, 0, 0, 0 };
    struct regs r = { 0, 0, 0x3DF720, 0, 0 };
    return (int)gcall(0x4F354, &r, a, 8);
}

/* FindGroundZFor3DCoord: from z downwards; returns found */
static int ground(float x, float y, float z, float *out)
{
    volatile u8 found = 0;
    u8 *pf = (u8 *)&found;
    u32 ry = bits(y), rz = bits(z);
    float g;
    __asm__ volatile("movss %1,%%xmm0\n pushl %3\n pushl %2\n movl $0xAD745,%%eax\n call *%%eax\n add $8,%%esp\n"
                     " movss %%xmm0,%0"
                     : "=m"(g) : "m"(x), "r"(ry), "r"(rz), "S"(pf) : "eax", "ecx", "edx", "memory", "cc");
    *out = g;
    return found != 0;
}

static int water_at(float x, float y, float *level)
{
    int xi = (int)((x + 2448.0f) * 0.03125f), yi = (int)((y + 2048.0f) * 0.03125f);
    u8 v;
    if (x + 2448.0f < 0.0f || y + 2048.0f < 0.0f || xi > 127 || yi > 127) return 0;
    v = U8(GAME(0x3C7C98) + xi * 128 + yi);
    if (v >= 48) return 0;                                  /* 0x80 = dry */
    *level = F32(GAME(0x3CCC98) + 4 * v);
    return 1;
}

/* open water: in the water grid, and nothing solid standing above the surface, here or a few metres round */
static int open_water(float x, float y, float *level)
{
    static const signed char at[5][2] = { { 0, 0 }, { 6, 0 }, { -6, 0 }, { 0, 6 }, { 0, -6 } };
    int i;
    for (i = 0; i < 5; i++) {
        float l, g;
        if (!water_at(x + at[i][0], y + at[i][1], &l)) return 0;
        u8 hit = (u8)ground(x + at[i][0], y + at[i][1], 900.0f, &g);
        if (hit && g > l - 0.5f) return 0;
        if (!i) *level = l;
    }
    return 1;
}

static const float DIRS[16][2] = {
    { 1.0f, 0.0f }, { 0.924f, 0.383f }, { 0.707f, 0.707f }, { 0.383f, 0.924f }, { 0.0f, 1.0f }, { -0.383f, 0.924f },
    { -0.707f, 0.707f }, { -0.924f, 0.383f }, { -1.0f, 0.0f }, { -0.924f, -0.383f }, { -0.707f, -0.707f },
    { -0.383f, -0.924f }, { 0.0f, -1.0f }, { 0.383f, -0.924f }, { 0.707f, -0.707f }, { 0.924f, -0.383f },
};

static int find_water(const float *me, const float *fwd, float *out)
{
    int r, k, best = -1;
    float d, bd = -9.0f;
    for (r = 14; r <= 70; r += 8) {
        for (k = 0; k < 16; k++) {                          /* the most forward-facing spot of the nearest ring */
            float x = me[0] + DIRS[k][0] * (float)r, y = me[1] + DIRS[k][1] * (float)r, level;
            d = DIRS[k][0] * fwd[0] + DIRS[k][1] * fwd[1];
            if (d <= bd || !open_water(x, y, &level)) continue;
            bd = d; best = k;
            out[0] = x; out[1] = y; out[2] = level + 1.0f;
        }
        if (best >= 0) return 1;
    }
    return 0;
}

static void say(const char *s) { note = s; note_at = ticks(); }

/* The game's own "Cheat activated" with its sound, or "Cheat deactivated" for switching off.  Its help box ignores
 * a message that is already up (and stays up three times as long in slow motion), so clear that first. */
static void announce(int on)
{
    u32 args[3];
    struct regs r = { 0, 0, 0, 0, 0 };
    args[0] = (u32)(on ? text_get("CHEAT1") : wide("Cheat deactivated"));
    args[1] = 1; args[2] = 0;
    U32(0x39638C) = 0;
    gcall(0x117FA9, &r, args, 3);                           /* CHud::SetHelpMessage */
}

static void spawn(int model)
{
    u32 ped = U32(GAME(0x2CA200) + U8(0x373B2C) * 0x170), ent, veh, mi = MODEL(model), type, args[2];
    u8 *info = (u8 *)(GAME(0x39BEB0) + model * 20), flags;
    float me[3], fwd[2], pos[3];
    struct regs r = { 0, 0, 0, 0, 0 };
    int i, node = -1;
    if (!ped || !mi) return;
    ent = U8(ped + 0x3AC) && U32(ped + 0x3A8) ? U32(ped + 0x3A8) : ped;
    for (i = 0; i < 3; i++) me[i] = F32(ent + 0x34 + 4 * i);
    fwd[0] = F32(ent + 0x14); fwd[1] = F32(ent + 0x18);
    type = U32(mi + 0x3C);

    flags = info[1];
    args[0] = (u32)model; args[1] = 1;
    gcall(0x126D8D, &r, args, 2);                           /* RequestModel, keep */
    args[0] = 0;
    gcall(0x128BFA, &r, args, 1);                           /* LoadAllRequestedModels */
    if (info[0] != 1) { say("That vehicle could not be loaded"); return; }
    if (!(flags & 1)) {                                     /* let it be unloaded again later */
        r.eax = (u32)model; gcall(0x128F59, &r, 0, 0);
        r.eax = (u32)model; gcall(0x128FC3, &r, 0, 0);
    }

    if (type == 1) {
        if (!find_water(me, fwd, pos)) { say("No water nearby"); return; }
    } else {
        float near_[3];
        near_[0] = me[0] + fwd[0] * 10.0f; near_[1] = me[1] + fwd[1] * 10.0f; near_[2] = me[2];
        node = find_node(near_);
        if (node < 0) { say("No road nearby"); return; }
        {
            const volatile s16 *n = (const volatile s16 *)(GAME(0x3DF724) + node * 20);
            pos[0] = (float)n[0] * 0.125f;
            pos[1] = (float)n[1] * 0.125f;
            pos[2] = (float)n[2] * 0.125f + (type == 5 ? 1.5f : 4.0f);
        }
    }

    r.eax = 0; r.ecx = U32(0x3CFCC0);
    veh = gcall(0x154AAA, &r, 0, 0);                        /* a place in the vehicle pool */
    if (!veh) { say("Too many vehicles around"); return; }
    if (type == 5 || type == 1) {
        r.eax = (u32)model; r.ebx = veh; r.ecx = 0; args[0] = 1;
        veh = gcall(type == 5 ? 0x14456D : 0x15A0BC, &r, args, 1);
    } else {
        r.eax = veh; r.ecx = 0; args[0] = (u32)model; args[1] = 1;
        veh = gcall(0x133180, &r, args, 2);
    }
    if (!veh) return;
    for (i = 0; i < 3; i++) F32(veh + 0x34 + 4 * i) = pos[i];
    U32(veh + 0x50) = (U32(veh + 0x50) & 0xFFFFFF27u) | 0x20u;      /* abandoned */
    U32(veh + 0x230) = 1;                                           /* unlocked */
    r.eax = veh; r.ebx = 0; gcall(0xAA2BB, &r, 0, 0);               /* CWorld::Add */
    I32(0x371090) += 1000;                                          /* counted as a cheat, like the game's own */
    U8(0x3CFCB1) = 1;
    announce(1);
}

/* ------------------------------------------------------------------------------------------------ the muffle
 * Every sound the console makes is a voice on its audio processor, and every voice has a filter of its own.  While the
 * menu is open each one is switched to a two-pole low-pass, so engines, radio and speech sound like a club heard from
 * the street.  The two voices playing the help box's beep ("Cheat activated") are left as they are.  The sound library
 * keeps its own copy of these registers and is never told, so closing the menu only has to put back what was there.
 */
#define VOICES      256
#define VOICES_3D   64                  /* 3D voices keep their second filter word, which holds their own settings */
#define CUTSCENE  U8(0x43F43D)
#define MUF_FMODE   0x10000u            /* filter mode 1: low-pass */
#define MUF_DAMP    0xB5050000u         /* the filter word: damping (flat) over cutoff c, 8 kHz * 2^(c / 4096) */
#define MUF_LOW     14396               /* c at rest is -MUF_LOW, about 700 Hz */
#define SWEEP       300                 /* ms to close the filter down on opening, and to open it up again */
#define SFX_HUD_L   356                 /* the beep's two samples */
#define SFX_HUD_R   357
#define PIO(m)      U32(0xFE820000u + (m))

static u32 own[2][VOICES] MUFBSS;       /* the filter words as the game had them */
static u8 changed[VOICES] MUFBSS;       /* bits 0-2: which registers are ours; 3-4: the game's filter mode */
static u8 muffled MUFBSS;
static u32 muf_fca MUFBSS, muf_at MUFBSS;   /* the word last written, and when */
static int muf_ms MUFBSS;                  /* how far down the sweep is */

/* one register of one voice, written the way the sound library writes it: at dispatch level, through the FIFO */
MUF static void put(u32 voice, u32 method, u32 value)
{
    u8 irql = ((u8 (__attribute__((fastcall)) *)(u32))U32(0x28DF80))(2);    /* KfRaiseIrql(DISPATCH_LEVEL) */
    int spin = 10000;
    while ((PIO(0x10) >> 2) < 2 && --spin) ;
    PIO(0x2F8) = voice;
    PIO(method) = value;
    ((void (__attribute__((fastcall)) *)(u32))U32(0x28DF2C))(irql);         /* KfLowerIrql */
}

/* the voices playing the beep: the game's note of each channel's sample, its buffer, the buffer's voice */
MUF static void find_beep(u32 *keep)
{
    int ch, i;
    for (ch = 0; ch <= 28; ch++) {
        u32 sfx = U32(GAME(0x3D5C50) + 8 * ch), buf, voice;
        if (sfx != SFX_HUD_L && sfx != SFX_HUD_R) continue;
        buf = ch == 28 ? U32(GAME(0x2D3728)) : U32(GAME(0x2D3730) + 4 * ch);
        if (!buf) continue;
        voice = U32(buf - 0x10);
        if (!voice) continue;
        for (i = 0; i < U8(voice + 0x64) && i < 3; i++) {
            u32 h = U16(voice + 0xC + 2 * i);
            if (h < VOICES) keep[h >> 5] |= 1u << (h & 31);
        }
    }
}

MUF static void muffle(void)
{
    static const u16 at[3] = { 0x18, 0x74, 0x78 }, method[3] = { 0x318, 0x374, 0x378 };
    u32 keep[VOICES / 32] = { 0 }, table = U32(GAME(0x223DD4)), h, k, fca;  /* the voices, where the library put them */
    int ms, down;
    if (!is_open && !muffled) return;
    if (!table || table >= 0x08000000u) return;                             /* no sound hardware behind the library */
    k = ticks();
    if (!muffled) { muf_ms = 0; muf_at = k; }
    ms = muf_ms + (is_open ? 1 : -1) * (int)(k - muf_at);
    muf_at = k;
    if (ms > SWEEP) ms = SWEEP;                 /* pausing, a cutscene or the option off: open at once */
    if (ms < 0 || (!is_open && (CUTSCENE || U8(0x373924) || U8(0x373925) || !CH_ON))) ms = 0;
    muf_ms = ms;
    down = is_open || ms;
    fca = MUF_DAMP | (u16)(-(MUF_LOW * ms / SWEEP));
    if (down) find_beep(keep);
    muffled = (u8)down;
    for (h = 0; h < VOICES; h++) {
        int on = down && !(keep[h >> 5] >> (h & 31) & 1);
        if (!on && !changed[h]) continue;
        for (k = 0; k < 3; k++) {
            u32 now, want, ours;
            if (k == 2 && h < VOICES_3D) continue;
            now = U32(0x80000000u + table + h * 0x80 + at[k]);
            ours = k ? muf_fca : (now & ~0x30000u) | MUF_FMODE;
            want = k ? fca : ours;
            if (on) {
                if (now == want) continue;
                if (!(changed[h] >> k & 1) || now != ours) {        /* whatever the game last put there */
                    if (k) own[k - 1][h] = now;
                    else changed[h] = (u8)((changed[h] & ~0x18) | (now >> 16 & 3) << 3);
                }
                changed[h] |= (u8)(1 << k);
                put(h, method[k], want);
            } else if (changed[h] >> k & 1) {
                if (now == ours)                                            /* unless the game has moved on */
                    put(h, method[k], k ? own[k - 1][h] : (now & ~0x30000u) | (changed[h] >> 3 & 3u) << 16);
                changed[h] &= (u8)~(k ? 1 << k : 0x19);
            }
        }
    }
    muf_fca = fca;
}

/* ------------------------------------------------------------------------------------------------ input */
static int rows(void) { return folder == F_LIST ? nlist : FOLDER[folder].n; }

static void open_menu(void)
{
    is_open = 1;
    saved_scale = TIMESCALE;
    TIMESCALE = SLOW;
    note = 0;
}

static void close_menu(void)
{
    if (!is_open) return;
    is_open = 0;
    if (TIMESCALE == SLOW) TIMESCALE = saved_scale;
}

/* A cutscene or scripted scene (the game's black-bar flag, set even when Crystal's bars are off) plays at full speed:
 * the menu shuts and a working adrenaline pill is ended, as CPlayerPed::ClearAdrenaline does it.  Missions otherwise
 * carry on as normal, menu included. */

static void cutscene_guard(void)
{
    u32 ped;
    if (!CUTSCENE) return;
    close_menu();
    ped = U32(GAME(0x2CA200) + U8(0x373B2C) * 0x170);
    if (ped && U8(ped + 0x63B) && U32(ped + 0x634)) {
        U32(ped + 0x634) = 0;
        TIMESCALE = 1.0f;
    }
}

static void run_cheat(u32 fn)
{
    TIMESCALE = saved_scale;                                /* the speed cheats work on the real value */
    call0(fn);
    saved_scale = TIMESCALE;
    TIMESCALE = SLOW;
}

/* ---------------------------------------------------------------- skins */
static char outfit[12];                                     /* what Tommy had on before he was someone else */

static u32 player(void) { return U32(GAME(0x2CA200) + U8(0x373B2C) * 0x170); }

FAR static void remember_outfit(u32 ped)
{
    const char *n = (const char *)(MODEL(0) + 4);
    int i;
    if (*(volatile s16 *)(ped + 0x5C) != 0 || !(same2(n, "pl") && same2(n + 2, "ay"))) return;
    for (i = 0; n[i] && i < 11; i++) outfit[i] = n[i];
    outfit[i] = 0;
}

static u32 on_foot(void)
{
    u32 ped = player();
    if (!ped) return 0;
    if (U8(ped + 0x3AC)) { say("Get out of the vehicle first"); return 0; }
    remember_outfit(ped);
    return ped;
}

/* a named character, the way the game's skin cheats load one, but onto model 0 whatever he is wearing now */
static void wear(int which)
{
    u32 ped = on_foot(), args[3];
    const char *name = SKIN_NAME[which];
    struct regs r = { 0, 0, 0, 0, 0 };
    if (!ped) return;
    if (!name) name = outfit[0] ? outfit : "player";
    r.esi = ped; args[0] = (u32)name;
    gcall(0xD3726, &r, args, 1);                            /* take the old body off */
    r.esi = 0; args[0] = 0;
    gcall(0x128BFA, &r, args, 1);
    if (U8(GAME(0x39BEB0)) != 1) {                          /* not on this disc: Tommy instead */
        args[0] = 0; args[1] = (u32)"player"; args[2] = 6;
        gcall(0x129042, &r, args, 3);
        args[0] = 0;
        gcall(0x128BFA, &r, args, 1);
        say("That character could not be loaded");
        which = -1;
    }
    U16(ped + 0x5C) = 0;
    r.esi = ped;
    gcall(0xD3772, &r, 0, 0);                               /* and put the new one on */
    if (which >= 0) announce(1);
}

/* a street person by model number, the way the game's random-outfit cheat does it */
static void wear_ped(int model)
{
    u32 ped = on_foot(), args[2], anim;
    u8 *info = (u8 *)(GAME(0x39BEB0) + model * 20), flags;
    struct regs r = { 0, 0, 0, 0, 0 };
    if (!ped || *(volatile s16 *)(ped + 0x5C) == model) return;
    flags = info[1];
    args[0] = (u32)model; args[1] = 5;
    gcall(0x126D8D, &r, args, 2);
    args[0] = 0;
    gcall(0x128BFA, &r, args, 1);
    if (info[0] != 1) { say("That person could not be loaded"); return; }
    anim = U32(ped + 0x1F4);
    r.ecx = ped;
    gcall(U32(U32(ped) + 0x18), &r, 0, 0);                  /* DeleteRwObject */
    U16(ped + 0x5C) = 0xFFFF;
    r.ecx = ped; args[0] = (u32)model;
    gcall(U32(U32(ped) + 0x0C), &r, args, 1);               /* SetModelIndex */
    U32(ped + 0x1F4) = anim;                                /* he keeps moving like Tommy */
    if (!(flags & 1)) { r.ecx = 0; r.eax = (u32)model; gcall(0x128F59, &r, 0, 0); }
    announce(1);
}

/* One of the "Street people", never whoever he is now.  The game's own cheat for this finds Tommy by the name
 * "player" and silently does nothing once a change of clothes or a named character has renamed him. */
static int street_person(int m, int now) { return m != 8 && m != 28 && m != now && MODEL(m); }

MUF static void wear_random(void)
{
    u32 ped = player(), lo, hi;
    int m, n = 0, now, k;
    if (!ped) return;
    now = *(volatile s16 *)(ped + 0x5C);
    for (m = 1; m < 97; m++) n += street_person(m, now) != 0;
    if (!n) return;
    __asm__ volatile("rdtsc" : "=a"(lo), "=d"(hi));         /* when A was pressed, to the clock cycle */
    k = (int)((lo ^ hi >> 7) % (u32)n);
    for (m = 1; m < 97; m++)
        if (street_person(m, now) && !k--) { wear_ped(m); return; }
}

/* ---------------------------------------------------------------- switches the game only ever turns on */
#define NTYPES   17
#define THREATS(i) U32(U32(GAME(0x3808B0) + 4 * (i)) + 0x18)     /* what each kind of pedestrian is hostile to */

static u32 riot_was[NTYPES], attack_was, girls_was[4];
static u8 riot_have, attack_have, girls_have, big_on;

static int rioting(void)
{
    int i;
    for (i = 0; i < NTYPES; i++) if (THREATS(i) != 0xFFFFFu) return 0;
    return 1;
}

static int attacking(void)
{
    int i;
    for (i = 0; i < NTYPES; i++) if (!(THREATS(i) & 1)) return 0;
    return 1;
}

static int girls_on(void) { return U32(0x485E3C) == 0x11 && U32(0x485E40) == 0x39; }

static const char CANNOT[] = "Came with the save: load an older one";

static void toggle_riot(u32 fn)
{
    int i;
    if (!rioting()) {
        for (i = 0; i < NTYPES; i++) riot_was[i] = THREATS(i);
        riot_have = 1;
        run_cheat(fn);
        announce(1);
    } else if (riot_have) {
        for (i = 0; i < NTYPES; i++) THREATS(i) = riot_was[i];
        announce(0);
    } else say(CANNOT);
}

static void toggle_attack(u32 fn)
{
    int i;
    if (!attacking()) {
        attack_was = 0;
        for (i = 0; i < NTYPES; i++) attack_was |= (THREATS(i) & 1) << i;
        attack_have = 1;
        run_cheat(fn);
        announce(1);
    } else if (attack_have) {
        for (i = 0; i < NTYPES; i++) if (!(attack_was >> i & 1)) THREATS(i) &= ~1u;
        announce(0);
    } else say(CANNOT);
}

static void toggle_girls(u32 fn)
{
    int j;
    struct regs r = { 0, 0, 0, 0, 0 };
    if (!girls_on()) {
        for (j = 0; j < 2; j++) { girls_was[j] = U32(GAME(0x485E3C) + 4 * j); girls_was[2 + j] = U32(GAME(0x485E48) + 4 * j); }
        girls_have = 1;
        run_cheat(fn);
        announce(1);
    } else if (girls_have) {
        for (j = 0; j < 2; j++) {
            r.eax = U32(GAME(0x485E3C) + 4 * j); gcall(0x128F59, &r, 0, 0);
            r.eax = U32(GAME(0x485E3C) + 4 * j); gcall(0x128FC3, &r, 0, 0);
            U32(GAME(0x485E3C) + 4 * j) = girls_was[j];
            U32(GAME(0x485E48) + 4 * j) = girls_was[2 + j];
        }
        announce(0);
    } else say(CANNOT);
}

/* Big wheels scales four sports cars' wheels and rewrites their handling figures in place, so keep the originals. */
#define NBIG 33
static u32 big_was[NBIG];

FAR static void big_addresses(u32 *a)
{
    static const u8 car[4] = { 141, 145, 207, 211 };
    int i;
    a[0] = GAME(0x52034C); a[1] = GAME(0x520874); a[2] = GAME(0x521558); a[3] = GAME(0x521710);
    a[4] = GAME(0x523DBC); a[5] = GAME(0x524578); a[6] = GAME(0x523970); a[7] = GAME(0x523C04);
    a[8] = GAME(0x523C08); a[9] = GAME(0x52291C); a[10] = GAME(0x522920); a[11] = GAME(0x52054C);
    a[12] = GAME(0x520488); a[13] = GAME(0x520490); a[14] = GAME(0x521AC8); a[15] = GAME(0x521A04);
    a[16] = GAME(0x521A0C); a[17] = GAME(0x52356C); a[18] = GAME(0x5234A8); a[19] = GAME(0x5234B0);
    a[20] = GAME(0x5238DC); a[21] = GAME(0x523818); a[22] = GAME(0x523820); a[23] = GAME(0x5238F4);
    a[24] = GAME(0x5239B8); a[25] = GAME(0x5238FC);
    for (i = 0; i < 4; i++) a[26 + i] = MODEL(car[i]) + 0x40;
}

static void toggle_big(const struct item *it)
{
    u32 a[NBIG];
    struct regs r = { 0, 0, 0, 0, 0 };
    int i;
    big_addresses(a);
    if (!big_on && !U8(it->flag)) {
        for (i = 0; i < 30; i++) big_was[i] = U32(a[i]);
        big_on = 1;
        run_cheat(it->fn);
        announce(1);
    } else if (big_on) {
        for (i = 0; i < 30; i++) U32(a[i]) = big_was[i];
        r.edx = GAME(0x523BB8); gcall(0x14E4A2, &r, 0, 0);  /* rebuild the two gear tables */
        r.edx = GAME(0x5228D0); gcall(0x14E4A2, &r, 0, 0);
        U8(it->flag) = 0;
        big_on = 0;
        announce(0);
    } else say("Entered by buttons: restart to undo");
}

/* women already following go back to wandering (mission companions are left alone) */
static void drop_followers(void)
{
    u32 pool = U32(0x3CFCBC), me = player(), ped;
    int i, n = I32(pool + 8);
    struct regs r = { 0, 0, 0, 0, 0 };
    for (i = 0; i < n; i++) {
        if (U8(U32(pool + 4) + i) & 0x80) continue;
        ped = U32(pool) + i * 0x6D8;
        if (U32(ped + 0x3D4) != 5 || U32(ped + 0x184) != me || U8(ped + 0x160) == 2) continue;
        r.eax = ped;
        gcall(0xD439F, &r, 0, 0);                           /* ClearLeader */
    }
}

#include "experimental.c"

/* 1 on, 0 off, -1 nothing to show */
static int state(const struct item *it)
{
    if (it->kind == K_RIOT) return rioting();
    if (it->kind == K_ATTACK) return attacking();
    if (it->kind == K_GIRLS) return girls_on();
    if (it->kind == K_BIG) return big_on || U8(it->flag);
    if (it->kind == K_PACKS) return exp_packs;
    return it->flag ? U8(it->flag) != 0 : -1;
}

static void move(int by, int wrap)
{
    int n = rows(), s = sel[folder] + by;
    if (!n) return;
    if (s < 0) s = wrap ? n - 1 : 0;
    if (s >= n) s = wrap ? 0 : n - 1;
    sel[folder] = (u8)s;
    if (s < top[folder]) top[folder] = (u8)s;
    if (s >= top[folder] + VIS) top[folder] = (u8)(s - VIS + 1);
}

/* A mission's payout (the script's ADD_SCORE): the wallet only, and the HUD counts up to it by itself.  Linked in the
 * muffle's page, where there is room. */
MUF static void payday(void)
{
    volatile int *money = (volatile int *)(GAME(0x2CA2A0) + U8(0x373B2C) * 0x170);
    int thousand = 1000;
    __asm__("" : "+r"(thousand));           /* 250000 written into the code would pass for an address in the 1.1 port */
    if (*money <= 99999999 - 250000) *money += 250 * thousand;    /* the HUD has eight digits */
}

static void activate(void)
{
    const struct item *it;
    struct regs r = { 0, 0, 0, 0, 0 };
    u32 one = 1;
    if (!rows()) return;
    if (folder == F_LIST) {
        if (list_type == L_PEDS) wear_ped(list[sel[F_LIST]]);
        else spawn(list[sel[F_LIST]]);
        return;
    }
    it = &FOLDER[folder].items[sel[folder]];
    switch (it->kind) {
    case K_FOLDER:
        folder = (u8)it->arg;
        if (folder == F_SURE || folder == F_WARN) sel[folder] = top[folder] = 0;
        break;
    case K_VEHICLES:
        if (list_type != it->arg) sel[F_LIST] = top[F_LIST] = 0;
        build_list(it->arg);
        folder = F_LIST;
        move(0, 0);
        break;
    case K_ARG: gcall(it->fn, &r, &one, 1); announce(1); break;
    case K_RIOT: toggle_riot(it->fn); break;
    case K_ATTACK: toggle_attack(it->fn); break;
    case K_GIRLS: toggle_girls(it->fn); break;
    case K_BIG: toggle_big(it); break;
    case K_WEATHER_OFF: U16(0x3C2F4C) = 0xFFFF; say("The weather is its own again"); announce(0); break;
    case K_SPEED_OFF: saved_scale = 1.0f; say("Normal speed when you close"); announce(0); break;
    case K_MONEY: payday(); announce(1); break;
    case K_SKIN: wear(it->arg); break;
    case K_PERSON: wear_random(); break;
    case K_TP: exp_teleport(EXP_TP[it->arg]); break;
    case K_TP_SAVE: exp_save(); break;
    case K_TP_SAVED: exp_goto_saved(); break;
    case K_TP_MARK: exp_marker(); break;
    case K_FLIP: exp_flip(); break;
    case K_SIDE: exp_side(it->arg); break;
    case K_PACKS: exp_packs = !exp_packs; announce(exp_packs); break;
    default:
        if (it->flag && U8(it->flag)) {                     /* switch it off ourselves: some cheats only set */
            U8(it->flag) = 0;
            if (it->flag == GAME(0x3CFD2E)) drop_followers();
            announce(0);
        } else { run_cheat(it->fn); announce(1); }
        if (folder == F_SURE) folder = F_PLAYER;
    }
}

enum { M_UP = 1, M_DOWN = 2, M_LEFT = 4, M_RIGHT = 8, M_A = 16, M_B = 32, M_X = 64, M_Y = 128, M_LT = 256, M_RT = 512 };

/* what was just pressed; directions and triggers repeat while held */
static u32 presses(const volatile s16 *p)
{
    u32 now = 0, hit, t = ticks(), rep = M_UP | M_DOWN | M_LEFT | M_RIGHT | M_LT | M_RT;
    if (p[P_UP] || p[P_LY] < -64) now |= M_UP;
    if (p[P_DOWN] || p[P_LY] > 64) now |= M_DOWN;
    if (p[P_LEFT] || p[P_LX] < -64) now |= M_LEFT;
    if (p[P_RIGHT] || p[P_LX] > 64) now |= M_RIGHT;
    if (p[P_A] > 40) now |= M_A;
    if (p[P_B] > 40) now |= M_B;
    if (p[P_X] > 40) now |= M_X;
    if (p[P_Y] > 40) now |= M_Y;
    if (p[P_LT] > 40) now |= M_LT;
    if (p[P_RT] > 40) now |= M_RT;
    hit = now & ~prev;
    if (hit & rep) rep_at = t + 350;
    else if ((now & rep) && (int)(t - rep_at) >= 0) { hit |= now & rep; rep_at = t + 90; }
    prev = now;
    return hit;
}

/* ---------------------------------------------------------------- screen calibration
 * The cheat menu and the frame rate counter are two more rows of the game's own list (19 and 20, after Script HUD),
 * adjusted like any other: Horizontal, Vertical, Scale, reset.  Apply keeps them, Cancel puts them back.
 * White puts the highlighted row's sample away or back, Black all of them: only on this screen, never saved. */
#define CAL_ROW    U32(0x5D4244)
#define CAL_SUB    U32(0x5D4FFC)         /* 0: the list of elements itself; else the row being adjusted, 5: reset */
#define E_CHEAT    19
#define E_CNT      20
#define E_ROWS     24
#define E_ALL      0x1FFFFEu
#define S_CHEAT    0x27u                 /* the list keeps a code for the highlighted row: two new ones */
#define S_CNT      0x28u
#define S_RESET    0x24u
#define S_APPLY    0x25u
#define S_CANCEL   0x26u
#define AWAY       0x469C4000u           /* 20000.0: far off the screen */
#define MUFDATA    __attribute__((section(".muf.data")))
#define PLACE(e)   ((volatile signed char *)((e) == E_CHEAT ? 0x609FF1u : 0x609FF5u))      /* x, y, size */
static u32 gone MUFBSS, ctx_now MUFBSS, side MUFBSS;
static u32 before[2] MUFBSS;

MUF static u32 cal_element(void)
{
    u32 a = CAL_ROW;
    __asm__ volatile("call *%1" : "+a"(a) : "r"(0x5E1333u) : "ecx", "edx", "cc");
    return a;
}

MUF static void view_pad(volatile s16 *p)
{
    static u8 was MUFBSS;
    u8 now = (u8)((p[P_WHITE] > 40) | (p[P_BLACK] > 40) << 1), hit = (u8)(now & ~was);
    u32 e;
    was = now;
    p[P_WHITE] = p[P_BLACK] = 0;
    if (!hit) return;
    e = cal_element();
    if (hit & 2 || !e) gone = (gone & E_ALL) == E_ALL ? 0 : E_ALL;
    else if (e <= E_CNT) gone ^= 1u << e;
}

static int away(u32 e) { return (gone >> e) & 1u; }

/* the places as the screen opened, for Cancel */
MUF static void keep_places(void)
{
    before[0] = U32(0x609FF0);
    before[1] = U32(0x609FF4);
}
MUF static void put_back(void)
{
    u32 e, i;
    for (e = E_CHEAT; e <= E_CNT; e++)
        for (i = 0; i < 3; i++) PLACE(e)[i] = (signed char)(before[e - E_CHEAT] >> (8 + 8 * i));
}
MUF static void defaults(u32 e) { PLACE(e)[0] = PLACE(e)[1] = 0; PLACE(e)[2] = 100; }

MUF static void adjust(u32 e, u32 row, int d)
{
    volatile signed char *v = PLACE(e);
    int k = (int)row - 1, n, lo, hi;
    if (row == 3) {
        n = ((u8)v[2] ? (u8)v[2] : 100) + 5 * d;
        lo = 60; hi = 160;
        k = 2;
    } else if (row == 1 || row == 2) {
        n = v[k] + d;
        lo = e == E_CHEAT ? (k ? -30 : -10) : (k ? -5 : -50);
        hi = e == E_CHEAT ? (k ? 60 : 80) : (k ? 95 : 50);
    } else return;
    v[k] = (signed char)(n < lo ? lo : n > hi ? hi : n);
}

/* in front of the screen's own handling of a button (0x5E5B7E): events 0 up, 1 down, 2 left, 3 right, 4 A, 5 B,
 * 6 hide the list, 7 move it */
MUF int __attribute__((used)) cal_event(u32 *st, int ev)
{
    u32 row = st[1], sub = CAL_SUB, e = row == S_CHEAT ? E_CHEAT : row == S_CNT ? E_CNT : 0;
    if (ev != 6 && ev != 7 && !st[0xF4 / 4]) {
        if (!sub) {
            if (e && ev == 4) {                             /* open it */
                CAL_SUB = 1;
                side = st[0xF0 / 4];
                if (e == E_CHEAT && PLACE(e)[0] < 40) st[0xF0 / 4] = side | 1;  /* the list steps off the menu */
                return 1;
            }
            if (ev == 4 && row == S_RESET) { defaults(E_CHEAT); defaults(E_CNT); }
            if (ev == 4 && row == S_APPLY) { ((int (*)(void))SAVE_FN)(); keep_places(); }
            if (ev == 5 || (ev == 4 && row == S_CANCEL)) put_back();
        } else if (e && sub != 6) {
            if (ev == 2 || ev == 3) { adjust(e, sub, ev == 3 ? 1 : -1); return 1; }
            if (ev == 4 && sub == 5) defaults(e);           /* and the screen goes back to the first row */
            else if (ev == 4 || ev == 5) st[0xF0 / 4] = side;
        }
    }
    return ((int (*)(u32 *, int))0x5E5B7E)(st, ev);
}

/* up and down the list, two rows longer than it was */
MUF int __attribute__((used)) cal_step(u32 e, u32 down)
{
    e = (e + (down ? 1u : E_ROWS - 1u)) % E_ROWS;
    return (int)(!e ? 0 : e <= 14 ? 2 * e + 6 : e <= 18 ? 2 * e - 0x15 : e <= E_CNT ? e + 20 : e + 15);
}

MUF int __attribute__((used)) cal_value(u32 e, u32 row)
{
    return row == 2 ? ((u8)PLACE(e)[2] ? (u8)PLACE(e)[2] : 100) : PLACE(e)[row & 1];
}

/* the sample screen keeps each element's offset in a local copy: x, y pairs, elements 1-9 and 9-14 */
MUF void __attribute__((used)) hide_first(u32 ebp)
{
    u32 e;
    for (e = 9; e <= 14; e++) if (away(e)) U32(ebp - 0x18C + 8 * (e - 9)) = U32(ebp - 0x188 + 8 * (e - 9)) = AWAY;
}
MUF void __attribute__((used)) hide_second(u32 ebp)
{
    u32 e;
    for (e = 1; e <= 9; e++) if (away(e)) U32(ebp - 0x15C + 8 * (e - 1)) = U32(ebp - 0x158 + 8 * (e - 1)) = AWAY;
}

/* the list's names: the game's own with ours before reset, Apply and Cancel */
u32 row_names[E_ROWS] __attribute__((section(".muf.bss"), used));
static char N_CHEAT[] MUFDATA = "Cheat Menu";
static char N_CNT[] MUFDATA = "FPS Counter";
MUF static void name_rows(void)
{
    u32 i;
    for (i = 0; i < E_ROWS; i++)
        row_names[i] = i == E_CHEAT ? (u32)N_CHEAT : i == E_CNT ? (u32)N_CNT : U32(0x5E9F20 + 4 * (i < E_CHEAT ? i : i - 2));
}

/* a[]: x, y, size, align, string, context, colour of the text about to be printed */
static char HIDDEN[] MUFDATA = "hidden";
static char NOT_ON[] MUFDATA = "off";
MUF static int row_gone(u32 row)
{
    return !CAL_SUB && row <= E_CNT && (row ? away(row) : (gone & E_ALL) == E_ALL);
}
MUF void __attribute__((used)) row_name(u32 *a, u32 row) { if (row_gone(row)) a[6] = 0xFF6E6880u; }
MUF void __attribute__((used)) row_mark(u32 *a, u32 row)
{
    if (row_gone(row)) a[4] = (u32)HIDDEN;
    else if (!CAL_SUB && ((row == E_CHEAT && !CH_ON) || (row == E_CNT && !CNT_ON))) a[4] = (u32)NOT_ON;
    else return;
    a[6] = 0xFF6E6880u;
}

/* a third line of button help under the list's own two */
static char HINT[] MUFDATA = "White hide    Black all";
MUF void __attribute__((used)) view_hint(u32 *a)
{
    u32 b[7];
    int i;
    union { u32 u; float f; } y;
    for (i = 0; i < 7; i++) b[i] = a[i];
    y.u = b[1];
    y.f += 14.0f * (float)I32(0x2C0908) / 480.0f;
    b[1] = y.u;
    b[4] = (u32)HINT;
    __asm__ volatile("pushl 24(%0)\n pushl 20(%0)\n pushl 16(%0)\n pushl 12(%0)\n pushl 8(%0)\n pushl 4(%0)\n pushl (%0)\n"
                     " call *%1\n addl $28, %%esp" :: "S"(b), "D"(0x5DBC31u), "m"(b) : "eax", "ecx", "edx", "memory", "cc");
}

void __attribute__((used)) cheat_pad(u32 pad)
{
    volatile s16 *p = (volatile s16 *)(pad + 0x18);
    int l3, r3, i, playing, calib, paused;
    u32 hit, ped, down = 0;
    if (pad != GAME(0x441058)) return;
    l3 = p[P_L3] != 0; r3 = p[P_R3] != 0;
    if (!l3 && !r3) armed = 1;                              /* one toggle per click of the pair */
    calib = recent(cal_at);
    paused = U8(0x373924) | U8(0x373925);
    playing = 0;
    if (recent(drawn_at) && !paused && !*(volatile s16 *)(pad + 0x7C)) {
        ped = U32(GAME(0x2CA200) + U8(0x373B2C) * 0x170);
        playing = ped != 0 && !CUTSCENE;
    }

    if (is_open && (!playing || !CH_ON)) close_menu();
    if (playing) exp_tick();

    if (CH_ON && playing && !calib && l3 && r3 && armed) {
        armed = 0;
        if (is_open) close_menu();
        else { open_menu(); presses(p); }                   /* whatever is already held does not count */
    } else if (is_open) {
        hit = presses(p);
        if (hit & M_UP) move(-1, 1);
        if (hit & M_DOWN) move(1, 1);
        if (hit & (M_LEFT | M_LT)) move(-VIS + 1, 0);
        if (hit & (M_RIGHT | M_RT)) move(VIS - 1, 0);
        if (hit & M_B) {                                    /* back; from the top folder, out */
            if (folder == F_ROOT) close_menu();
            else folder = folder == F_LIST ? (list_type == L_PEDS ? F_SKINS : F_VEHICLES) : FOLDER[folder].parent;
        }
        if ((hit & M_A) && is_open) activate();
    } else {
        if (calib) view_pad(p);
        prev = 0;
    }

    /* While the menu is open the game sees nothing.  Afterwards the sticks are the game's at once,
     * and so is anything that was already held on the way in; only presses made inside wait to be let go. */
    for (i = P_LT; i < P_N; i++) if (p[i] > 30) down |= 1u << i;
    if (is_open) {
        if (!was_inside) carried = down;
        carried &= down;
        was_inside = 1;
        for (i = 0; i < P_N; i++) p[i] = 0;
    } else {
        if (was_inside) latched = down & ~carried;
        was_inside = 0;
        latched &= down;
        for (i = P_LT; i < P_N; i++) if (latched >> i & 1) p[i] = 0;
    }
    muffle();
}

/* ------------------------------------------------------------------------------------------------ drawing */
struct col { u8 r, g, b, a; };

static void box(float x1, float y1, float x2, float y2, u32 rgba)
{
    float rect[4] = { x1, y2, x2, y1 };
    u32 c = rgba, a = (u32)rect, d = (u32)&c;
    __asm__ volatile("call *%2" : "+a"(a), "+c"(d) : "r"(0x1259D5u) : "edx", "memory", "cc");
}
#define RGBA(r, g, b, a) ((u32)(r) | (u32)(g) << 8 | (u32)(b) << 16 | (u32)(a) << 24)
#define WHITE RGBA(255, 255, 255, 255)
#define SOFT  RGBA(196, 184, 214, 255)
#define DIM   RGBA(120, 112, 138, 255)
#define GREEN RGBA(122, 224, 88, 255)
#define PINK  RGBA(255, 105, 180, 255)

static float ux, uy;                                        /* screen pixels per menu unit */

enum { T_LEFT, T_CENTRE, T_RIGHT };
static void text(float x, float y, float size, u32 rgba, int align, const u16 *s)
{
    u32 a, fn = 0x113D9F, px = bits(x), py = bits(y);
    F32(0x5185EC) = 0.56f * size * ux;
    F32(0x5185F0) = 0.90f * size * uy;
    U32(0x5185E8) = rgba;
    U8(0x518600) = 0; U8(0x518601) = align == T_CENTRE; U8(0x518602) = align == T_RIGHT;
    a = (u32)s;
    __asm__ volatile("pushl %3\n pushl %2\n call *%1\n add $8,%%esp" : "+a"(a) : "r"(fn), "m"(px), "m"(py)
                     : "ecx", "edx", "memory", "cc");
}

static void line(float x, float y, float size, u32 rgba, int align, const char *s)
{
    text(x, y, size, rgba, align, wide(s));
}

/* vehicles are all made on the one spot: a few boats inside each other and the next one brings the game down */
FAR static void vehicle_warning(float x, float y)
{
    line(x, y, 0.66f, PINK, T_LEFT, "Spawning too many vehicles");
    line(x, y + 12.0f * uy, 0.66f, PINK, T_LEFT, "at once can crash the game");
}

static void draw_panel(int demo)
{
    float W = (float)I32(0x2C090C), H = (float)I32(0x2C0908), squeeze, unit, w, h, x, y, rowh, headh, footh, pad;
    u32 keep[22], f = demo ? F_ROOT : folder;
    volatile u32 *font = (volatile u32 *)GAME(0x5185E8);              /* the game's text settings */
    int i, n, first, s, warn;
    const char *warn1 = 0, *warn2 = 0;
    squeeze = F32(0x5D4438) != 0.0f ? F32(0x5D4438) : F32(0x52A8EC);
    if (!(squeeze > 0.1f)) squeeze = 1.0f;
    unit = H / 480.0f * (float)(CH_SIZE ? CH_SIZE : 100) * 0.01f;
    uy = unit; ux = unit / squeeze;
    rowh = 19.0f * uy; headh = 26.0f * uy; footh = 20.0f * uy; pad = 8.0f * ux;
    warn = !demo && f == F_LIST && (list_type == L_CARS || list_type == L_BIKES || list_type == L_BOATS);
    if (!demo && f == F_WARN) { warn1 = "Experimental: these can break"; warn2 = "the game, missions and saves"; }
    else if (!demo && f == F_SIDE) { warn1 = "Completes the mission and gives"; warn2 = "its reward. Stays in your save"; }
    else if (!demo && f >= F_EXP && f < F_LIST) { warn1 = "Experimental: can break the game."; warn2 = "Save to a spare slot first"; }
    if (warn || warn1) footh += 24.0f * uy;                 /* two more lines for the warning */
    w = 244.0f * ux; h = headh + (float)VIS * rowh + footh;
    x = 30.0f * H / 480.0f / squeeze + (float)CH_X * W * 0.01f;
    y = 88.0f * H / 480.0f + (float)CH_Y * H * 0.01f;
    if (x > W - w) x = W - w;
    if (y > H - h) y = H - h;
    if (x < 0.0f) x = 0.0f;
    if (y < 0.0f) y = 0.0f;

    for (i = 0; i < 22; i++) keep[i] = font[i];                      /* put back after */
    U8(0x518603) = 0; U8(0x518604) = 0; U8(0x518605) = 1;
    F32(0x5185F4) = 0.0f; F32(0x51860C) = 255.0f;
    F32(0x518614) = W * 2.0f; F32(0x518618) = W * 2.0f; F32(0x51861C) = 0.0f;
    U16(0x518620) = STYLE_STD; U8(0x518622) = 0;
    U16(0x518628) = 0;

    n = demo ? (int)FOLDER[F_ROOT].n : rows();
    s = demo ? 0 : sel[f];
    first = demo ? 0 : top[f];

    box(x, y, x + w, y + h, RGBA(14, 8, 24, 218));
    box(x, y, x + w, y + headh, RGBA(214, 52, 138, 238));
    box(x, y + headh, x + w, y + headh + 1.5f * uy, RGBA(255, 170, 214, 255));
    box(x, y + h - footh, x + w, y + h - footh + 1.0f * uy, RGBA(120, 90, 150, 200));
    if (n) box(x, y + headh + (float)(s - first) * rowh + 1.0f * uy, x + w, y + headh + (float)(s - first + 1) * rowh,
               RGBA(255, 92, 172, 122));
    if (n > VIS) {
        float track = (float)VIS * rowh, at = y + headh + track * (float)first / (float)n;
        box(x + w - 3.0f * ux, y + headh, x + w, y + headh + track, RGBA(80, 64, 104, 220));
        box(x + w - 3.0f * ux, at, x + w, at + track * (float)VIS / (float)n, PINK);
    }

    line(x + pad, y + 3.0f * uy, 1.15f, WHITE, T_LEFT,
         f != F_LIST ? FOLDER[f].title : list_type == L_CARS ? "CARS" : list_type == L_BIKES ? "BIKES"
         : list_type == L_BOATS ? "BOATS" : list_type == L_HELIS ? "HELICOPTERS" : "STREET PEOPLE");
    for (i = 0; i < VIS && first + i < n; i++) {
        float ty = y + headh + (float)i * rowh + 2.5f * uy;
        int on = first + i == s;
        u32 c = on ? WHITE : SOFT;
        if (f == F_LIST) {
            text(x + pad, ty, 0.82f, c, T_LEFT, list_label(first + i));
            continue;
        }
        const struct item *it = &FOLDER[f].items[first + i];
        line(x + pad, ty, 0.82f, c, T_LEFT, it->label);
        if (it->kind == K_FOLDER || it->kind == K_VEHICLES) {
            if (f != F_WARN && f != F_SURE) line(x + w - pad, ty, 0.82f, c, T_RIGHT, ">");
        }
        else if (it->kind == K_SIDE) { if (exp_side_done(it->arg)) line(x + w - pad, ty, 0.72f, GREEN, T_RIGHT, "DONE"); }
        else if (state(it) == 1) line(x + w - pad, ty, 0.72f, GREEN, T_RIGHT, "ON");
        else if (state(it) == 0) line(x + w - pad, ty, 0.72f, DIM, T_RIGHT, "OFF");
        if (it->sticky)
            line(x + w - pad - (it->kind == K_SIDE ? 46.0f : 34.0f) * ux, ty, 0.72f, PINK, T_RIGHT, "SAVES");
    }
    if (!n) line(x + pad, y + headh + 2.5f * uy, 0.82f, SOFT, T_LEFT, "Nothing here");

    {
        float ty = y + h - footh + 4.0f * uy;
        if (warn) { vehicle_warning(x + pad, ty); ty += 24.0f * uy; }
        if (warn1) {
            line(x + pad, ty, 0.66f, PINK, T_LEFT, warn1);
            line(x + pad, ty + 12.0f * uy, 0.66f, PINK, T_LEFT, warn2);
            ty += 24.0f * uy;
        }
        if (note && ticks() - note_at < 2500u) line(x + pad, ty, 0.70f, PINK, T_LEFT, note);
        else if (f == F_EXP && FOLDER[f].items[s].kind == K_PACKS) {
            static char left[] = "Packages still hidden: 000";
            int k = exp_packages_left(), d = k > 99 ? 25 : k > 9 ? 24 : 23;
            for (left[d + 1] = 0; d >= 23; d--, k /= 10) left[d] = (char)('0' + k % 10);
            line(x + pad, ty, 0.66f, SOFT, T_LEFT, left);
        }
        else if (f == F_PEOPLE) line(x + pad, ty, 0.66f, SOFT, T_LEFT, "SAVES: stays in your save game");
        else line(x + pad, ty, 0.66f, SOFT, T_LEFT, "A select   B back   L3+R3 close");
    }
    call0(0x113705);                                        /* CFont::DrawFonts */
    for (i = 0; i < 22; i++) font[i] = keep[i];
    if (demo) ((void (*)(u32, u32, float, float))0x5E3A2D)(ctx_now, E_CHEAT, x + w * 0.5f, y + h * 0.5f);
}

/* a soft dark edge, in fractions of the screen so it fits any shape of it: bands that fade towards the middle */
#define BANDS 24
FAR static void vignette(float amount)
{
    float W = (float)I32(0x2C090C), H = (float)I32(0x2C0908), dx = W * 0.21f / BANDS, dy = H * 0.29f / BANDS;
    int i;
    for (i = 0; i < BANDS; i++) {
        float f = (float)(BANDS - i) / (float)BANDS, a = (float)i, b = (float)(i + 1);
        u32 c = RGBA(4, 2, 0, (int)(100.0f * f * f * amount));
        box(a * dx, 0.0f, b * dx, H, c);
        box(W - b * dx, 0.0f, W - a * dx, H, c);
        box(0.0f, a * dy, W, b * dy, c);
        box(0.0f, H - b * dy, W, H - a * dy, c);
    }
}

/* in and out over under half a second of real time, on an S curve */
FAR static void slow_look(void)
{
    static float p;
    static u32 last;
    u32 t = ticks(), dt = t - last;
    last = t;
    if (dt > 50u) dt = 50u;
    p += (is_open ? 1.0f : -1.0f) * (float)dt / 450.0f;
    if (p > 1.0f) p = 1.0f;
    if (p < 0.0f || CUTSCENE) p = 0.0f;
    slowfx = p * p * (3.0f - 2.0f * p);
    if (p > 0.0f) vignette(slowfx);
}

/* The other half of the look: a very slight dolly zoom.  The lens widens and the camera moves in to match, so Tommy
 * stays the same size and the world behind him swells a little.  Scaling the lens by its tangent keeps it right for
 * any screen shape.  Called from the camera update (ots.c) with the finished camera and the lens about to be used. */
#define DOLLY     0.085f
#define PI        3.14159265f
FAR void __attribute__((used)) slow_dolly(float *cam, float *fov)
{
    float k, t, s, c, at[3], d2 = 0.0f, half;
    u32 ped;
    int i;
    if (!(slowfx > 0.0f) || slowfx > 1.0f || CUTSCENE || !(*fov > 10.0f && *fov < 120.0f)) return;
    ped = player();
    if (!ped) return;
    if (U8(ped + 0x3AC) && U32(ped + 0x3A8)) ped = U32(ped + 0x3A8);
    for (i = 0; i < 3; i++) at[i] = F32(ped + 0x34 + 4 * i);
    at[2] += 0.5f;
    for (i = 0; i < 3; i++) d2 += (cam[12 + i] - at[i]) * (cam[12 + i] - at[i]);
    if (d2 < 2.25f || d2 > 900.0f) return;                  /* first person or a far fixed shot: leave it */
    k = 1.0f + DOLLY * slowfx;
    half = *fov * (PI / 360.0f);
    __asm__("fsincos" : "=t"(c), "=u"(s) : "0"(half));
    t = k * s / c;
    __asm__("fpatan" : "=t"(half) : "0"(1.0f), "u"(t) : "st(1)");
    *fov = half * (360.0f / PI);
    for (i = 0; i < 3; i++) cam[12 + i] = at[i] + (cam[12 + i] - at[i]) / k;
}

void __attribute__((used)) cheat_draw(void)
{
    drawn_at = ticks();
    cutscene_guard();                                       /* after the game's own logic, before time next advances */
    slow_look();
    muffle();                                               /* again after the audio has started this frame's sounds */
    CNT_FRAME(!(U8(0x373924) | U8(0x373925)) && !recent(cal_at));
    if (!is_open) return;
    if (TIMESCALE != SLOW) {                                /* the pill writes its speed every frame: keep it for later */
        saved_scale = TIMESCALE;
        TIMESCALE = SLOW;
    }
    draw_panel(0);
}

/* under the screen calibration list: a sample of the menu where it will open, and of the counter */
void __attribute__((used)) cheat_cal_draw(const u32 *state, u32 ctx)
{
    if (!state || *state != 2) return;
    if (!recent(cal_at)) keep_places();
    cal_at = ticks();
    ctx_now = ctx;
    name_rows();
    if (CH_ON && !away(E_CHEAT)) draw_panel(1);
    if (!away(E_CNT)) CNT_SAMPLE(ctx);
}

/* The black backdrop of the save screen and the dialog boxes is a shape in the game's menu files: 640.4 x 479 on a
 * 640 x 480 canvas, its edges lying on the screen's own, so slivers of the world show along the left and bottom.  As
 * a shape is read in, that one rectangle (known by its exact corners) is made larger than the screen on every side.
 * The overhang is clipped, whatever shape the screen is.  Six words a corner: x, y, then what the edge is drawn with. */
__attribute__((used)) void backdrop_fit(unsigned *v, int n)
{
    int i;
    if (n != 5 || v[0] != 0x43A0199Au || v[1] != 0x436F8000u || v[12] != 0xC3A0199Au || v[13] != 0xC36F8000u) return;
    for (i = 0; i < 5; i++) {
        v[6 * i] = (v[6 * i] & 0x80000000u) | 0x43B00000u;                 /* 320.2 -> 352 */
        v[6 * i + 1] = (v[6 * i + 1] & 0x80000000u) | 0x43840000u;         /* 239.5 -> 264 */
    }
}

/* ------------------------------------------------------------------------------------------------ CrystalHD.ini */
void __attribute__((used)) cheat_ini_reset(void) { CH_ON = 0; CH_X = 0; CH_Y = 0; CH_SIZE = 100; slowfx = 0.0f; }

MUF static void put_signed(char *o, int v)
{
    int m = v < 0 ? -v : v;
    o[0] = v < 0 ? '-' : '+';
    o[1] = (char)('0' + m / 10);
    o[2] = (char)('0' + m % 10);
}

/* at[]: where the four values sit in the section being written */
MUF void __attribute__((used)) cheat_ini_write(char *buf, const u16 *at)
{
    int size = CH_SIZE ? CH_SIZE : 100;
    buf[at[0]] = CH_ON ? '1' : '0';
    put_signed(buf + at[1], CH_X);
    put_signed(buf + at[2], CH_Y);
    buf[at[3]] = (char)('0' + size / 100);
    buf[at[3] + 1] = (char)('0' + size / 10 % 10);
    buf[at[3] + 2] = (char)('0' + size % 10);
}

MUF static int number(const char *s, const char *end, const char *key, int lo, int hi, int *out)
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

MUF void __attribute__((used)) cheat_ini_line(const char *s, const char *end)
{
    int v;
    if (number(s, end, "CheatMenu=", 0, 1, &v)) CH_ON = (u8)v;
    if (number(s, end, "CheatMenuX=", -10, 80, &v)) CH_X = (signed char)v;
    if (number(s, end, "CheatMenuY=", -30, 60, &v)) CH_Y = (signed char)v;
    if (number(s, end, "CheatMenuSize=", 60, 160, &v)) CH_SIZE = (u8)v;
}

/* ------------------------------------------------------------------------------------------------ glue */
#define SAVE    "  pushfl\n  pushal\n  subl $236, %esp\n  fnsave (%esp)\n  cld\n" \
                "  movups %xmm0, 108(%esp)\n  movups %xmm1, 124(%esp)\n  movups %xmm2, 140(%esp)\n  movups %xmm3, 156(%esp)\n" \
                "  movups %xmm4, 172(%esp)\n  movups %xmm5, 188(%esp)\n  movups %xmm6, 204(%esp)\n  movups %xmm7, 220(%esp)\n"
#define RESTORE "  movups 108(%esp), %xmm0\n  movups 124(%esp), %xmm1\n  movups 140(%esp), %xmm2\n  movups 156(%esp), %xmm3\n" \
                "  movups 172(%esp), %xmm4\n  movups 188(%esp), %xmm5\n  movups 204(%esp), %xmm6\n  movups 220(%esp), %xmm7\n" \
                "  frstor (%esp)\n  addl $236, %esp\n  popal\n  popfl\n"
#define STR2(x) #x
#define STR(x)  STR2(x)

/* rows 15-18 take no offset, so their draw calls are let through or not.  All are cdecl; the ones that report success
 * are told they had it. */
#define GATE(name, e, to) ".globl cheat_gate_" name "\n" "cheat_gate_" name ":\n" \
    "  testl $(1<<" STR(e) "), gone\n  jne 1f\n  pushl $" to "\n  ret\n" "1: movl $1, %eax\n  ret\n"

__asm__(
    ".section .entry,\"ax\"\n"
    "  jmp cheat_ini_write\n"           /* 0 */
    "  jmp cheat_ini_line\n"            /* 1 */
    "  jmp cheat_ini_reset\n"           /* 2 */
    "  jmp slow_dolly\n"                /* 3: from the camera update */
    ".text\n"
    ".globl cheat_pad_entry\n"          /* in front of ctl_pad at 0x93B96 (ebx = the pad) */
    "cheat_pad_entry:\n"
    SAVE
    "  pushl %ebx\n  call cheat_pad\n  addl $4, %esp\n"
    RESTORE
    "  pushl $" STR(CTL_PAD) "\n  ret\n"
    ".globl cheat_draw_entry\n"         /* replaces: call 0x113705 at the end of the 2D pass (0x8F85E) */
    "cheat_draw_entry:\n"
    "  movl $0x113705, %eax\n  call *%eax\n"
    SAVE
    "  call cheat_draw\n"
    RESTORE
    "  ret\n"
    ".globl cheat_list_entry\n"         /* replaces: call 0x5E6225 (state, context), calibration's list window */
    "cheat_list_entry:\n"
    SAVE
    "  pushl 280(%esp)\n  pushl 280(%esp)\n  call cheat_cal_draw\n  addl $8, %esp\n"  /* 236 + 32 + 4 flags + 4 */
    RESTORE
    "  pushl $0x5E6225\n  ret\n"
    ".globl cheat_hide_first\n"         /* replaces "mov 0x2c090c,%eax" at 0x5E3E25 */
    "cheat_hide_first:\n"
    "  pushfl\n  pushal\n  cld\n  pushl %ebp\n  call hide_first\n  addl $4, %esp\n  popal\n  popfl\n"
    "  movl 0x2C090C, %eax\n  ret\n"
    ".globl cheat_hide_second\n"        /* replaces "flds -0x1e0(%ebp)" at 0x5E3FBA */
    "cheat_hide_second:\n"
    "  pushfl\n  pushal\n  cld\n  pushl %ebp\n  call hide_second\n  addl $4, %esp\n  popal\n  popfl\n"
    "  flds -0x1e0(%ebp)\n  ret\n"
    ".globl cheat_row_name\n"           /* the list's row text and its ">" mark: call 0x5DBC31 */
    "cheat_row_name:\n"
    "  pushal\n  leal 36(%esp), %eax\n  pushl -0x78(%ebp)\n  pushl %eax\n  call row_name\n  addl $8, %esp\n  popal\n"
    "  pushl $0x5DBC31\n  ret\n"
    ".globl cheat_row_mark\n"
    "cheat_row_mark:\n"
    "  pushal\n  leal 36(%esp), %eax\n  pushl -0x78(%ebp)\n  pushl %eax\n  call row_mark\n  addl $8, %esp\n  popal\n"
    "  pushl $0x5DBC31\n  ret\n"
    ".globl cheat_hint\n"               /* the window's last line of help, then ours under it */
    "cheat_hint:\n"
    "  pushl 28(%esp)\n  pushl 28(%esp)\n  pushl 28(%esp)\n  pushl 28(%esp)\n  pushl 28(%esp)\n  pushl 28(%esp)\n"
    "  pushl 28(%esp)\n  movl $0x5DBC31, %eax\n  call *%eax\n  addl $28, %esp\n"
    "  pushal\n  leal 36(%esp), %eax\n  pushl %eax\n  call view_hint\n  addl $4, %esp\n  popal\n  ret\n"
    GATE("15_rect", 15, "0x5DBC43") GATE("15_text", 15, "0x5DBC31") GATE("15_flush", 15, "0x5E0C01")
    GATE("16_text", 16, "0x5DBC31") GATE("16_rect", 16, "0x5DBC43") GATE("16_quad", 16, "0x5E0F6B")
    GATE("17_text", 17, "0x5DBC31") GATE("17_quad", 17, "0x5E0F6B")
    GATE("18_text", 18, "0x5DBC31")
    ".globl cheat_radar\n"              /* replaces "mov $0x5DBCE4,%esi": the radar sample's block, skipped whole */
    "cheat_radar:\n"
    "  testl $2, gone\n  je 1f\n  movl $0x5DAC9E, (%esp)\n  ret\n"
    "1: movl $0x5DBCE4, %esi\n  ret\n"
    ".globl cheat_element\n"            /* in place of 0x5E1333: the list's row code (eax) to its row number */
    "cheat_element:\n"
    "  cmpl $7, %eax\n  jbe 4f\n  cmpl $0x23, %eax\n  ja 2f\n  testb $1, %al\n  jz 1f\n"
    "  subl $9, %eax\n  shrl %eax\n  addl $15, %eax\n  ret\n"
    "1: shrl %eax\n  subl $3, %eax\n  ret\n"
    "2: cmpl $0x27, %eax\n  jae 3f\n  subl $15, %eax\n  ret\n"
    "3: subl $20, %eax\n  ret\n"
    "4: xorl %eax, %eax\n  ret\n"
    ".globl cheat_step\n"               /* up or down (edx) from row eax: the new row code */
    "cheat_step:\n"
    "  pushl %edx\n  pushl %eax\n  call cal_step\n  addl $8, %esp\n  ret\n"
    ".globl cheat_value\n"              /* replaces "mov %eax,-0xb4(%ebp)" after "cmpl $0xe,-0x94(%ebp)": flags for jbe */
    "cheat_value:\n"
    "  movl %eax, -0xb4(%ebp)\n  cmpl $19, -0x94(%ebp)\n  jae 1f\n  cmpl $0xe, -0x94(%ebp)\n  ret\n"
    "1: pushal\n  pushl -0x78(%ebp)\n  pushl -0x94(%ebp)\n  call cal_value\n  addl $8, %esp\n"
    "  movl %eax, 20(%esp)\n  popal\n  movl $0x5E7006, (%esp)\n  ret\n"
    ".globl cheat_name\n"               /* the district (row 4) and vehicle (row 5) names, told apart by colour */
    "cheat_name:\n"
    "  cmpl $0xff61c2f7, 16(%esp)\n  jne 1f\n  testl $32, gone\n  jne 3f\n  jmp 2f\n"
    "1: testl $16, gone\n  jne 3f\n"
    "2: pushl $0x5E5723\n  ret\n"
    "3: movl $1, %eax\n  ret\n"
    ".globl exp_blips_stub\n"         /* replaces: call 0x9F95E (the radar's blips), for the HUD and the pause map */
    "exp_blips_stub:\n"
    "  movl $0x9F95E, %eax\n  call *%eax\n"
    SAVE
    "  call exp_radar\n"
    RESTORE
    "  ret\n"
    ".globl backdrop_stub\n"            /* replaces "mov [esi],ebx; testb $4,8(edi)" at 0x1AB8FD: corners (ebx) just read */
    "backdrop_stub:\n"
    "  pushal\n  cld\n  pushl 4(%esi)\n  pushl %ebx\n  call backdrop_fit\n  addl $8, %esp\n  popal\n"
    "  movl %ebx, (%esi)\n  testb $4, 8(%edi)\n  ret\n"      /* the game branches on that test next */
);
