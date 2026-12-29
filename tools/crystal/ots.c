/* Over-the-shoulder camera (experimental, off unless the user turns it on).
 *
 * Active on foot, on the closest White zoom, with the modern camera:
 *   ots_cam    in place of the modern orbit: the right stick aims the view, nothing swings it behind Tommy;
 *              Tommy turns with it while aiming or firing.
 *   ots_group  picks the game's own strafe and backpedal animations while a ranged weapon is up.
 *   ots_move   lets the game's strafe movement run for this view (it only did for first-person weapons).
 *   ots_flame, ots_throw   flame and thrown weapons follow the view up and down.
 *   ots_apply  moves the finished camera to the shoulder and keeps it out of walls (CCamera::Process, 0x81721).
 *              Aiming a gun also pulls in and slows the stick (ots_apply does the distance).
 *   ots_arm    tilts the arm the game aims to the view's pitch.
 *   ots_aim    sends the player's shots to what is under the middle of the screen.
 *   vp_legs    frees his legs from a gun's firing pose while he strafes.
 *   vp_heft    slows that strafe by the weight of the gun.
 *   vp_target  no lock-on in this view: a gentle pull and drag onto people while aiming instead.
 * It is the only view on foot: the White button does not change it.  The crosshair is drawn by hud.c.
 *
 * Included by controls.c.
 */
#define F32A(a)   (*(volatile float *)(a))
#define OTS_ON    U8(0x600F4F)
#define OTS_VIEW  U8(0x600F58)          /* 1: this view owns the aim, 2: and wants a crosshair (read by hud.c) */
#define PLAYER()  (((unsigned char *(*)(void))0xB140F)())
#define CAM_POS   ((const volatile float *)0x43F400)
#define CAM_FWD   ((const volatile float *)0x43F3E0)

#define OTS_BACK   2.2f        /* metres behind the pivot */
#define OTS_SIDE   0.55f       /* to the right */
#define OTS_HEAD   0.55f       /* pivot above the ped's centre */
#define OTS_LIFT   0.10f       /* camera above the pivot's line */
#define OTS_PAD    0.20f       /* clearance kept from walls, and the width of the collision probe */
#define OTS_NEAR   0.25f       /* near clip while the view is this close */
#define OTS_UP     0.90f       /* how far the view tilts up and down, radians */
#define OTS_DOWN   (-1.00f)
#define OTS_REACH  90.0f       /* how far the crosshair looks for something to aim at */
#define PI         3.14159265f
#define OTS_AIM_BACK 0.70f     /* how much closer the view comes while aiming */
#define OTS_AIM_FOV  50.0f     /* and how far the lens narrows, degrees */
#define OTS_AIM_SLOW 0.45f     /* and how much slower the stick turns */
#define OTS_SQUEEZE 1.0f       /* nearer than this, the view rises ... */
#define OTS_OVER    0.55f      /* ... by up to this much per metre, to look over his head instead of into it */
#define PED_ATTACK  16
#define PED_ZOOM    F32A(0x43F530)    /* 1 = the closest follow zoom, the one this view lives on */
#define VP_ASSIST   U8(0x670F0C)      /* aim assist under LT, 0 (off) .. 10 (Crystal Config) */
#define VPF         __attribute__((noinline))      /* vp_*: placed with the rest of this code (build_crystal.py) */
#define AST_RANGE   35.0f      /* aim assist: how far off a person can be, or the gun's range if that is less */
#define AST_WIDE    0.9f       /* it reaches this far either side of the chest, in metres */
#define AST_TALL    1.1f       /* and this far above and below */
#define AST_MIN     0.02f      /* never a smaller angle than this however far off (radians) */
#define AST_MAX     0.14f      /* nor a wider one close up */
#define AST_PULL    0.006f     /* most it turns the view a game tick at full strength: about 17 degrees a second */
#define AST_DRAG    0.5f       /* most of the stick's speed it takes away on a target, at full strength */
#define PED_SIZE    0x6D8u     /* one slot of the ped pool */
#define OTS_FOCUS   0.80f      /* aiming, he also strafes at this much of the gun's usual pace */
#define OTS_FLAME   0.70f      /* the flamethrower's aim keeps more of its speed: it is for sweeping */

static float ots_blend, ots_back = OTS_BACK, ots_side = OTS_SIDE;
static float ots_yaw, ots_pitch, ots_zoom;
static unsigned char *ots_armed;         /* ped whose gun arm we asked the game to aim */
static unsigned char ots_strafe;         /* he is facing where the view looks, whichever way the stick goes */
unsigned char *__attribute__((used)) vp_me;     /* the player, for the hooks */

/* CWorld::ProcessLineOfSight.  For the camera (shot = 0): buildings, vehicles, objects and dummies, passing
 * see-through and camera-ignored surfaces.  For a shot (shot = 1): the game's own bullet flags, peds included.
 * Returns the fraction of from->to that is clear. */
static float ots_trace(const float *from, const float *to, int shot)
{
    float col[24];
    void *ent = 0;
    void *pe = &ent, *pc = col;
    unsigned r;
    int c = shot;
    __asm__ volatile("pushl %%ecx\n xorl $1,%%ecx\n pushl %%ecx\n pushl %%ecx\n xorl $1,%%ecx\n"
                     "pushl $1\n pushl $1\n pushl %%ecx\n pushl $1\n pushl $1\n"
                     "pushl %[ent]\n pushl %[col]\n movl $0xAAB4D,%%eax\n call *%%eax\n addl $40,%%esp"
                     : "=a"(r), "+D"(from), "+b"(to), [ent] "+S"(pe), [col] "+d"(pc), "+c"(c)
                     :
                     : "memory", "cc");
    if (!(r & 0xFF)) return 1.0f;
    {
        float num = 0.0f, den = 0.0f;
        int i;
        for (i = 0; i < 3; i++) {
            float d = to[i] - from[i];
            num += (col[i] - from[i]) * d;
            den += d * d;
        }
        return den > 1e-6f && num > 0.0f ? (num < den ? num / den : 1.0f) : 0.0f;
    }
}

static float ots_sqrt(float v) { __asm__("fsqrt" : "+t"(v)); return v; }

/* in at once, out gently */
static void ots_ease(float *cur, float want, float ts)
{
    float k = 0.12f * ts;
    if (want < *cur) *cur = want;
    else *cur += (want - *cur) * (k > 1.0f ? 1.0f : k);
}

static float ots_atan2(float y, float x)
{
    float r;
    __asm__("fpatan" : "=t"(r) : "0"(x), "u"(y) : "st(1)");
    return r;
}

static void ots_sincos(float a, float *s, float *c)
{
    __asm__("fsincos" : "=t"(*c), "=u"(*s) : "0"(a));
}

static float ots_wrap(float a)
{
    while (a > PI) a -= 2.0f * PI;
    while (a < -PI) a += 2.0f * PI;
    return a;
}

/* the player, if camera record c is following him on foot with the shoulder view switched on */
static unsigned char *ots_ped(const unsigned char *c)
{
    unsigned char *ped;
    if (!OTS_ON || !(U8(0x600F40) & 4) || *(const volatile unsigned short *)(c + 0xC) != 4 || U8(0x43F43D)) return 0;
    ped = *(unsigned char *const volatile *)(c + 0x1B0);
    return ped && ped == PLAYER() ? ped : 0;
}

/* heading for a car door, climbing in or out, or sitting in one: the view lets go.  States 0x18 seek car, 0x19 seek
 * boat, 0x32..0x35 driving, passenger, taxi passenger, open door, 0x38..0x3C carjack, dragged out, enter, steal, exit. */
static int ots_boarding(const unsigned char *ped)
{
    int s = *(const volatile int *)(ped + 0x244);
    return ped[0x3AC] || s == 0x18 || s == 0x19 || (s >= 0x32 && s <= 0x35) || (s >= 0x38 && s <= 0x3C);
}

/* right stick as the game reads it for the camera (fn = 0x947B4 across, 0x947E1 up and down) */
static float ots_axis(unsigned fn)
{
    unsigned r;
    int v;
    float a;
    __asm__ volatile("pushl %%ebx\n pushl %%esi\n pushl %%edi\n movl $0x441058,%%edi\n call *%1\n"      /* edi = pad */
                     " popl %%edi\n popl %%esi\n popl %%ebx"
                     : "=a"(r), "+r"(fn) : : "ecx", "edx", "memory", "cc");
    v = (short)r;
    v = v > 20 ? v - 20 : v < -20 ? v + 20 : 0;                /* the orbit camera's dead zone */
    a = (float)v / 107.0f;
    return a * (0.5f + 0.5f * (a < 0.0f ? -a : a));             /* gentler near the middle, for aiming */
}

static int ots_pad(int c) { return PADNEW[c]; }

/* the left stick as the game reads it for walking (fn = 0x94078 across, 0x940A0 up and down) */
static float ots_walk(unsigned fn)
{
    unsigned r;
    __asm__ volatile("pushl %%ebx\n pushl %%esi\n pushl %%edi\n movl $0x441058,%%edi\n call *%1\n"
                     " popl %%edi\n popl %%esi\n popl %%ebx"
                     : "=a"(r), "+r"(fn) : : "ecx", "edx", "memory", "cc");
    return (float)(short)r;
}

/* CPed::SetAimFlag(heading): the game raises the gun arm that way, as PC mouse aim does */
static void ots_arm_on(unsigned char *ped, float h)
{
    unsigned a = 0, d = (unsigned)ped;
    __asm__ volatile("movss %2,%%xmm0\n pushal\n pushl $1\n movl $0xC11D3,%%ecx\n call *%%ecx\n popal"
                     : "+a"(a), "+d"(d) : "m"(h) : "memory", "cc");
}

/* CPed::ClearPointGun: put the arm down again, if it was us who raised it */
static void ots_arm_off(void)
{
    unsigned char *ped = ots_armed;
    ots_armed = 0;
    if (ped && ped == PLAYER()) {
        unsigned c = (unsigned)ped;
        __asm__ volatile("pushal\n movl $0xC12A7,%%eax\n call *%%eax\n popal" : "+c"(c) : : "memory", "cc");
    }
}

static float vp_abs(float v) { return v < 0.0f ? -v : v; }
static float vp_min(float a, float b) { return a < b ? a : b; }
static float vp_max(float a, float b) { return a > b ? a : b; }

/* CPlayerPed::ClearWeaponTarget: drop a lock-on that was there before the view took over */
VPF static void vp_unlock(unsigned char *ped)
{
    __asm__ volatile("pushal\n movl %0, %%edi\n movl $0xF1133, %%eax\n call *%%eax\n popal" : : "r"(ped) : "memory", "cc");
}

/* The person nearest the middle of the screen and within the assist's reach.  Returns 0 to 1, how near the middle
 * (0 = nobody), and how far the view would have to turn to be on his chest.  Anyone on foot and alive who is not with
 * you counts; someone aiming at you or out to kill you wins over a bystander. */
VPF static float vp_target(const unsigned char *me, const float *pivot, float range, float *off_yaw, float *off_pitch)
{
    unsigned pool = U32(0x3CFCBC), n, i;
    const volatile unsigned char *flags;
    unsigned char *base, *ped;
    float best = 1.0f, found = 0.0f, to[3], d[3], h, ey, ep, wide, tall, at, rank, far;
    int k, state, obj;

    if (!pool) return 0.0f;
    base = *(unsigned char *volatile *)pool;
    flags = *(unsigned char *volatile *)(pool + 4);
    n = U32(pool + 8);
    for (i = 0; i < n && i < 1000u; i++) {
        if (flags[i] & 0x80) continue;
        ped = base + i * PED_SIZE;
        state = *(volatile int *)(ped + 0x244);
        if (ped == me || state == 54 || state == 55 || ped[0x3AC]) continue;     /* dying, dead, in a vehicle */
        if (*(unsigned char *volatile *)(ped + 0x184) == me) continue;          /* following you */
        for (k = 0, far = 0.0f; k < 3; k++) {
            to[k] = *(volatile float *)(ped + 0x34 + 4 * k) + (k == 2 ? 0.2f : 0.0f);
            d[k] = to[k] - CAM_POS[k];
            far += (to[k] - pivot[k]) * (to[k] - pivot[k]);
        }
        h = ots_sqrt(d[0] * d[0] + d[1] * d[1]);
        if (far > range * range || h < 0.5f) continue;
        ey = ots_wrap(ots_atan2(d[1], d[0]) - ots_yaw);
        ep = ots_atan2(d[2], h) - ots_pitch;
        wide = vp_max(vp_min(ots_atan2(AST_WIDE, h), AST_MAX), AST_MIN);
        tall = vp_max(vp_min(ots_atan2(AST_TALL, h), AST_MAX), AST_MIN);
        at = vp_max(vp_abs(ey) / wide, vp_abs(ep) / tall);                      /* 1 = the edge of the reach */
        if (!(at < 1.0f)) continue;
        obj = *(volatile int *)(ped + 0x164);
        rank = at;
        if (*(unsigned char *volatile *)(ped + 0x508) == me ||                  /* aiming at you, or told to kill you */
            ((obj == 8 || obj == 9) && *(unsigned char *volatile *)(ped + 0x16C) == me)) rank *= 0.4f;
        if (!(rank < best) || ots_trace(pivot, to, 0) < 0.97f) continue;        /* not through walls or cars */
        best = rank;
        found = vp_min((1.0f - at) * 2.0f, 1.0f);                               /* full over the inner half */
        *off_yaw = ey;
        *off_pitch = ep;
    }
    return found;
}

/* the pull for one axis: towards the target, never faster than rate, and never against a stick turning away */
VPF static float vp_pull(float off, float stick, float rate, float ts)
{
    if (stick * off < 0.0f) return 0.0f;
    return vp_max(vp_min(off * vp_min(0.08f * ts, 1.0f), rate * ts), -rate * ts);
}

/* The guns' firing animations move the legs as well, which roots him.  While he strafes, the leg tracks of every
 * animation laid over his movement are switched off, and put back when he stops.
 * An association has its own track table: count +0xC, table +0x10, 0x1C each, the track (name at +8) at +0x14. */
#define VP_LEGS 32
static struct { unsigned char *assoc, *hier, **slot, *track; } vp_leg[VP_LEGS];
static int vp_nlegs;

static int vp_has(const char *s, const char *part)
{
    int i;
    for (; *s; s++) {
        for (i = 0; part[i] && (s[i] | 32) == part[i]; i++) ;
        if (!part[i]) return 1;
    }
    return 0;
}

VPF static void vp_legs(unsigned char *ped, int off)
{
    unsigned char *clump, *link, *a, **slot;
    int i, k, n, was = vp_nlegs;
    if (!was && !off) return;
    vp_nlegs = 0;
    if (!ped || !(clump = *(unsigned char **)(ped + 0x4C))) return;
    /* put back what was taken last frame, on the animations that are still there */
    for (link = **(unsigned char ***)(clump + U32(0x3CFAE0)); link; link = *(unsigned char **)link) {
        a = link - 4;
        for (k = 0; k < was; k++)
            if (vp_leg[k].assoc == a && vp_leg[k].hier == *(unsigned char **)(a + 0x14) && !*vp_leg[k].slot)
                *vp_leg[k].slot = vp_leg[k].track;
    }
    if (!off) return;
    for (link = **(unsigned char ***)(clump + U32(0x3CFAE0)); link; link = *(unsigned char **)link) {
        a = link - 4;
        if ((*(unsigned short *)(a + 0x2E) & 0x30) != 0x10) continue;        /* partial, not a movement */
        n = *(short *)(a + 0xC);
        for (i = 0; i < n && vp_nlegs < VP_LEGS; i++) {
            slot = (unsigned char **)(*(unsigned char **)(a + 0x10) + i * 0x1C + 0x14);
            if (!*slot || !(vp_has((char *)*slot + 8, "pelvis") || vp_has((char *)*slot + 8, "thigh") ||
                            vp_has((char *)*slot + 8, "calf") || vp_has((char *)*slot + 8, "foot") ||
                            vp_has((char *)*slot + 8, "root"))) continue;
            vp_leg[vp_nlegs].assoc = a;
            vp_leg[vp_nlegs].hier = *(unsigned char **)(a + 0x14);
            vp_leg[vp_nlegs].slot = slot;
            vp_leg[vp_nlegs++].track = *slot;
            *slot = 0;
        }
    }
}

/* The bigger the gun, the slower he strafes with it.  His walking and running animations are played slower, so the
 * feet stay with the ground, and only those: the gun fires as fast as ever.  Association: speed +0x24, id +0x2C,
 * flags +0x2E (0x20 moving; ids 4 to 6 are the step off and the stops). */
#define VP_SLOWED 16
static struct { unsigned char *assoc, *hier; float was, now; } vp_slow[VP_SLOWED];
static int vp_nslow;

VPF static float vp_weight(int w)
{
    if (w >= 19 && w <= 21) return 0.70f;           /* shotguns */
    if (w == 26 || w == 27) return 0.75f;           /* M4, Ruger */
    if (w == 32 || w == 33) return 0.60f;           /* M60, minigun */
    if (w == 30) return 0.50f;                      /* rocket launcher */
    return 1.0f;                                    /* pistols, SMGs, what is thrown; the flamethrower is right as it is */
}

VPF static void vp_heft(unsigned char *ped, float k)
{
    unsigned char *clump, *link, *a;
    float *speed;
    int i, id, was = vp_nslow;
    if (!was && k >= 1.0f) return;
    vp_nslow = 0;
    if (!ped || !(clump = *(unsigned char **)(ped + 0x4C))) return;
    for (link = **(unsigned char ***)(clump + U32(0x3CFAE0)); link; link = *(unsigned char **)link) {
        a = link - 4;
        speed = (float *)(a + 0x24);
        /* back to the game's own speed first, if it is still the one we wrote */
        for (i = 0; i < was; i++)
            if (vp_slow[i].assoc == a && vp_slow[i].hier == *(unsigned char **)(a + 0x14) && *speed == vp_slow[i].now) {
                *speed = vp_slow[i].was;
                break;
            }
        id = *(short *)(a + 0x2C);
        if (k >= 1.0f || vp_nslow >= VP_SLOWED || !((*(unsigned short *)(a + 0x2E) & 0x20) || (id >= 4 && id <= 6))) continue;
        vp_slow[vp_nslow].assoc = a;
        vp_slow[vp_nslow].hier = *(unsigned char **)(a + 0x14);
        vp_slow[vp_nslow].was = *speed;
        vp_slow[vp_nslow++].now = *speed *= k;
    }
}

/* a stick axis (-127..127 and a bit) with the orbit camera's dead zone, gentler near the middle */
VPF static float vp_stick(int v)
{
    float a;
    v = v > 20 ? v - 20 : v < -20 ? v + 20 : 0;
    a = (float)v / 107.0f;
    return a * (0.5f + 0.5f * (a < 0.0f ? -a : a));
}

#include "carcam.c"

/* the view is not in charge: nothing it did to him stays */
VPF static void vp_stop(void)
{
    vp_legs(PLAYER(), 0);
    vp_heft(PLAYER(), 1.0f);
}

/* The game aims a gun with no target level (CPed::AimGun passes pitch 0): give the player the view's pitch */
__attribute__((used)) void ots_arm(unsigned char *ped, float *pitch)
{
    if (OTS_VIEW && ped == PLAYER()) *pitch = -ots_pitch;     /* the game's pitch is positive downwards */
}

/* In place of the orbit camera (hooked before it).  Returns 1 when it has set the camera. */
__attribute__((used)) int ots_cam(unsigned char *c, const float *pivot)
{
    unsigned char *ped = ots_ped(c), *tgt;
    float *src = (float *)(c + 0x174), *front = (float *)(c + 0x168);
    float ts = F32A(0x373954), spd, sy, cy, sp, cp, h, k;
    float sx, sv, turn, tip, on = 0.0f, power, off_yaw = 0.0f, off_pitch = 0.0f;
    int walking;
    int i, aim, fire, type, kind, gun, ranged, facing;

    if (!ped || ots_boarding(ped)) { OTS_VIEW = 0; ots_strafe = 0; ots_zoom = 0.0f; ots_arm_off(); vp_stop(); return 0; }
    PED_ZOOM = 1.0f;                                 /* the only view on foot; a load leaves the game on another */
    vp_me = ped;
    if (!OTS_VIEW) {                                 /* just switched to this view: keep looking the way we were */
        ots_yaw = ots_atan2(pivot[1] - src[1], pivot[0] - src[0]);
        ots_pitch = 0.0f;
    }
    aim = ots_pad(effective(1));                     /* the FootAim and FootFire rows of the controller mapping */
    fire = ots_pad(effective(0));
    tgt = *(unsigned char *volatile *)(ped + 0x508);
    if (tgt) { vp_unlock(ped); tgt = 0; }            /* a lock-on has no place here */
    walking = ots_walk(0x94078) * ots_walk(0x94078) + ots_walk(0x940A0) * ots_walk(0x940A0) >= 30.0f * 30.0f;
    /* what is in his hands decides the crosshair: eWeaponFire 1 = bullets; not the two scoped rifles */
    type = *(volatile int *)(ped + 0x408 + 0x18 * *(volatile signed char *)(ped + 0x504));
    kind = type >= 0 && type < 37 ? *(volatile int *)(0x529628 + 0x64 * type) : 0;      /* 1 bullets, 2 thrown, 3 flame */
    gun = kind == 1 && type != 28 && type != 29;
    ranged = (kind >= 1 && kind <= 3) && type != 28 && type != 29 && type != 34;          /* not scopes, not the detonator */

    /* aiming a gun: closer, narrower, slower.  The game asks for its standard 70 again every frame. */
    k = 0.15f * ts;
    ots_zoom += ((aim && gun ? 1.0f : 0.0f) - ots_zoom) * (k > 1.0f ? 1.0f : k);
    if (ots_zoom > 0.002f && F32A((unsigned)c + 0xB4) == 70.0f) {
        h = U8(0x600F42) > 70 ? (float)U8(0x600F42) : 70.0f;                  /* the FOV setting */
        F32A((unsigned)c + 0xB4) = h - (h - OTS_AIM_FOV) * ots_zoom;
    }
    spd = U8(0x600F41) ? (float)U8(0x600F41) * 0.1f : 1.0f;              /* Camera Speed slider */
    spd *= aim && type == 31 ? OTS_FLAME : 1.0f - OTS_AIM_SLOW * ots_zoom;
    sx = ots_axis(0x947B4);
    sv = ots_axis(0x947E1);
    /* aim assist: only zoomed in with a gun.  The stick drags over a person, and while either stick is in use the
     * view leans towards him.  With both sticks still, the aim stays exactly where it is. */
    power = aim && gun ? (float)VP_ASSIST * 0.1f * ots_zoom : 0.0f;
    if (power > 0.0f) on = vp_target(ped, pivot, vp_min(*(volatile float *)(0x52962C + 0x64 * type), AST_RANGE), &off_yaw, &off_pitch);
    spd *= 1.0f - AST_DRAG * power * on;
    turn = -sx * 0.05f * ts * spd;
    tip = sv * 0.03f * ts * spd;
    ots_yaw += turn;
    ots_pitch += tip;
    if (on > 0.0f && (walking || sx != 0.0f || sv != 0.0f)) {
        ots_yaw += vp_pull(ots_wrap(off_yaw - turn), turn, AST_PULL * power, ts);
        ots_pitch += vp_pull(off_pitch - tip, tip, AST_PULL * power, ts);
    }
    ots_yaw = ots_wrap(ots_yaw);
    ots_pitch = ots_pitch > OTS_UP ? OTS_UP : ots_pitch < OTS_DOWN ? OTS_DOWN : ots_pitch;

    ots_sincos(ots_yaw, &sy, &cy);
    ots_sincos(ots_pitch, &sp, &cp);
    front[0] = cp * cy;
    front[1] = cp * sy;
    front[2] = sp;
    for (i = 0; i < 3; i++) src[i] = pivot[i] - front[i] * OTS_BACK;

    OTS_VIEW = gun ? 2 : 1;

    /* Tommy faces where you look while aiming or firing.  With a ranged weapon that holds on the move too, and
     * ots_group and ots_move have him strafe and backpedal; with fists and the like, only on the spot, or he
     * could not turn to run.  The game is also asked to aim his gun: the arm for a one-handed one, else his
     * body (CPed::AimGun sorts that out), and ots_arm gives it the view's pitch. */
    if (ranged) facing = !tgt && (aim || fire || *(volatile int *)(ped + 0x244) == PED_ATTACK);
    else facing = !tgt && (aim || (fire && ots_pad(0) > -30 && ots_pad(0) < 30 && ots_pad(1) > -30 && ots_pad(1) < 30));
    ots_strafe = facing && ranged;
    vp_legs(ped, ots_strafe && walking);
    vp_heft(ped, ots_strafe && walking ? vp_weight(type) * (aim ? OTS_FOCUS : 1.0f) : 1.0f);
    h = ots_wrap(ots_yaw - 0.5f * PI);
    if (facing) {
        F32A((unsigned)ped + 0x374) = h;             /* rotation now */
        F32A((unsigned)ped + 0x378) = h;             /* rotation wanted */
    }
    if (facing && ranged && kind != 2 && (aim || fire)) {
        ots_arm_on(ped, h);
        ots_armed = ped;
    } else if (ots_armed) {
        if (tgt) ots_armed = 0;                      /* a lock-on is the game's to aim and to drop */
        else ots_arm_off();
    }

    /* the orbit camera starts afresh when it takes over again: no old pitch offset, distance or heading hold */
    *(volatile unsigned *)0x600F00 = 0;
    *(volatile unsigned *)0x600FA0 = 0;
    return 1;
}

/* In place of CPlayerPed::ProcessAnimGroups: while strafing sideways or backwards, the game's strafe animation
 * groups (on the disc and loaded; the Xbox build never picks them).  Returns 0 to leave the choice to the game. */
__attribute__((used)) int ots_group(unsigned char *ped)
{
    float x, y, a;
    int type, g;

    if (!OTS_VIEW || !ots_strafe || ped != PLAYER()) return 0;
    x = ots_walk(0x94078);
    y = ots_walk(0x940A0);
    if (x * x + y * y < 30.0f * 30.0f) return 0;
    a = ots_atan2(-x, -y);                                        /* 0 ahead, positive to the left */
    if (a < 0.873f && a > -0.873f) return 0;                      /* within 50 degrees of ahead: run forwards */
    type = *(volatile int *)(ped + 0x408 + 0x18 * *(volatile signed char *)(ped + 0x504));
    g = type == 30 ? 55 : (type == 11 || type == 31 || type == 33) ? 58 : 52;          /* rocket, heavy, others */
    if (a < 2.269f && a > -2.269f) g += a > 0.0f ? 1 : 2;         /* back, left, right */
    if (*(volatile int *)(ped + 0x1F4) != g) {
        unsigned p = (unsigned)ped, f = 0xEF22B;                  /* CPed::ReApplyMoveAnims */
        *(volatile int *)(ped + 0x1F4) = g;
        __asm__ volatile("pushl %1\n call *%0" : "+a"(f), "+c"(p) : : "edx", "memory", "cc");
    }
    return 1;
}

__attribute__((used)) int ots_moving(void) { return OTS_VIEW && ots_strafe; }

/* The flamethrower burns level along his heading: tilt it (args: shooter, from, to; dir is the particles') */
__attribute__((used)) void ots_flame(unsigned *args, float *dir)
{
    const float *from = (const float *)(args + 1);
    float *to = (float *)(args + 4);
    unsigned char *shooter = (unsigned char *)args[0];
    float s, c, h;
    int i;

    if (!OTS_VIEW || shooter != PLAYER() || *(void *volatile *)(shooter + 0x508)) return;
    h = ots_sqrt(dir[0] * dir[0] + dir[1] * dir[1]);
    ots_sincos(ots_pitch, &s, &c);
    dir[0] *= c;
    dir[1] *= c;
    dir[2] = h * s;
    for (i = 0; i < 3; i++) to[i] = from[i] + dir[i];
}

/* A grenade, bottle or gas canister just created: add the view's pitch to the throw, same speed.
 * frame is CProjectileInfo::AddProjectile's: +8 thrower, +0xC weapon type, -0xC where the new object is kept. */
__attribute__((used)) void ots_throw(const unsigned char *frame)
{
    unsigned char *thrower = *(unsigned char *const *)(frame + 8);
    int type = *(const int *)(frame + 0xC);
    float *v = (float *)(**(unsigned char **const *)(frame - 0xC) + 0x70);
    float h, m, e, s, c;

    if (!OTS_VIEW || thrower != PLAYER() || type < 12 || type > 15) return;
    h = ots_sqrt(v[0] * v[0] + v[1] * v[1]);
    if (h < 1e-4f) return;                                        /* dropped, not thrown */
    m = ots_sqrt(h * h + v[2] * v[2]);
    e = ots_atan2(v[2], h) + ots_pitch;
    e = e > 1.35f ? 1.35f : e < -1.0f ? -1.0f : e;
    ots_sincos(e, &s, &c);
    v[0] *= m * c / h;
    v[1] *= m * c / h;
    v[2] = m * s;
}

/* A shot with no lock-on leaves level along Tommy's heading.  Turn it towards whatever is under the crosshair,
 * keeping its length and whatever spread the game gave it. */
__attribute__((used)) void ots_aim(unsigned char *shooter, const float *from, float *to)
{
    float d[3], f[3], a[3], dir[3], start[3], end[3], len, t, along, lat, up, rx, ry, k;
    const unsigned char *m = shooter;
    int i;

    if (!OTS_VIEW || shooter != PLAYER() || *(void *volatile *)(shooter + 0x508)) return;
    for (i = 0; i < 3; i++) d[i] = to[i] - from[i];
    f[0] = F32A((unsigned)m + 0x14); f[1] = F32A((unsigned)m + 0x18);
    len = ots_sqrt(f[0] * f[0] + f[1] * f[1]);
    if (len < 1e-3f) return;
    f[0] /= len; f[1] /= len;
    along = d[0] * f[0] + d[1] * f[1];
    lat = d[0] * f[1] - d[1] * f[0];
    up = d[2];

    /* what the middle of the screen is on: look from just past Tommy, so nothing behind him can be chosen */
    for (i = 0, t = 0.0f; i < 3; i++) t += (F32A((unsigned)m + 0x34 + 4 * i) - CAM_POS[i]) * CAM_FWD[i];
    t = (t > 0.0f ? t : 0.0f) + 0.4f;
    for (i = 0; i < 3; i++) {
        start[i] = CAM_POS[i] + CAM_FWD[i] * t;
        end[i] = start[i] + CAM_FWD[i] * OTS_REACH;
    }
    k = ots_trace(start, end, 1);
    for (i = 0, t = 0.0f; i < 3; i++) {
        a[i] = start[i] + CAM_FWD[i] * OTS_REACH * k;
        dir[i] = a[i] - from[i];
        t += dir[i] * CAM_FWD[i];
    }
    len = ots_sqrt(dir[0] * dir[0] + dir[1] * dir[1] + dir[2] * dir[2]);
    if (t < 0.3f || len < 1e-3f) for (i = 0; i < 3; i++) dir[i] = CAM_FWD[i];     /* muzzle already past it */
    else for (i = 0; i < 3; i++) dir[i] /= len;

    len = ots_sqrt(dir[0] * dir[0] + dir[1] * dir[1]);
    if (len < 1e-3f) return;
    rx = dir[1] / len; ry = -dir[0] / len;
    to[0] = from[0] + dir[0] * along + rx * lat + ry * dir[2] * up;
    to[1] = from[1] + dir[1] * along + ry * lat - rx * dir[2] * up;
    to[2] = from[2] + dir[2] * along + len * up;
}

__attribute__((used)) void ots_apply(float *cam)
{
    const unsigned char *c = (const unsigned char *)(0x43F554u + U8(0x43F446) * 0x1CCu);
    unsigned char *ped;
    float ts = F32A(0x373954), want, k, len;
    float pivot[3], shoulder[3], eye[3], to[3], from[3], fwd[3], right[3], reach;
    int i, n;

    ped = ots_ped((const unsigned char *)c);
    if (!ped) {                             /* off, another camera, a vehicle or a cutscene: leave the view alone */
        ots_blend = 0.0f; ots_back = OTS_BACK; ots_side = OTS_SIDE; ots_zoom = 0.0f;
        OTS_VIEW = 0;
        ots_arm_off();
        vp_stop();
        return;
    }
    want = F32A(0x43F530) == 1.0f && !ots_boarding(ped) ? 1.0f : 0.0f;    /* the closest White zoom, on foot */
    k = 0.2f * ts;
    ots_blend += (want - ots_blend) * (k > 1.0f ? 1.0f : k);
    if (want == 0.0f) { OTS_VIEW = 0; ots_zoom = 0.0f; ots_arm_off(); vp_stop(); }
    reach = OTS_BACK - OTS_AIM_BACK * ots_zoom;
    if (ots_blend < 0.005f) { ots_blend = 0.0f; return; }

    for (i = 0; i < 3; i++) fwd[i] = cam[4 + i];
    right[0] = fwd[1]; right[1] = -fwd[0]; right[2] = 0.0f;            /* forward x world up */
    len = ots_sqrt(right[0] * right[0] + right[1] * right[1]);
    if (len < 1e-3f) return;
    right[0] /= len; right[1] /= len;
    for (i = 0; i < 3; i++) pivot[i] = *(volatile float *)(ped + 0x34 + 4 * i);
    pivot[2] += OTS_HEAD;

    /* first out to the shoulder, so a wall on the right pulls the view back towards the head ... */
    for (i = 0; i < 3; i++) to[i] = pivot[i] + right[i] * (OTS_SIDE + OTS_PAD);
    want = ots_trace(pivot, to, 0) * (OTS_SIDE + OTS_PAD) - OTS_PAD;
    ots_ease(&ots_side, want > 0.0f ? want : 0.0f, ts);
    for (i = 0; i < 3; i++) shoulder[i] = pivot[i] + right[i] * ots_side;

    /* ... then back from the shoulder, with a probe as wide as the near plane: centre, left, right, above, below */
    for (i = 0; i < 3; i++) eye[i] = shoulder[i] - fwd[i] * reach;
    eye[2] += OTS_LIFT;
    want = 1.0f;
    for (n = 0; n < 5; n++) {
        for (i = 0; i < 3; i++) { from[i] = shoulder[i]; to[i] = eye[i]; }
        if (n == 1 || n == 2) for (i = 0; i < 2; i++) to[i] += right[i] * (n == 1 ? OTS_PAD : -OTS_PAD);
        if (n == 3 || n == 4) to[2] += n == 3 ? OTS_PAD : -OTS_PAD;
        k = ots_trace(from, to, 0);
        if (k < want) want = k;
    }
    want = want < 1.0f ? want * reach - OTS_PAD : reach;
    ots_ease(&ots_back, want > 0.15f ? want : 0.15f, ts);

    for (i = 0; i < 3; i++) eye[i] = shoulder[i] - fwd[i] * ots_back;
    eye[2] += OTS_LIFT * ots_back / OTS_BACK;
    want = ots_back < OTS_SQUEEZE ? (OTS_SQUEEZE - ots_back) * OTS_OVER : 0.0f;   /* squeezed: up and over him */
    if (want > 0.0f) {
        for (i = 0; i < 3; i++) to[i] = eye[i];
        to[2] += want + OTS_PAD;
        k = ots_trace(eye, to, 0) * (want + OTS_PAD) - OTS_PAD;                   /* but not into a ceiling */
        if (k > 0.0f) eye[2] += k < want ? k : want;
    }
    for (i = 0; i < 3; i++) cam[12 + i] += (eye[i] - cam[12 + i]) * ots_blend;
    ((void (*)(void *, float))0x1CFA30)(*(void *volatile *)0x3C70E8, OTS_NEAR);
}

__asm__(".text\n"
        ".globl ots_stub\n"
        "ots_stub:\n"
        "  pushfl\n  pushal\n  pushl %ebx\n  call ots_apply\n  addl $4,%esp\n"
        "  pushl %ebx\n  call vp_car_orbit\n  addl $4,%esp\n"      /* carcam.c */
        "  leal -0x50(%ebp),%eax\n  pushl %eax\n  pushl %ebx\n  movl $0x60600F,%eax\n  call *%eax\n  addl $8,%esp\n"  /* slow_dolly in cheats.c: the FOV on its way out */
        "  popal\n  popfl\n"
        "  pushl $0x81B51\n  ret\n"        /* on to CCamera::CalculateDerivedValues, arguments untouched */
        ".globl ots_cam_stub\n"             /* in place of the jump to the orbit camera: ebx cam, [ebp-0x1C] pivot */
        "ots_cam_stub:\n"
        "  pushfl\n  pushal\n"
        "  leal -0x1C(%ebp),%eax\n  pushl %eax\n  pushl %ebx\n  call ots_cam\n  addl $8,%esp\n"
        "  testl %eax,%eax\n  jz 1f\n"
        "  popal\n  popfl\n  pushl $0x730F9\n  ret\n"
        "1:\n  popal\n  popfl\n  pushl $0x5ECB00\n  ret\n"
        ".globl ots_arm_stub\n"             /* replaces: call 0xECA22 in CPed::AimGun (ebx ped; yaw, pitch on the stack) */
        "ots_arm_stub:\n"
        "  pushfl\n  pushal\n"
        "  leal 44(%esp),%eax\n  pushl %eax\n  pushl %ebx\n  call ots_arm\n  addl $8,%esp\n"
        "  popal\n  popfl\n  pushl $0xECA22\n  ret\n"
        ".globl ots_group_stub\n"          /* replaces: call 0xF108B (ecx = player ped) */
        "ots_group_stub:\n"
        "  pushfl\n  pushal\n  pushl %ecx\n  call ots_group\n  addl $4,%esp\n  testl %eax,%eax\n"
        "  popal\n  jnz 1f\n  popfl\n  pushl $0xF108B\n  ret\n"
        "1:\n  popfl\n  ret\n"
        ".globl ots_move_stub\n"           /* replaces: call 0x71612 (GetWeaponFirstPersonOn) in the movement code */
        "ots_move_stub:\n"
        "  pushal\n  call ots_moving\n  testl %eax,%eax\n  popal\n  jnz 1f\n  pushl $0x71612\n  ret\n"
        "1:\n  movb $1,%al\n  ret\n"
        ".globl ots_flame_stub\n"          /* replaces: call 0x169D3C in the flamethrower (stack: shooter, from, to) */
        "ots_flame_stub:\n"
        "  pushfl\n  pushal\n"
        "  leal -0xC(%ebp),%eax\n  pushl %eax\n  leal 44(%esp),%eax\n  pushl %eax\n  call ots_flame\n  addl $8,%esp\n"
        "  popal\n  popfl\n  pushl $0x169D3C\n  ret\n"
        ".globl ots_throw_stub\n"          /* replaces: mov esi,[ebp-0xC]; mov eax,[esi] just after the throw speed */
        "ots_throw_stub:\n"
        "  pushfl\n  pushal\n  pushl %ebp\n  call ots_throw\n  addl $4,%esp\n  popal\n  popfl\n"
        "  movl -0xC(%ebp),%esi\n  movl (%esi),%eax\n  ret\n"
        ".globl vp_lock_stub\n"           /* replaces: call 0xF116B, find someone to lock on to; ebx the player */
        "vp_lock_stub:\n"
        "  cmpb $0, 0x600F58\n  je 1f\n  cmpl vp_me, %ebx\n  jne 1f\n  ret $4\n"
        "1:\n  pushl $0xF116B\n  ret\n"
        ".globl vp_cycle_stub\n"          /* replaces: call 0x942DB, "change view pressed?" on foot (one argument) */
        "vp_cycle_stub:\n"
        "  cmpb $0, 0x600F4F\n  je 1f\n  testb $4, 0x600F40\n  je 1f\n  xorl %eax, %eax\n  ret $4\n"
        "1:\n  pushl $0x942DB\n  ret\n"
        /* The sprint fling.  A standing ped is kept on the ground by a line reaching 0.15 x the time step below his
         * feet: 0.25 m at 30 FPS but half that at 60, so he leaves the ground on kerbs and dips and is thrown by what
         * he touches in mid-air.  The reach never drops below the 30 FPS one. */
        ".globl vp_ground_stub\n"         /* replaces: mulss xmm6,[-0.15] (xmm6 the time step) */
        "vp_ground_stub:\n"
        "  mulss 0x2B3C70, %xmm6\n  minss 2f, %xmm6\n  ret\n"
        /* ... and the shove off what he touches, once a frame, scaled to the frame time above 30 FPS */
        ".globl vp_shove_stub\n"          /* replaces: movss xmm1,[4.0]; flags must be left alone */
        "vp_shove_stub:\n"
        "  movss 0x373954, %xmm1\n  mulss 3f, %xmm1\n  minss 4f, %xmm1\n  mulss 0x2B3834, %xmm1\n  ret\n"
        "2:\n  .long 0xBE800000\n"        /* -0.25 */
        "3:\n  .long 0x3F19999A\n"        /* 1 / 1.6667, the 30 FPS time step */
        "4:\n  .long 0x3F800000\n"
        ".globl ots_shot_stub\n"            /* replaces: call 0xAAB4D in the two bullet routines (edi from, ebx to) */
        "ots_shot_stub:\n"
        "  pushfl\n  pushal\n"
        "  pushl %ebx\n  pushl %edi\n  pushl 0x7C(%ebp)\n  call ots_aim\n  addl $12,%esp\n"
        "  popal\n  popfl\n  pushl $0xAAB4D\n  ret\n");
