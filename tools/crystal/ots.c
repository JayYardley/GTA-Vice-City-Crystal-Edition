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
 * The crosshair is drawn by hud.c.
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

static float ots_blend, ots_back = OTS_BACK, ots_side = OTS_SIDE;
static float ots_yaw, ots_pitch, ots_zoom;
static unsigned char *ots_armed;         /* ped whose gun arm we asked the game to aim */
static unsigned char ots_strafe;         /* he is facing where the view looks, whichever way the stick goes */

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
    int i, aim, fire, type, kind, gun, ranged, facing;

    if (!ped || ots_boarding(ped) || F32A(0x43F530) != 1.0f) { OTS_VIEW = 0; ots_strafe = 0; ots_zoom = 0.0f; ots_arm_off(); return 0; }
    if (!OTS_VIEW) {                                 /* just switched to this view: keep looking the way we were */
        ots_yaw = ots_atan2(pivot[1] - src[1], pivot[0] - src[0]);
        ots_pitch = 0.0f;
    }
    aim = ots_pad(effective(1));                     /* the FootAim and FootFire rows of the controller mapping */
    fire = ots_pad(effective(0));
    tgt = *(unsigned char *volatile *)(ped + 0x508);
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
    if (aim && tgt) {                                /* locked on: bring the crosshair to the target */
        float dx = F32A((unsigned)tgt + 0x34) - CAM_POS[0], dy = F32A((unsigned)tgt + 0x38) - CAM_POS[1];
        float dz = F32A((unsigned)tgt + 0x3C) + 0.2f - CAM_POS[2];
        k = 0.2f * ts;
        if (k > 1.0f) k = 1.0f;
        ots_yaw += ots_wrap(ots_atan2(dy, dx) - ots_yaw) * k;
        ots_pitch += (ots_atan2(dz, ots_sqrt(dx * dx + dy * dy)) - ots_pitch) * k;
    } else {
        spd = U8(0x600F41) ? (float)U8(0x600F41) * 0.1f : 1.0f;          /* Camera Speed slider */
        spd *= 1.0f - OTS_AIM_SLOW * ots_zoom;
        ots_yaw -= ots_axis(0x947B4) * 0.05f * ts * spd;
        ots_pitch += ots_axis(0x947E1) * 0.03f * ts * spd;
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
        return;
    }
    want = F32A(0x43F530) == 1.0f && !ots_boarding(ped) ? 1.0f : 0.0f;    /* the closest White zoom, on foot */
    k = 0.2f * ts;
    ots_blend += (want - ots_blend) * (k > 1.0f ? 1.0f : k);
    if (want == 0.0f) { OTS_VIEW = 0; ots_zoom = 0.0f; ots_arm_off(); }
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
        ".globl ots_shot_stub\n"            /* replaces: call 0xAAB4D in the two bullet routines (edi from, ebx to) */
        "ots_shot_stub:\n"
        "  pushfl\n  pushal\n"
        "  pushl %ebx\n  pushl %edi\n  pushl 0x7C(%ebp)\n  call ots_aim\n  addl $12,%esp\n"
        "  popal\n  popfl\n  pushl $0xAAB4D\n  ret\n");
