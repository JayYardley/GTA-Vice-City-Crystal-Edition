/* The cheat menu's Experimental folder: teleports, righting a car, finishing the side missions and marking the hidden
 * packages on the radar and the map.  Included by cheats.c.  Every function here starts exp_, which is how the linker
 * puts them in their own part of .crx (build_crystal.py).
 *
 * Teleports and mission rewards are done by the game's own script commands, one at a time, run through its script
 * engine from a buffer of ours: what a mission hands out is what its script hands out, and a save made afterwards is an
 * ordinary save.
 */
#define EXPF         __attribute__((noinline))
#define G(n)         (*(volatile int *)(GAME(0x320AB0) + 4u * (n)))     /* a script's global $n */
#define PLAYER_ID    U8(0x373B2C)
#define WBSTATE      U8(GAME(0x2CA2CC) + 0x170u * PLAYER_ID)            /* 0 playing; wasted, busted */
#define CURR_AREA    U32(0x3CFC6C)                                      /* 0 outdoors */
#define PICKUP(i)    (GAME(0x4361A0) + 0x34u * (u32)(i))                /* pos, .., model +0x22, type +0x2E, gone +0x2F */
#define PACKAGE_MODEL  (*(volatile s16 *)0x2C2B18)
#define TRACE(i)     (GAME(0x441368) + 0x38u * (u32)(i))                /* a radar blip */
/* the saved spot: tenths of a metre, all zero for none.  controls.c keeps it in CrystalHD.ini */
#define SPOT         ((volatile int *)0x668FF0)
#define VERTS        ((u8 *)0x39BC38)

/* ------------------------------------------------------------------------------------------------ script commands */
static u8 exp_script[0x88] __attribute__((aligned(4)));
static u8 exp_code[40];
static int exp_len;

static void exp_bytes(u32 v, int n) { while (n--) { exp_code[exp_len++] = (u8)v; v >>= 8; } }
static void exp_op(u32 op) { exp_len = 0; exp_bytes(op, 2); }
static void exp_int(int v) { exp_bytes(1, 1); exp_bytes((u32)v, 4); }
static void exp_float(float v) { exp_bytes(6, 1); exp_bytes(bits(v), 4); }
static void exp_var(int n) { exp_bytes(2, 1); exp_bytes((u32)n * 4u, 2); }

/* CRunningScript::ProcessOneCommand on a script of our own whose instruction pointer is our buffer */
EXPF static void exp_go(void)
{
    u32 i, self = (u32)exp_script, f = 0x56F18;
    for (i = 0; i < sizeof exp_script; i++) exp_script[i] = 0;
    U32((u32)exp_script + 0x10) = (u32)exp_code - GAME(0x320AB0);
    __asm__ volatile("pushl %%ebx\n call *%1\n popl %%ebx" : "+a"(self), "+r"(f) : : "ecx", "edx", "esi", "edi", "memory", "cc");
}

static void exp_set(int var, int v) { exp_op(0x0004); exp_var(var); exp_int(v); exp_go(); }
static void exp_cmd(u32 op, int a) { exp_op(op); exp_int(a); exp_go(); }
static void exp_player(u32 op, int a) { exp_op(op); exp_int(PLAYER_ID); exp_int(a); exp_go(); }

EXPF static void exp_point(u32 op, const float *at, int player)
{
    int i;
    exp_op(op);
    if (player) exp_int(PLAYER_ID);
    for (i = 0; i < 3; i++) exp_float(at[i]);
    exp_go();
}

/* ------------------------------------------------------------------------------------------------ teleports */
/* Places the game itself puts people or marks on its map (hospital and police restarts, safehouses, contacts,
 * businesses), each moved a few metres off any point its scripts watch, and checked against the map's collision for
 * level ground underfoot and room around.  x, y, ground */
static const float EXP_TP[][3] = {
    /* Vice Beach south */
    { 224.24f, -1266.85f, 9.88f }, { -55.40f, -1481.80f, 9.40f }, { -108.30f, -974.40f, 9.42f },
    { 94.16f, -810.36f, 9.42f }, { 127.05f, -825.34f, 9.42f }, { 405.45f, -465.26f, 9.08f },
    { -239.53f, -1353.43f, 7.07f }, { 23.98f, -1494.03f, 14.36f },
    /* Vice Beach north */
    { 507.80f, -63.80f, 9.54f }, { 505.57f, 504.58f, 10.30f }, { 493.50f, 703.10f, 11.06f },
    { 312.50f, 376.30f, 12.18f }, { 421.75f, 601.46f, 11.14f }, { 357.91f, 1056.63f, 17.00f },
    { 519.40f, 1273.70f, 15.61f },
    /* the islands */
    { -386.25f, -538.46f, 16.24f }, { -236.75f, -489.74f, 10.17f }, { 4.06f, 975.45f, 9.90f },
    /* Downtown */
    { -828.15f, 1302.46f, 10.62f }, { -683.67f, 1195.62f, 10.03f }, { -552.10f, 703.60f, 19.47f },
    { -589.91f, 655.96f, 10.03f }, { -819.37f, 1160.12f, 10.03f }, { -657.28f, 757.07f, 10.29f },
    { -1002.84f, 175.94f, 9.76f }, { -1099.54f, 335.35f, 10.22f },
    /* Little Haiti and south */
    { -959.34f, 150.39f, 8.20f }, { -1054.75f, -280.36f, 10.26f }, { -882.98f, -467.07f, 12.07f },
    { -871.90f, -682.30f, 10.19f }, { -1176.65f, -602.46f, 10.60f }, { -896.50f, -575.10f, 11.97f },
    { -1011.57f, -848.01f, 12.05f }, { -1473.90f, -825.30f, 13.83f }, { -657.45f, -1480.74f, 12.48f },
};

#define TP_WAIT      120                 /* frames to find the ground at a marker whose height nothing says */
static float exp_to[3], exp_from[3];
static u8 exp_left, exp_tries;

static int exp_kind(u32 veh) { return I32(veh + 0x29C); }              /* 0 car, 1 boat */
static u32 exp_vehicle(u32 ped) { return U8(ped + 0x3AC) ? U32(ped + 0x3A8) : 0; }

EXPF static void exp_where(float *at)
{
    u32 ped = player(), e = ped ? exp_vehicle(ped) : 0;
    int i;
    if (!e) e = ped;
    for (i = 0; i < 3; i++) at[i] = e ? F32(e + 0x34 + 4 * i) : 0.0f;
}

/* at[2] is the ground; -99 or lower: not known */
EXPF static void exp_teleport(const float *at)
{
    u32 ped = player(), veh;
    float to[3];
    int i;
    if (!ped || WBSTATE) return;
    if (CURR_AREA) { say("Leave the building first"); return; }         /* or the city would not be drawn */
    veh = exp_vehicle(ped);
    if (veh && exp_kind(veh) == 1) { say("Leave the boat first"); return; }
    exp_where(exp_from);
    for (i = 0; i < 3; i++) to[i] = at[i];
    exp_left = 0;
    if (to[2] <= -99.0f) {                  /* hold him high until the ground there is loaded, then set down */
        to[2] = 60.0f;
        exp_left = TP_WAIT;
        exp_tries = 0;
    }
    for (i = 0; i < 3; i++) exp_to[i] = to[i];
    exp_point(0x03CB, to, 0);               /* LOAD_SCENE */
    exp_point(0x0055, to, 1);               /* SET_PLAYER_COORDINATES: on foot or with the vehicle */
    close_menu();
    announce(1);
}

/* once a frame of play */
EXPF static void exp_tick(void)
{
    float g;
    if (!exp_left) return;
    exp_left--;
    if (!player() || WBSTATE) { exp_left = 0; return; }
    if (++exp_tries > 3 && ground(exp_to[0], exp_to[1], 300.0f, &g)) {
        exp_to[2] = g;
        exp_point(0x0055, exp_to, 1);
        exp_left = 0;
        return;
    }
    if (!exp_left) {                        /* no ground there at all: back where he was */
        exp_from[2] -= 1.0f;
        exp_point(0x03CB, exp_from, 0);
        exp_point(0x0055, exp_from, 1);
        return;
    }
    exp_point(0x0055, exp_to, 1);           /* no falling while it loads */
}

EXPF static void exp_save(void)
{
    u32 ped = player();
    float at[3], g;
    int i, old[3], v[3];
    if (!ped || WBSTATE) return;
    if (CURR_AREA) { say("Not inside a building"); return; }
    exp_where(at);
    if (ground(at[0], at[1], at[2], &g) && at[2] - g < 3.0f) at[2] = g;
    else at[2] -= 1.0f;
    for (i = 0; i < 3; i++) {
        if (at[i] > 2500.0f || at[i] < -2500.0f) return;           /* off the map */
        v[i] = (int)(at[i] * 10.0f);
        old[i] = SPOT[i];
        SPOT[i] = v[i];
    }
    if (((int (*)(void))SAVE_FN)()) { say("Spot saved"); announce(1); }
    else {
        for (i = 0; i < 3; i++) SPOT[i] = old[i];
        say("Could not write CrystalHD.ini");
    }
}

EXPF static void exp_goto_saved(void)
{
    float at[3];
    int i;
    if (!SPOT[0] && !SPOT[1] && !SPOT[2]) { say("No spot saved yet"); return; }
    for (i = 0; i < 3; i++) {
        at[i] = (float)SPOT[i] * 0.1f;
        if (at[i] > 2500.0f || at[i] < -2500.0f) { say("The saved spot is off the map"); return; }
    }
    exp_teleport(at);
}

/* the entity a blip follows: the game's own pool lookups */
static u32 exp_entity(int type, u32 handle)
{
    u32 e, f, c, d, pool;
    if (type == 1) { f = 0x32D70; c = handle; d = U32(0x3CFCC0); }
    else if (type == 2) { f = 0x32DA0; c = handle; d = U32(0x3CFCBC); }
    else { f = 0x5A613; pool = U32(0x3CFCCC); c = pool; d = handle; }
    __asm__ volatile("call *%1" : "=a"(e), "+r"(f), "+c"(c), "+d"(d) : : "memory", "cc");
    if (e && type == 2 && U8(e + 0x3AC) && U32(e + 0x3A8)) e = U32(e + 0x3A8);
    return e;
}

/* the nearest thing the radar is pointing to: a place first, then something that moves.  Contacts' letters and other
 * icons are not objectives */
EXPF static void exp_marker(void)
{
    float me[3], at[3] = { 0.0f, 0.0f, 0.0f }, best = 0.0f;
    int i, pass, have = 0;
    if (!player()) return;
    exp_where(me);
    for (pass = 0; pass < 2 && !have; pass++)
        for (i = 0; i < 75; i++) {
            u32 t = TRACE(i), e;
            int type = (int)U32(t + 4), k;
            float p[3], d;
            if (!U8(t + 0x27) || !U16(t + 0x32) || U16(t + 0x34)) continue;         /* unused, hidden, an icon */
            if (pass == 0) {
                if (type != 4) continue;
                for (k = 0; k < 3; k++) p[k] = F32(t + 0x18 + 4 * k);
            } else {
                if (type < 1 || type > 3 || !(e = exp_entity(type, U32(t + 8)))) continue;
                p[0] = F32(e + 0x34) + 3.0f; p[1] = F32(e + 0x38) + 3.0f; p[2] = F32(e + 0x3C) - 0.5f;
            }
            d = (p[0] - me[0]) * (p[0] - me[0]) + (p[1] - me[1]) * (p[1] - me[1]);
            if (have && d >= best) continue;
            have = 1; best = d;
            for (k = 0; k < 3; k++) at[k] = p[k];
        }
    if (!have) { say("No marker on the radar"); return; }
    exp_teleport(at);
}

/* ------------------------------------------------------------------------------------------------ righting a car */
EXPF static void exp_flip(void)
{
    u32 ped = player(), v = ped ? exp_vehicle(ped) : 0;
    float x, y, len;
    int i;
    if (!v || exp_kind(v) != 0) { say("Get in a car first"); return; }
    x = F32(v + 0x14); y = F32(v + 0x18);                  /* keep the way it points */
    if (x * x + y * y < 0.04f) { x = -F32(v + 8); y = F32(v + 4); }
    __asm__("fsqrt" : "=t"(len) : "0"(x * x + y * y));
    if (len > 0.0f) { x /= len; y /= len; } else { x = 0.0f; y = 1.0f; }
    /* the car's own Teleport: out of the world and back, level, at rest */
    ((void (__attribute__((thiscall)) *)(u32, float, float, float))U32(U32(v) + 0x2C))
        (v, F32(v + 0x34), F32(v + 0x38), F32(v + 0x3C) + 1.0f);
    for (i = 0; i < 3; i++) F32(v + 4 + 4 * i) = F32(v + 0x14 + 4 * i) = F32(v + 0x24 + 4 * i) = 0.0f;
    F32(v + 4) = y; F32(v + 8) = -x;
    F32(v + 0x14) = x; F32(v + 0x18) = y;
    F32(v + 0x2C) = 1.0f;
    announce(1);
}

/* ------------------------------------------------------------------------------------------------ side missions */
/* What each mission's own script does when its reward is earned (main.scm), and nothing else.  The global is the one
 * the script checks so that the reward comes once. */
static const u16 EXP_DONE[] = { 1581, 1583, 1582, 373, 389 };       /* M_MEDIC, M_FIRE, M_COP, M_TAXI, M_PIZZA */

EXPF static int exp_side_done(int m) { return G(EXP_DONE[m]) != 0; }

EXPF static void exp_side(int m)
{
    if (!player() || WBSTATE) return;
    if (G(313)) { say("Finish the mission first"); return; }            /* the script's "on a mission" */
    if (exp_side_done(m)) { say("Already complete"); return; }
    switch (m) {
    case M_MEDIC:                                                       /* level 12: infinite sprint */
        exp_cmd(0x0403, 12);
        exp_player(0x0330, 1);
        break;
    case M_FIRE:                                                        /* fireproof */
        exp_player(0x055D, 1);
        break;
    case M_COP:                                                         /* more armour, and some now */
        exp_player(0x055F, 50);
        exp_op(0x035F); exp_var(3); exp_int(150); exp_go();
        break;
    case M_TAXI:                                                        /* taxi jump */
        exp_cmd(0x0572, 1);
        break;
    case M_PIZZA:                                                       /* more health, and the Pizzaboy spawn */
        exp_op(0x014C); exp_var(1834); exp_int(101); exp_go();
        exp_player(0x055E, 50);
        break;
    }
    exp_cmd(0x030C, 1);                                                 /* PLAYER_MADE_PROGRESS */
    exp_op(0x0595); exp_go();                                           /* REGISTER_ODDJOB_MISSION_PASSED */
    exp_set(EXP_DONE[m], m == M_MEDIC ? 2 : 1);                         /* 2: its help text has been shown */
    say("Complete: the reward is yours");
    announce(1);
}

/* ------------------------------------------------------------------------------------------------ hidden packages */
static u8 exp_packs;                                 /* until the console is switched off */

static int exp_package(int i)
{
    u32 p = PICKUP(i);
    return U8(p + 0x2E) == 6 && !U8(p + 0x2F) && *(volatile s16 *)(p + 0x22) == PACKAGE_MODEL;
}

EXPF static int exp_packages_left(void)
{
    int i, n = 0;
    for (i = 0; i < 336; i++) n += exp_package(i);
    return n;
}

static void exp_world_to_radar(float *out, const float *world)
{
    u32 f = 0xA0D55;
    __asm__ volatile("call *%0" : "+r"(f), "+a"(world), "+c"(out) : : "edx", "memory", "cc");
}

static void exp_radar_to_screen(float *screen, const float *radar)
{
    u32 f = 0xA0B12;
    __asm__ volatile("call *%0" : "+r"(f), "+S"(radar), "+D"(screen) : : "eax", "ecx", "edx", "memory", "cc");
}

static void exp_quad(const float *xy, u32 colour)
{
    int i;
    for (i = 0; i < 4; i++) {
        u8 *q = VERTS + i * 0x1C;
        F32(q) = xy[2 * i];
        F32(q + 4) = xy[2 * i + 1];
        F32(q + 8) = F32(0x39BC30);
        F32(q + 0xC) = F32(0x39BC34);
        U32(q + 0x10) = colour;
        F32(q + 0x14) = 0.0f;
        F32(q + 0x18) = 0.0f;
    }
    ((void (*)(int, void *, int))0x12EEA6)(7, VERTS, 4);
}

/* up: the package is above him; down: below; square: about level */
static void exp_shape(float x, float y, float r, float wide, int way, u32 c)
{
    float w = r * wide, s = way ? r : r * 0.8f, t = way ? w : w * 0.8f;
    float q[8];
    if (way > 0) { q[0] = x; q[1] = y - r; q[2] = x + w; q[3] = y + r; q[4] = x - w; q[5] = y + r; q[6] = x - w; q[7] = y + r; }
    else if (way < 0) { q[0] = x - w; q[1] = y - r; q[2] = x + w; q[3] = y - r; q[4] = x; q[5] = y + r; q[6] = x; q[7] = y + r; }
    else { q[0] = x - t; q[1] = y - s; q[2] = x + t; q[3] = y - s; q[4] = x + t; q[5] = y + s; q[6] = x - t; q[7] = y + s; }
    exp_quad(q, c);
}

EXPF static void exp_mark(const float *radar, float dz)
{
    float screen[2], one = (float)I32(0x2C0908) / 480.0f, squeeze, wide;
    int way = dz > 2.0f ? 1 : dz < -2.0f ? -1 : 0;
    squeeze = F32(0x5D4438) != 0.0f ? F32(0x5D4438) : F32(0x52A8EC);
    if (!(squeeze > 0.1f)) squeeze = 1.0f;
    wide = 1.0f / squeeze;
    exp_radar_to_screen(screen, radar);
    exp_shape(screen[0], screen[1] + (way > 0 ? -0.6f : way < 0 ? 0.6f : 0.0f) * one, 6.0f * one, wide, way, 0xE6000000u);
    exp_shape(screen[0], screen[1], 3.8f * one, wide, way, 0xFF60E870u);
}

/* After the radar's blips, on the HUD and on the pause map.  The map shows every package.  The radar shows those in
 * range, or the way to the nearest if there is none. */
void __attribute__((used)) exp_radar(void)
{
    float me[3], near_[2] = { 0.0f, 0.0f }, best = 0.0f, dz = 0.0f;
    int i, shown = 0, have = 0, map;
    if (!exp_packs || !CH_ON || U8(0x43F43D) == 1 || !U8(0x39637D) || !player()) return;
    map = U8(0x440EA1) != 0;
    exp_where(me);
    ((int (*)(int, int))0x1CE490)(1, 0);                    /* no texture, vertex alpha */
    ((int (*)(int, int))0x1CE490)(12, 1);
    for (i = 0; i < 336; i++) {
        float at[2], r[2], d;
        u32 p = PICKUP(i);
        if (!exp_package(i)) continue;
        at[0] = F32(p); at[1] = F32(p + 4);
        exp_world_to_radar(r, at);
        if (map || r[0] * r[0] + r[1] * r[1] <= 1.0f) {
            exp_mark(r, F32(p + 8) - me[2]);
            shown++;
            continue;
        }
        d = (at[0] - me[0]) * (at[0] - me[0]) + (at[1] - me[1]) * (at[1] - me[1]);
        if (have && d >= best) continue;
        have = 1; best = d; dz = F32(p + 8) - me[2];
        near_[0] = r[0]; near_[1] = r[1];
    }
    if (!shown && have) {
        float len;
        __asm__("fsqrt" : "=t"(len) : "0"(near_[0] * near_[0] + near_[1] * near_[1]));
        near_[0] /= len; near_[1] /= len;
        exp_mark(near_, dz);
    }
}
