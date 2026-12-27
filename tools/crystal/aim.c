/* First-person aim on the right stick, Modern camera only.  Included by controls.c.
 *
 * The game's three first-person aim cameras (sniper and laser sniper; rocket launcher; M4, Ruger, M60 and the
 * helicopter gun) each read the pad through the same two functions, across (0x94759) then up/down (0x9477D), and
 * square what they get.  aim_x and aim_y take their place.  In the Vanilla camera they pass straight through.
 *
 * aim_x does both axes and keeps the second for aim_y. */
#define AIM_SENS   U8(0x600FD0)          /* tens of percent, 3..27 */
#define AIM_SMOOTH U8(0x600FD1)          /* 0 (off) .. 10 */
#define AIM_ACCEL  U8(0x600FD2)          /* 0 (off) .. 10 */
#define TIMESTEP   (*(volatile float *)0x373954)        /* 1.0 = 20 ms */
#define MODERN     (U8(0x600F40) & 4)

#define AIM_DEAD   20.0f                 /* the orbit camera's dead zone, out of 127 */
#define AIM_FULL   0.95f                 /* this far over counts as "held fully" for acceleration */

typedef int (__attribute__((stdcall)) *PadRead)(const unsigned char *pad);

static float aim_vx, aim_vy, aim_ramp;
static int aim_up;                       /* the up/down answer, for aim_y */
static unsigned char aim_age = 255;      /* frames since an aim camera last asked (counted by ctl_pad_fix) */

static float aim_sqrt(float v) { __asm__("fsqrt" : "+t"(v)); return v; }

/* share of full turning speed -> the stick value the camera will square back into it */
static int aim_stick(float v)
{
    float a = v < 0.0f ? -v : v;
    int n = (int)(aim_sqrt(a) * 127.0f + 0.5f);
    return v < 0.0f ? -n : n;
}

__attribute__((used, stdcall)) int aim_x(const unsigned char *pad)
{
    float x, y, mag, t = 0.0f, tx = 0.0f, ty = 0.0f, ts, k, gain;

    if (!MODERN) return ((PadRead)0x94759)(pad);
    if (aim_age > 8) aim_vx = aim_vy = aim_ramp = 0.0f;                 /* a new aim: nothing carried over */
    aim_age = 0;

    x = (float)*(const volatile short *)(pad + 0x1C);                   /* right stick */
    y = (float)*(const volatile short *)(pad + 0x1E);
    mag = aim_sqrt(x * x + y * y);
    if (mag > AIM_DEAD) {                                               /* round dead zone, then squared */
        t = (mag - AIM_DEAD) / (127.0f - AIM_DEAD);
        if (t > 1.0f) t = 1.0f;
        tx = x / mag * t * t;
        ty = y / mag * t * t;
    }

    ts = TIMESTEP;
    k = 1.0f;
    if (AIM_SMOOTH) {
        k = ts / (ts + (float)AIM_SMOOTH * 0.75f);                      /* each step = 15 ms more lag */
        if (tx * tx + ty * ty < aim_vx * aim_vx + aim_vy * aim_vy) k = k < 0.5f ? k * 2.0f : 1.0f;  /* stops sooner */
    }
    aim_vx += (tx - aim_vx) * k;
    aim_vy += (ty - aim_vy) * k;

    if (t > AIM_FULL) aim_ramp += ts / 30.0f;                           /* 0.6 s to wind up */
    else aim_ramp -= ts / 5.0f;                                         /* 0.1 s to let go */
    if (aim_ramp > 1.0f) aim_ramp = 1.0f;
    if (aim_ramp < 0.0f) aim_ramp = 0.0f;

    gain = (float)AIM_SENS / 10.0f * (1.0f + aim_ramp * (float)AIM_ACCEL / 10.0f);   /* 10 = up to twice as fast */
    aim_up = aim_stick(aim_vy * gain);
    if (((const volatile unsigned char *(*)(void))0x183702)()[0x88]) aim_up = -aim_up;   /* the game's invert option */
    return aim_stick(aim_vx * gain);
}

__attribute__((used, stdcall)) int aim_y(const unsigned char *pad)
{
    if (!MODERN) return ((PadRead)0x9477D)(pad);
    return aim_up;
}

/* Sniper zoom.  Aiming holds the right thumb on the stick and the forefinger on the trigger, so in Modern the left
 * stick zooms, forward in and back out, and the zoom buttons (A and X) do nothing.  Vanilla is the game's own.  Both
 * stubs stand in for the game's "is this zoom button down" reads: edi = the pad, answer in al.  Forward reads negative. */
#define AIM_PUSH "64"                    /* half way, out of 127 */
#define ZOOM_STUB(name, read, cmp, set)                                                                            \
    __asm__(".text\n.globl " name "\n" name ":\n"                                                                  \
            "  testb $4,0x600F40\n  jnz 1f\n  mov $" read ",%eax\n  jmp *%eax\n"              /* Vanilla */       \
            "1: xor %eax,%eax\n  cmpw $0,0x7c(%edi)\n  jne 2f\n"                                                  \
            "  cmpw $" cmp ",0x1a(%edi)\n  " set " %al\n"                                                         \
            "2: ret\n");
ZOOM_STUB("aim_in_stub", "0x946FD", "-" AIM_PUSH, "setle")
ZOOM_STUB("aim_out_stub", "0x9472B", AIM_PUSH, "setge")
