/* Saves made with the other version's data (1.0 <-> 1.1).
 * The two main.scm files hold the same code; 1.1 adds 8 bytes of globals (so every
 * position in the main script moves by 8) and one building in the map (so later
 * buildings move up one slot). This rewrites the loaded script block in memory,
 * just before the game reads it. It goes by the data in use, not by the XBE. */
static int sv_model(const unsigned *pool, int i)
{
    if (i < 0 || i >= (int)pool[2] || (((const unsigned char *)pool[1])[i] & 0x80)) return -1;
    return *(const short *)(pool[0] + 0x64 * i + 0x5C);          /* CEntity model index */
}

static int sv_mob(int m) { return m == 4599 || m == 4601; }      /* the hidden rooms in the hotel */

static __attribute__((used)) void save_convert(unsigned char *buf)
{
    unsigned char *volatile vss = (unsigned char *)0x320AB0;     /* script space */
    unsigned *volatile *volatile vpool = (unsigned *volatile *)0x3CFCC4;   /* building pool */
    unsigned char *ss = vss, *g = buf + 12, *q, *tail, *r;
    unsigned saved = *(unsigned *)(buf + 8), cur = *(unsigned *)(ss + 3);
    unsigned obj, curmain, savedmain, start, n, j, s, sp, *e, *pool;
    int d, k, i, m;

    if (!((saved == 0x8620 && cur == 0x8628) || (saved == 0x8628 && cur == 0x8620))) return;
    d = (int)(cur - saved);
    q = g + saved;                                  /* size, on-a-mission, last passed, 25 swaps, 20 hidden */
    tail = q + 12 + 25 * 16 + 20 * 8;               /* 4 flags, main size, largest, counts, scripts */
    obj = *(unsigned *)(ss + cur + 3);
    if (obj >= 0x20000) return;
    start = *(unsigned *)(ss + obj + 3);            /* first instruction of the main script */
    curmain = *(unsigned *)(ss + obj + 8);
    savedmain = *(unsigned *)(tail + 4);
    n = *(unsigned *)(tail + 16);
    if ((int)(curmain - savedmain) != d || n > 128) return;

    for (j = 0; j < n; j++) {                       /* running scripts: position and return stack */
        r = tail + 20 + 0x88 * j;
        sp = *(unsigned short *)(r + 0x2C);
        if (sp > 6) sp = 6;
        for (s = 0; s <= sp; s++) {
            e = (unsigned *)(r + 0x10 + 4 * s);
            if (*e >= start - d && *e < savedmain) *e += d;
        }
    }

    *(unsigned *)(g + 3) = cur;                     /* the globals carry their own size: keep ours */
    for (j = cur; j < saved; j++) g[j] = ss[j];     /* and do not write past our globals */

    pool = *vpool;
    k = d > 0 ? 1 : -1;
    for (j = 0; j < 25; j++) {                      /* swapped buildings: type, slot, new, old */
        e = (unsigned *)(q + 12 + 16 * j);
        if (e[0] != 2) continue;
        i = (int)e[1] - 1;
        m = sv_model(pool, i);
        if (m == (int)e[2] || m == (int)e[3]) continue;
        m = sv_model(pool, i + k);
        if (m == (int)e[2] || m == (int)e[3]) e[1] += k;
    }
    for (j = 0; j < 20; j++) {                      /* hidden buildings: type, slot */
        e = (unsigned *)(q + 12 + 25 * 16 + 8 * j);
        if (e[0] != 2) continue;
        i = (int)e[1] - 1;
        if (!sv_mob(sv_model(pool, i)) && sv_mob(sv_model(pool, i + k))) e[1] += k;
    }
}

asm(".globl save_stub\n"       /* replaces: call 0x67066 (load scripts, eax = block) */
    "save_stub:\n"
    "  pushal\n  cld\n  push %eax\n  call save_convert\n  add $4,%esp\n  popal\n"
    "  push $0x67066\n  ret\n");
