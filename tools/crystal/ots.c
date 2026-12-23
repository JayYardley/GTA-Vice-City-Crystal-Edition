/* Over-the-shoulder camera, step 1: where the view is drawn from, and keeping it out of walls.
 *
 * The offset is applied where the game has finished with its camera and is about to hand it to the renderer
 * (CCamera::Process, call at 0x81721), so the follow camera's own state never sees it and nothing can drift.
 * Only the position moves: the view direction, and with it movement and shooting, stay the game's.
 *
 * Included by controls.c.
 */
#define F32A(a)   (*(volatile float *)(a))
#define OTS_ON    U8(0x600F4F)

#define OTS_BACK   2.2f        /* metres behind the pivot */
#define OTS_SIDE   0.55f       /* to the right */
#define OTS_HEAD   0.55f       /* pivot above the ped's centre */
#define OTS_LIFT   0.10f       /* camera above the pivot's line */
#define OTS_PAD    0.20f       /* clearance kept from walls, and the width of the collision probe */
#define OTS_NEAR   0.25f       /* near clip while the view is this close */

static float ots_blend, ots_back = OTS_BACK, ots_side = OTS_SIDE;

/* CWorld::ProcessLineOfSight: buildings, vehicles, objects and dummies; see-through and camera-ignored surfaces pass.
 * Returns the fraction of from->to that is clear. */
static float ots_clear(const float *from, const float *to)
{
    float col[24];
    void *ent = 0;
    void *pe = &ent, *pc = col;
    unsigned r;
    __asm__ volatile("pushl $0\n pushl $1\n pushl $1\n pushl $1\n pushl $1\n pushl $0\n pushl $1\n pushl $1\n"
                     "pushl %[ent]\n pushl %[col]\n movl $0xAAB4D,%%eax\n call *%%eax\n addl $40,%%esp"
                     : "=a"(r), "+D"(from), "+b"(to), [ent] "+S"(pe), [col] "+d"(pc)
                     :
                     : "ecx", "memory", "cc");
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

__attribute__((used)) void ots_apply(float *cam)
{
    volatile unsigned char *c = (volatile unsigned char *)(0x43F554u + U8(0x43F446) * 0x1CCu);
    unsigned char *ped = 0;
    float ts = F32A(0x373954), want, k, len;
    float pivot[3], shoulder[3], eye[3], to[3], from[3], fwd[3], right[3];
    int i, n;

    if (OTS_ON && (U8(0x600F40) & 4) && *(volatile unsigned short *)(c + 0xC) == 4 && !U8(0x43F43D)) {
        ped = *(unsigned char *volatile *)(c + 0x1B0);
        if (ped && ped != ((unsigned char *(*)(void))0xB140F)()) ped = 0;
    }
    if (!ped) {                             /* off, another camera, a vehicle or a cutscene: leave the view alone */
        ots_blend = 0.0f; ots_back = OTS_BACK; ots_side = OTS_SIDE;
        return;
    }
    want = F32A(0x43F530) == 1.0f ? 1.0f : 0.0f;       /* the closest of the White button's three zooms */
    k = 0.2f * ts;
    ots_blend += (want - ots_blend) * (k > 1.0f ? 1.0f : k);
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
    want = ots_clear(pivot, to) * (OTS_SIDE + OTS_PAD) - OTS_PAD;
    ots_ease(&ots_side, want > 0.0f ? want : 0.0f, ts);
    for (i = 0; i < 3; i++) shoulder[i] = pivot[i] + right[i] * ots_side;

    /* ... then back from the shoulder, with a probe as wide as the near plane: centre, left, right, above, below */
    for (i = 0; i < 3; i++) eye[i] = shoulder[i] - fwd[i] * OTS_BACK;
    eye[2] += OTS_LIFT;
    want = 1.0f;
    for (n = 0; n < 5; n++) {
        for (i = 0; i < 3; i++) { from[i] = shoulder[i]; to[i] = eye[i]; }
        if (n == 1 || n == 2) for (i = 0; i < 2; i++) to[i] += right[i] * (n == 1 ? OTS_PAD : -OTS_PAD);
        if (n == 3 || n == 4) to[2] += n == 3 ? OTS_PAD : -OTS_PAD;
        k = ots_clear(from, to);
        if (k < want) want = k;
    }
    want = want < 1.0f ? want * OTS_BACK - OTS_PAD : OTS_BACK;
    ots_ease(&ots_back, want > 0.15f ? want : 0.15f, ts);

    for (i = 0; i < 3; i++) {
        float p = shoulder[i] - fwd[i] * ots_back + (i == 2 ? OTS_LIFT * ots_back / OTS_BACK : 0.0f);
        cam[12 + i] += (p - cam[12 + i]) * ots_blend;
    }
    ((void (*)(void *, float))0x1CFA30)(*(void *volatile *)0x3C70E8, OTS_NEAR);
}

__asm__(".text\n"
        ".globl ots_stub\n"
        "ots_stub:\n"
        "  pushfl\n  pushal\n  pushl %ebx\n  call ots_apply\n  addl $4,%esp\n  popal\n  popfl\n"
        "  pushl $0x81B51\n  ret\n");       /* on to CCamera::CalculateDerivedValues, arguments untouched */
