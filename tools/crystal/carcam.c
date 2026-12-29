/* The car camera in Modern mode.  Included by ots.c.
 *
 * As shipped, the right stick snaps the view left, right or behind.  Here it swings the view round the vehicle instead,
 * and tilts it.  The game's own car camera carries on underneath and its finished picture is turned about the car, so
 * with the stick untouched it is exactly the game's.  Left alone on the move, the view swings back behind: after a
 * second when crawling, after half a second and twice as briskly at speed.
 *   vp_car_orbit      turns the finished camera (ots_stub).
 *   vp_car_look_*     the camera's "looking behind / left / right?" questions answer no.
 *   vp_car_gun        the drive-by fires from the side the view looks out of (cars; vp_bike_gun for bikes).
 *   vp_car_aim        and its bullets go the way the view looks, not square out of the window.
 * Where those bullets land is left for hud.c, which draws a dot there: only while you fire, fading out after.
 * Driving controls are not touched.  Camera records: mode +0xC (3 behind the car, 18 on a string, 22 boat).
 */
#define CAR_LIFT       0.8f     /* the point the view turns about, above the car's centre */
#define CAR_WAIT_SLOW  50.0f    /* game ticks without the stick before it swings back, crawling: 1 second ... */
#define CAR_WAIT_FAST  25.0f    /* ... and at speed: half a second */
#define CAR_BACK_SLOW  0.05f    /* share of the way back it goes each tick, crawling */
#define CAR_BACK_FAST  0.10f
#define CAR_MOVING     0.05f    /* metres a tick: standing still, the view stays where you put it */
#define CAR_SPEEDING   0.40f    /* metres a tick (72 km/h) and over counts as at speed */
#define CAR_SIDE_FROM  0.35f    /* looking more than 20 and less than 160 degrees off the nose is out of a side */
#define CAR_SIDE_TO    2.793f
#define CAR_DOT_REACH  25.0f    /* the dot's distance when there is nothing nearer in the way */
#define CAR_DOT_STAYS  50.0f    /* game ticks the dot outlasts the trigger: 1 second ... */
#define CAR_DOT_FADE   15.0f    /* ... fading over the last of it */
#define CAR_FIRE_ROW   19       /* Drive-by / fire in the controller mapping */
#define DOT_X          (*(volatile float *)0x670F10)    /* for hud.c, as shares of half the screen from the middle */
#define DOT_Y          (*(volatile float *)0x670F14)    /* (right and up positive) */
#define DOT_A          U8(0x670F18)                     /* how solid, 0 = none */

int vp_car_side;                /* 0 = neither, 1 = out of the left, 2 = out of the right */
static float vp_car_yaw, vp_car_tilt, vp_car_idle, vp_car_last[2], vp_car_view, vp_car_mark;

/* 1 while you sit in a vehicle and its camera is the orbit's */
VPF int __attribute__((used)) vp_car_free(void)
{
    const unsigned char *ped, *c = (const unsigned char *)(0x43F554u + U8(0x43F446) * 0x1CCu);
    int mode = *(const volatile short *)(c + 0xC);
    if (!(U8(0x600F40) & 4) || U8(0x43F43D) || (mode != 3 && mode != 18 && mode != 22)) return 0;
    ped = PLAYER();
    return ped && ped[0x3AC] && *(unsigned char *const volatile *)(ped + 0x3A8);
}

/* turn v about the unit axis a by the angle whose sine and cosine are s and c */
VPF static void vp_turn(float *v, const float *a, float s, float c)
{
    float x = a[1] * v[2] - a[2] * v[1], y = a[2] * v[0] - a[0] * v[2], z = a[0] * v[1] - a[1] * v[0];
    float along = (a[0] * v[0] + a[1] * v[1] + a[2] * v[2]) * (1.0f - c);
    v[0] = v[0] * c + x * s + a[0] * along;
    v[1] = v[1] * c + y * s + a[1] * along;
    v[2] = v[2] * c + z * s + a[2] * along;
}

/* CWorld::ProcessLineOfSight against buildings only: the fraction of from..to before a wall */
VPF static float vp_wall(const float *from, const float *to)
{
    float col[24], num = 0.0f, den = 0.0f;
    void *ent = 0;
    void *pe = &ent, *pc = col;
    unsigned r;
    int i;
    __asm__ volatile("pushl $1\n pushl $1\n pushl $0\n pushl $0\n pushl $0\n pushl $0\n pushl $1\n"
                     "pushl %[ent]\n pushl %[col]\n movl $0xAAB4D,%%eax\n call *%%eax\n addl $36,%%esp"
                     : "=a"(r), "+D"(from), "+b"(to), [ent] "+S"(pe), [col] "+d"(pc) : : "ecx", "memory", "cc");
    if (!(r & 0xFF)) return 1.0f;
    for (i = 0; i < 3; i++) {
        float d = to[i] - from[i];
        num += (col[i] - from[i]) * d;
        den += d * d;
    }
    return den > 1e-6f ? vp_max(vp_min(num / den, 1.0f), 0.0f) : 0.0f;
}

VPF static float vp_nose(const unsigned char *veh)
{
    return ots_atan2(*(const volatile float *)(veh + 0x18), *(const volatile float *)(veh + 0x14));
}

/* turn a direction that leaves square out of the side to the way the view looks, about the car's own up so that it
 * stays level with the road the car is on */
VPF static void vp_swing(const unsigned char *veh, float *d)
{
    float up[3], s, c, nose = vp_nose(veh) + (vp_car_side == 1 ? 0.5f * PI : -0.5f * PI);    /* where the game points it */
    int i;
    for (i = 0; i < 3; i++) up[i] = *(const volatile float *)(veh + 0x24 + 4 * i);
    ots_sincos(ots_wrap(vp_car_view - nose), &s, &c);
    vp_turn(d, up, s, c);
}

/* A drive-by bullet about to be traced, from the window at `from` to `to`, square out of the side.  Turn it to the
 * way the view looks, keeping its reach and the spread the game gave it. */
VPF void __attribute__((used)) vp_car_aim(const unsigned char *veh, const float *from, float *to)
{
    float d[3];
    int i;
    if (!vp_car_side || veh != *(unsigned char *const volatile *)(PLAYER() + 0x3A8)) return;
    for (i = 0; i < 3; i++) d[i] = to[i] - from[i];
    vp_swing(veh, d);
    for (i = 0; i < 3; i++) to[i] = from[i] + d[i];
}

/* where the drive-by is pointing on the screen, for the dot: none unless just firing, out of a side, with an SMG */
VPF static void vp_dot(const float *m)
{
    const unsigned char *ped, *veh, *mi, *col;
    float from[3], to[3], d[3], r[3], local[3], k, z, t, s, c, x, y;
    int i, type;

    DOT_A = 0;
    if (!(vp_car_mark > 0.0f) || !vp_car_side) return;
    ped = PLAYER();
    type = *(const volatile int *)(ped + 0x408 + 0x18 * *(const volatile signed char *)(ped + 0x504));
    if (type < 22 || type > 25) return;
    veh = *(unsigned char *const volatile *)(ped + 0x3A8);
    {
        unsigned models = 0x381AF8u;          /* kept as an address in the code, so the 1.1 port can move it */
        __asm__("" : "+r"(models));
        mi = *(const unsigned char *const volatile *)(models + 4u * *(const volatile unsigned short *)(veh + 0x5C));
    }
    col = mi ? *(const unsigned char *const volatile *)(mi + 0x1C) : 0;
    if (!col) return;
    /* the window the game fires from: just outside the body, by the front seat (a boat keeps it elsewhere) */
    i = *(const volatile int *)(mi + 0x3C) == 1 ? 0x50 : 0x68;
    local[0] = *(const volatile float *)(col + 0x1C) + 0.2f;
    if (vp_car_side == 1) local[0] = -local[0];
    local[1] = *(const volatile float *)(mi + i + 4);
    local[2] = *(const volatile float *)(mi + i + 8) + 0.5f;
    for (i = 0; i < 3; i++) {
        from[i] = *(const volatile float *)(veh + 0x34 + 4 * i) + *(const volatile float *)(veh + 0x4 + 4 * i) * local[0]
                + *(const volatile float *)(veh + 0x14 + 4 * i) * local[1]
                + *(const volatile float *)(veh + 0x24 + 4 * i) * local[2];
        d[i] = *(const volatile float *)(veh + 0x4 + 4 * i) * (vp_car_side == 1 ? -CAR_DOT_REACH : CAR_DOT_REACH);
    }
    vp_swing(veh, d);
    for (i = 0; i < 3; i++) to[i] = from[i] + d[i];
    k = ots_trace(from, to, 1);
    for (i = 0; i < 3; i++) d[i] = from[i] + d[i] * k - m[12 + i];             /* from the eye to the spot */
    r[0] = m[5] * m[10] - m[6] * m[9]; r[1] = m[6] * m[8] - m[4] * m[10]; r[2] = m[4] * m[9] - m[5] * m[8];
    z = d[0] * m[4] + d[1] * m[5] + d[2] * m[6];
    if (z < 0.5f) return;
    ots_sincos(F32A(0x43F554u + U8(0x43F446) * 0x1CCu + 0xB4) * 0.00872664626f, &s, &c);
    t = s / c;
    x = (d[0] * r[0] + d[1] * r[1] + d[2] * r[2]) / (z * t);
    y = (d[0] * m[8] + d[1] * m[9] + d[2] * m[10]) * (U8(0x3CFC61) ? 16.0f / 9.0f : 4.0f / 3.0f) / (z * t);
    if (!(vp_abs(x) < 1.0f && vp_abs(y) < 1.0f)) return;
    DOT_X = x;
    DOT_Y = y;
    DOT_A = (unsigned char)(255.0f * vp_min(vp_car_mark / CAR_DOT_FADE, 1.0f));
}

/* m: TheCamera's finished matrix (right, forward +0x10, up +0x20, position +0x30) */
VPF void __attribute__((used)) vp_car_orbit(float *m)
{
    const unsigned char *veh;
    float ts = F32A(0x373954), spd, sx = 0.0f, sv = 0.0f, pivot[3], v[3], eye[3], basis[3][3], axis[3];
    float s, c, h, e, to, d, len, k, moved, quick;
    int i, j, firing;

    vp_car_side = 0;
    DOT_A = 0;
    if (!vp_car_free()) { vp_car_yaw = vp_car_tilt = vp_car_mark = 0.0f; vp_car_idle = CAR_WAIT_SLOW; return; }
    vp_car_mark = vp_max(vp_car_mark - ts, 0.0f);
    veh = *(unsigned char *const volatile *)(PLAYER() + 0x3A8);
    for (i = 0; i < 3; i++) pivot[i] = *(const volatile float *)(veh + 0x34 + 4 * i);
    k = pivot[0] - vp_car_last[0]; d = pivot[1] - vp_car_last[1];
    moved = ots_sqrt(k * k + d * d);
    vp_car_last[0] = pivot[0]; vp_car_last[1] = pivot[1];
    pivot[2] += CAR_LIFT;

    spd = U8(0x600F41) ? (float)U8(0x600F41) * 0.1f : 1.0f;
    if (!*(volatile unsigned short *)(0x441058 + 0x7C)) {     /* the player has the controls: the right stick */
        sx = vp_stick(PADNEW[2]);
        sv = vp_stick(PADNEW[3]);
    }
    firing = PADNEW[effective(CAR_FIRE_ROW)] != 0;
    if (sx != 0.0f || sv != 0.0f) {
        vp_car_yaw = ots_wrap(vp_car_yaw - sx * 0.05f * ts * spd);
        vp_car_tilt = vp_max(vp_min(vp_car_tilt + sv * 0.03f * ts * spd, 0.45f), -1.0f);
        vp_car_idle = 0.0f;
    } else {
        vp_car_idle = firing ? 0.0f : vp_car_idle + ts;                  /* the wait starts again after a burst */
        quick = ts > 0.0f ? vp_max(vp_min((moved / ts - CAR_MOVING) / (CAR_SPEEDING - CAR_MOVING), 1.0f), 0.0f) : 0.0f;
        if (vp_car_idle > CAR_WAIT_SLOW + (CAR_WAIT_FAST - CAR_WAIT_SLOW) * quick && moved > CAR_MOVING * ts) {
            k = vp_min((CAR_BACK_SLOW + (CAR_BACK_FAST - CAR_BACK_SLOW) * quick) * ts, 1.0f);
            vp_car_yaw -= vp_car_yaw * k;
            vp_car_tilt -= vp_car_tilt * k;
        }
    }
    if (vp_abs(vp_car_yaw) < 0.003f && vp_abs(vp_car_tilt) < 0.003f) { vp_car_yaw = vp_car_tilt = 0.0f; return; }

    for (i = 0; i < 3; i++) {
        v[i] = m[12 + i] - pivot[i];
        for (j = 0; j < 3; j++) basis[j][i] = m[4 * j + i];
    }
    axis[0] = axis[1] = 0.0f; axis[2] = 1.0f;                       /* round the car */
    ots_sincos(vp_car_yaw, &s, &c);
    vp_turn(v, axis, s, c);
    for (j = 0; j < 3; j++) vp_turn(basis[j], axis, s, c);
    h = ots_sqrt(v[0] * v[0] + v[1] * v[1]);
    if (h > 0.01f) {                                                /* then up or down: looking up lowers the eye */
        axis[0] = v[1] / h; axis[1] = -v[0] / h; axis[2] = 0.0f;
        e = ots_atan2(v[2], h);
        to = vp_max(vp_min(e - vp_car_tilt, vp_max(e, 1.1f)), vp_min(e, -0.05f));
        ots_sincos(to - e, &s, &c);
        vp_turn(v, axis, s, c);
        for (j = 0; j < 3; j++) vp_turn(basis[j], axis, s, c);
    }
    for (i = 0; i < 3; i++) eye[i] = pivot[i] + v[i];
    len = ots_sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
    if (len > 0.01f && (k = vp_wall(pivot, eye)) < 1.0f) {                                             /* a wall */
        k = vp_max(k * len - 0.3f, 0.5f) / len;
        if (k < 1.0f) for (i = 0; i < 3; i++) eye[i] = pivot[i] + v[i] * k;
    }
    for (i = 0; i < 3; i++) {
        m[12 + i] = eye[i];
        for (j = 0; j < 3; j++) m[4 * j + i] = basis[j][i];
    }

    if (vp_abs(vp_car_yaw) > 0.3f) {                                /* turned on purpose: which side of the car? */
        vp_car_view = ots_atan2(basis[1][1], basis[1][0]);
        d = ots_wrap(vp_car_view - vp_nose(veh));
        if (vp_abs(d) > CAR_SIDE_FROM && vp_abs(d) < CAR_SIDE_TO) vp_car_side = d > 0.0f ? 1 : 2;
        if (vp_car_side && firing) vp_car_mark = CAR_DOT_STAYS;
        vp_dot(m);
    }
}

__asm__(
    ".text\n"
    ".globl vp_look_b_stub\n"            /* replaces: call 0x1548B1, "looking behind?"; answer in al */
    "vp_look_b_stub:\n"
    "  pushal\n  cld\n  call vp_car_free\n  testl %eax, %eax\n  popal\n  jz 1f\n  xorl %eax, %eax\n  ret\n"
    "1:\n  pushl $0x1548B1\n  ret\n"
    ".globl vp_look_l_stub\n"            /* replaces: call 0x15496D, "looking left?" (ax) */
    "vp_look_l_stub:\n"
    "  pushal\n  cld\n  call vp_car_free\n  testl %eax, %eax\n  popal\n  jz 1f\n  xorl %eax, %eax\n  ret\n"
    "1:\n  pushl $0x15496D\n  ret\n"
    ".globl vp_look_r_stub\n"            /* replaces: call 0x1549BB, "looking right?" (ax) */
    "vp_look_r_stub:\n"
    "  pushal\n  cld\n  call vp_car_free\n  testl %eax, %eax\n  popal\n  jz 1f\n  xorl %eax, %eax\n  ret\n"
    "1:\n  pushl $0x1549BB\n  ret\n"
    ".globl vp_car_gun_stub\n"           /* replaces: mov eax,[edi+0x3A8] in the car drive-by; [ebp-0xC] left, [ebp-1] right */
    "vp_car_gun_stub:\n"
    "  cmpl $1, vp_car_side\n  jne 1f\n  movb $1, -0xC(%ebp)\n"
    "1:\n  cmpl $2, vp_car_side\n  jne 2f\n  movb $1, -1(%ebp)\n"
    "2:\n  movl 0x3A8(%edi), %eax\n  ret\n"
    ".globl vp_bike_gun_stub\n"          /* replaces: cmp byte [ebp-5],0; jne 0x17242C in the bike drive-by; [ebp-5] left */
    "vp_bike_gun_stub:\n"
    "  cmpl $1, vp_car_side\n  jne 1f\n  movb $1, -5(%ebp)\n"
    "1:\n  cmpl $2, vp_car_side\n  jne 2f\n  movb $1, -1(%ebp)\n"
    "2:\n  cmpb $0, -5(%ebp)\n  je 3f\n  movl $0x17242C, (%esp)\n"
    "3:\n  ret\n"
    ".globl vp_car_aim_stub\n"           /* replaces: call 0x17161B, drive-by auto-aim; ebx from; player, car, to on stack */
    "vp_car_aim_stub:\n"
    "  pushfl\n  pushal\n  cld\n  pushl 48(%esp)\n  pushl %ebx\n  pushl 52(%esp)\n  call vp_car_aim\n  addl $12, %esp\n"
    "  popal\n  popfl\n  pushl $0x17161B\n  ret\n"
);
