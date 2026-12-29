/* Two save lists, each kept exactly as its own stock game keeps it.
 *
 *   "1.0 saves"  UDATA\5454000f  1.0 layout, signed with 1.0's key   (U:, the game's own folder)
 *   "1.1 saves"  UDATA\54540073  1.1 layout, signed with 1.1's key   (V:\54540073, linked here)
 *
 * The game reaches every save folder through the one root string at 0x2C58F8, and signs through the XDK's
 * title-signature call, which also signs for an alternate title named in the certificate.  So a list is
 * just a root and a title.  What is in memory belongs to the data on the disc; a block is converted to that
 * on loading, and to the list's layout on saving.  The two main.scm files hold the same code; 1.1 adds
 * 8 bytes of globals (so positions in the main script move by 8) and one building in the map (so later
 * buildings move up one slot). */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;

#define U8(a)  (*(volatile u8 *)(a))
#define U16(a) (*(volatile u16 *)(a))
#define U32(a) (*(volatile u32 *)(a))
#define I32(a) (*(volatile s32 *)(a))
#define F32(a) (*(volatile float *)(a))
#define GAME(a) __extension__({ u32 g_; __asm__("movl $" #a ",%0" : "=r"(g_)); g_; })

#define ROOT_PTR   U32(0x2C58F8)            /* "U:\" */
#define SS         GAME(0x320AB0)           /* script space */
#define BPOOL      U32(0x3CFCC4)
#define SLOT_STATE ((volatile u32 *)GAME(0x3C6E38))     /* 0 in use, 1 empty, 2 damaged */
#define SLOT_TIME  ((volatile u16 (*)[8])GAME(0x3C6F60))
#define SIZE10 0x8620
#define SIZE11 0x8628
#define ID10   0x5454000F
#define ID11   0x54540073

/* ------------------------------------------------------------------------------------------------ calls */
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
static u32 call(u32 fn, u32 eax, u32 ecx, const u32 *args, int n)
{
    struct regs r = { eax, ecx, 0, 0, 0 };
    return gcall(fn, &r, args, n);
}

/* ------------------------------------------------------------------------------------------------ state */
static u8 view;                             /* the list on screen and written to: 0 = 1.0, 1 = 1.1 */
static u8 game_list;                        /* where the running game came from */
static u8 linked;
static u8 loaded_list;                      /* whose map numbering the save being loaded uses */
static u32 stock_root;
static u32 extra[2];                        /* 1.1's two added globals, kept while 1.0 data runs */

static const char ROOT11[] = "V:\\54540073\\";
static const char FOLDER11[] = "V:\\54540073";

static int data_list(void) { return U32(SS + 3) == SIZE11; }      /* the running data's layout */

/* PAL and JPN ports set this to 1 + the list of the disc's own title folder (0 in the USA builds).  Their data
 * can't be checked from here, so saves in that folder keep whatever layout the running data writes. */
__attribute__((used, section(".data"))) volatile u8 home_list = 0;
static int own_list(void) { return home_list ? home_list - 1 : data_list(); }
static int out_layout(void) { return home_list && view == home_list - 1 ? data_list() : view; }

struct astr { volatile u16 len, max; const char *p; };     /* written apart: merged, they look like a game address */
static void link_udata(void)
{
    static const char name[] = "\\??\\V:", dev[] = "\\Device\\Harddisk0\\Partition1\\UDATA";
    struct astr a, b;
    u32 args[2];
    if (linked) return;
    linked = 1;
    a.len = sizeof name - 1; a.max = sizeof name; a.p = name;
    b.len = sizeof dev - 1;  b.max = sizeof dev;  b.p = dev;
    args[0] = (u32)&a; args[1] = (u32)&b;
    call(U32(0x28E0A4), 0, 0, args, 2);                        /* IoCreateSymbolicLink */
}

static int pack_active(void)     /* Mod Hub has pointed saves at a pack's own folder: longer than "U:\\" */
{
    u32 r = ROOT_PTR == (u32)ROOT11 ? stock_root : ROOT_PTR;
    return ((const char *)r)[3] != 0;
}

/* A pack keeps one list, in its own folder, in its data's own layout. */
static void set_view(int list)
{
    if (pack_active()) list = 0;
    view = (u8)list;
    if (list) {
        link_udata();
        if (ROOT_PTR != (u32)ROOT11) stock_root = ROOT_PTR;
        ROOT_PTR = (u32)ROOT11;
    } else if (ROOT_PTR == (u32)ROOT11)
        ROOT_PTR = stock_root;
}

static void enumerate(void) { call(0x131345, 0, 0, 0, 0); }   /* fill the 8 slot entries from the root */

/* ------------------------------------------------------------------------------------------------ a new folder */
static u32 open_file(const char *path, const char *mode)        /* any file, by path (fopen) */
{
    u32 args[2];
    args[0] = (u32)path; args[1] = (u32)mode;
    return call(0x199F73, 0, 0, args, 2);
}
static void close_file(u32 f) { call(0x17D1D5, 0, 0, &f, 1); }

static void copy_new(const char *name)          /* U:\name -> the 1.1 folder, unless it is there already */
{
    static const char from[] = "U:\\";
    static u8 chunk[512];
    char src[48], dst[48];
    u32 in, out, args[3];
    int i, j, n;
    for (i = 0; from[i]; i++) src[i] = from[i];
    for (j = 0; name[j]; j++) src[i + j] = name[j];
    src[i + j] = 0;
    for (i = 0; ROOT11[i]; i++) dst[i] = ROOT11[i];
    for (j = 0; name[j]; j++) dst[i + j] = name[j];
    dst[i + j] = 0;
    if ((out = open_file(dst, "rb"))) { close_file(out); return; }
    if (!(in = open_file(src, "rb"))) return;
    if ((out = open_file(dst, "wb"))) {
        for (;;) {
            args[0] = in; args[1] = (u32)chunk; args[2] = sizeof chunk;
            n = (int)call(0x8A41D, 0, 0, args, 3);              /* CFileMgr::Read */
            if (n <= 0) break;
            args[0] = out; args[2] = (u32)n;
            call(0x8A435, 0, 0, args, 3);                       /* CFileMgr::Write */
        }
        close_file(out);
    }
    close_file(in);
}

static __attribute__((used)) void make_folder(void)      /* the dashboard wants the title's name and pictures in it */
{
    u32 args[2];
    if (!view) return;
    args[0] = (u32)FOLDER11; args[1] = 0;
    call(0x1947FC, 0, 0, args, 2);                             /* CreateDirectoryA */
    copy_new("TitleMeta.xbx");
    copy_new("TitleImage.xbx");
    copy_new("SaveImage.xbx");
}

/* ------------------------------------------------------------------------------------------------ each save's row */
static u8 slot_layout[8];                   /* 0 = 1.0, 1 = 1.1, 2 = neither */
static __attribute__((used)) u32 date_ret;

/* the game has just checked this slot's file: note which layout it holds */
static __attribute__((used)) void slot_checked(u32 slot, const u16 *name)
{
    static u8 head[0x204];
    static char path[0x200];
    u32 f, args[6], size;
    const char *data;
    int n, i;
    if (slot >= 8) return;
    slot_layout[slot] = 2;
    args[0] = ROOT_PTR; args[1] = (u32)name; args[2] = 3 /* OPEN_EXISTING */; args[3] = 0;
    args[4] = (u32)path; args[5] = 0x100;
    if (call(0x1932CB, 0, 0, args, 6)) return;                  /* XCreateSaveGame: the slot's folder */
    data = (const char *)U32(0x2C58F4);                        /* "Data.b" */
    for (n = 0; n < 0x100 && path[n]; n++) ;
    for (i = 0; data[i] && n < 0x1FF; i++) path[n++] = data[i];
    path[n] = 0;
    if (!(f = open_file(path, "rb"))) return;
    args[0] = f; args[1] = (u32)head; args[2] = sizeof head;
    if (call(0x8A41D, 0, 0, args, 3) == sizeof head && head[0x1F8] == 'S' && head[0x1F9] == 'C' && head[0x1FA] == 'R') {
        size = *(u32 *)(head + 0x200);
        if (size == SIZE10) slot_layout[slot] = 0;
        if (size == SIZE11) slot_layout[slot] = 1;
    }
    close_file(f);
}

/* the row's date has just been written: add the version and the title ID of the folder it is in */
static __attribute__((used)) void tag_row(u16 *date)
{
    static const char *const version[3] = { "  v1.0 ", "  v1.1 ", "  v? " };
    static const char *const title[2] = { "5454000F", "54540073" };
    u32 slot = ((u32)date - GAME(0x3C6030)) / 0x8C;
    const char *a, *b;
    int n;
    if (slot >= 8) return;
    for (n = 0; n < 70 && date[n]; n++) ;
    a = version[slot_layout[slot]]; b = title[view];
    while (*a && n < 69) date[n++] = (u8)*a++;
    while (*b && n < 69) date[n++] = (u8)*b++;
    date[n] = 0;
}

/* ------------------------------------------------------------------------------------------------ layout */
static int model_at(const u32 *pool, int i)
{
    if (i < 0 || i >= (int)pool[2] || (((const u8 *)pool[1])[i] & 0x80)) return -1;
    return *(const short *)(pool[0] + 0x64 * i + 0x5C);        /* CEntity model index */
}
static int is_mob(int m) { return m == 4599 || m == 4601; }    /* the hidden rooms in the hotel */

/* 1.1's map has one building more.  Payphones and cranes (and the scripts' swapped and hidden buildings) are
 * saved as building numbers, so those after it move by one between the two. */
static int added_at(void)               /* where it sits in 1.1's map, or would go in 1.0's; -1: another map */
{
    const u32 *pool = (const u32 *)BPOOL;
    int at, mark = data_list() ? 4304 : 3800;       /* nbdcoshpwin04, or the building it pushes along */
    for (at = 0; at < (int)pool[2]; at++) if (model_at(pool, at) == mark) return at;
    return -1;
}

static void shift_numbers(u8 *first, int count, int stride, int from, int to)
{
    u32 *e, size = U32(SS + 3);
    int j, i, at;
    if (from == to || (size != SIZE10 && size != SIZE11) || (at = added_at()) < 0) return;
    for (j = 0; j < count; j++) {
        e = (u32 *)(first + stride * j);            /* building number + 1, or 0 for none */
        i = (int)*e - 1;
        if (*e && (to ? i >= at : i > at)) *e += to ? 1 : -1;
    }
}

static __attribute__((used)) void cranes_load(u8 *buf) { shift_numbers(buf + 8, 8, 0x7C, loaded_list, data_list()); }
static __attribute__((used)) void cranes_save(u8 *buf) { if (!pack_active()) shift_numbers(buf + 8, 8, 0x7C, data_list(), out_layout()); }
static __attribute__((used)) void phones_load(u8 *buf) { shift_numbers(buf + 8 + 0x28, 50, 0x34, loaded_list, data_list()); }
static __attribute__((used)) void phones_save(u8 *buf) { if (!pack_active()) shift_numbers(buf + 8 + 0x28, 50, 0x34, data_list(), out_layout()); }

/* every running script's position and return stack that lies in the main script moves by d */
static void move_scripts(u8 *tail, u32 lo, u32 hi, int d)
{
    u32 n = *(u32 *)(tail + 16), j, s, sp, *e;
    for (j = 0; j < n; j++) {
        u8 *r = tail + 20 + 0x88 * j;
        sp = *(u16 *)(r + 0x2C);
        if (sp > 6) sp = 6;
        for (s = 0; s <= sp; s++) {
            e = (u32 *)(r + 0x10 + 4 * s);
            if (*e >= lo && *e < hi) *e += d;
        }
    }
}

/* Loading: make a block saved with the other data fit the running one.  The block keeps its size. */
static __attribute__((used)) void load_convert(u8 *buf)
{
    u8 *ss = (u8 *)SS, *g = buf + 12, *q, *tail;
    u32 saved = *(u32 *)(buf + 8), cur = *(u32 *)(ss + 3);
    u32 obj, curmain, savedmain, start, j, *e, *pool;
    int d, k, i, m;

    game_list = view;
    loaded_list = saved == SIZE11 ? 1 : saved == SIZE10 ? 0 : (u8)data_list();
    extra[0] = extra[1] = 0;
    if (saved == SIZE11) { extra[0] = *(u32 *)(g + SIZE10); extra[1] = *(u32 *)(g + SIZE10 + 4); }
    if (!((saved == SIZE10 && cur == SIZE11) || (saved == SIZE11 && cur == SIZE10))) return;
    d = (int)(cur - saved);
    q = g + saved;                                  /* size, on-a-mission, last passed, 25 swaps, 20 hidden */
    tail = q + 12 + 25 * 16 + 20 * 8;               /* 4 flags, main size, largest, counts, scripts */
    obj = *(u32 *)(ss + cur + 3);
    if (obj >= 0x20000) return;
    start = *(u32 *)(ss + obj + 3);                 /* first instruction of the main script */
    curmain = *(u32 *)(ss + obj + 8);
    savedmain = *(u32 *)(tail + 4);
    if ((int)(curmain - savedmain) != d || *(u32 *)(tail + 16) > 128) return;
    move_scripts(tail, start - d, savedmain, d);

    *(u32 *)(g + 3) = cur;                          /* the globals carry their own size: keep ours */
    for (j = cur; j < saved; j++) g[j] = ss[j];     /* and do not write past our globals */

    pool = (u32 *)BPOOL;
    k = d > 0 ? 1 : -1;
    for (j = 0; j < 25; j++) {                      /* swapped buildings: type, slot, new, old */
        e = (u32 *)(q + 12 + 16 * j);
        if (e[0] != 2) continue;
        i = (int)e[1] - 1;
        m = model_at(pool, i);
        if (m == (int)e[2] || m == (int)e[3]) continue;
        m = model_at(pool, i + k);
        if (m == (int)e[2] || m == (int)e[3]) e[1] += k;
    }
    for (j = 0; j < 20; j++) {                      /* hidden buildings: type, slot */
        e = (u32 *)(q + 12 + 25 * 16 + 8 * j);
        if (e[0] != 2) continue;
        i = (int)e[1] - 1;
        if (!is_mob(model_at(pool, i)) && is_mob(model_at(pool, i + k))) e[1] += k;
    }
}

/* Saving: turn the block the game has just written into the layout of the list it is going to.  It grows or
 * shrinks by 8 bytes; the game pads the file to its fixed size afterwards. */
static __attribute__((used)) void save_retarget(u8 *buf, u32 *size)
{
    u8 *ss = (u8 *)SS, *g = buf + 12, *tail, *q;
    u32 src = *(u32 *)(buf + 8), target = out_layout() ? SIZE11 : SIZE10, len = *(u32 *)(buf + 4);
    u32 obj, start, savedmain, j, *e;
    int d, i, n, at;

    game_list = view;
    if (pack_active()) return;
    if ((src != SIZE10 && src != SIZE11) || src == target || len < src + 4) return;
    d = (int)(target - src);
    obj = *(u32 *)(ss + src + 3);
    if (obj >= 0x20000) return;
    start = *(u32 *)(ss + obj + 3);
    n = (int)(len - 4 - src);                       /* what follows the globals */
    if (d > 0) {
        for (i = n - 1; i >= 0; i--) g[target + i] = g[src + i];
        for (i = 0; i < d; i++) g[src + i] = ((const u8 *)extra)[i];
    } else
        for (i = 0; i < n; i++) g[target + i] = g[src + i];
    *(u32 *)(buf + 4) = len + d;
    *(u32 *)(buf + 8) = target;
    *(u32 *)(g + 3) = target;
    *size += d;

    q = g + target;
    tail = q + 12 + 25 * 16 + 20 * 8;
    savedmain = *(u32 *)(tail + 4);
    if (*(u32 *)(tail + 16) <= 128) move_scripts(tail, start, savedmain, d);
    *(u32 *)(tail + 4) = savedmain + d;

    /* the slot of the added building: where it sits (1.1 data), or where it would go (1.0 data) */
    if ((at = added_at()) < 0) return;              /* another map: leave the slots alone */
    for (j = 0; j < 45; j++) {
        e = (u32 *)(j < 25 ? q + 12 + 16 * j : q + 12 + 25 * 16 + 8 * (j - 25));
        if (e[0] != 2) continue;
        i = (int)e[1] - 1;
        if (d > 0 ? i >= at : i > at) e[1] += d > 0 ? 1 : -1;
    }
}

/* ------------------------------------------------------------------------------------------------ signing */
/* replaces XCalculateSignatureBegin(flags) where saves are written and checked */
static __attribute__((used, stdcall)) u32 sign_begin(u32 flags)
{
    u32 args[2];
    args[0] = flags;
    args[1] = view ? ID11 : ID10;
    return call(0x19276F, 0, 0, args, 2);                      /* XCalculateSignatureBeginEx */
}

/* ------------------------------------------------------------------------------------------------ start-up */
static u32 newest(void)                         /* slot with the latest time in this list, or 8 */
{
    int i, k, best = 8;
    static const u8 order[7] = { 0, 1, 3, 4, 5, 6, 7 };       /* year month day hour minute second ms */
    for (i = 0; i < 8; i++) {
        if (SLOT_STATE[i] != 0) continue;
        if (best == 8) { best = i; continue; }
        for (k = 0; k < 7; k++) {
            u16 a = SLOT_TIME[i][order[k]], b = SLOT_TIME[best][order[k]];
            if (a != b) { if (a > b) best = i; break; }
        }
    }
    return best;
}

/* replaces the "which slot is in use" test before the start-up load: pick the list holding the newest save */
static __attribute__((used)) u32 boot_pick(u32 page)
{
    u16 when[8];
    int list, k, got = -1;
    u32 s;
    static const u8 order[7] = { 0, 1, 3, 4, 5, 6, 7 };
    for (list = 0; list < 2; list++) {
        set_view(list);
        enumerate();
        s = newest();
        if (s == 8) continue;
        if (got >= 0)
            for (k = 0; k < 7; k++) {
                u16 a = SLOT_TIME[s][order[k]], b = when[order[k]];
                if (a != b) { if (a > b) got = -1; break; }
            }
        if (got < 0) { got = list; for (k = 0; k < 8; k++) when[k] = SLOT_TIME[s][k]; }
    }
    set_view(got < 0 ? own_list() : got);
    enumerate();
    call(0x185A3B, 0, page, 0, 0);                             /* refill the page's rows */
    return call(0x182679, 0, page, 0, 0);
}

/* ------------------------------------------------------------------------------------------------ pages */
#define P_WHITE 5
static u8 white_was;

static int dialog_open(void)
{
    return U8(0x52ABBC) | U8(0x52AC4C) | U8(0x52AC78) | U8(0x2CA484);
}

static int white_hit(void)
{
    int down = U16(0x441058 + 0x18 + 2 * P_WHITE) != 0, hit = down && !white_was;
    white_was = (u8)down;
    return hit;
}

static void switch_list(u32 page, u32 refill)
{
    set_view(!view);
    enumerate();
    call(refill, 0, page, 0, 0);
}

/* pause menu, every frame: page 8 is its Load Game list */
static __attribute__((used)) void load_keys(u32 page)
{
    int hit = white_hit();
    if (hit && U8(page + 0x4C) && I32(page + 0x6B0) == 8 && I32(page + 0x6B8) < 0 && !dialog_open())
        switch_list(page, 0x185A3B);
}
/* Going into Load Game: start on the game's list.  The menu sends the same event again whenever the cursor climbs
 * back to slot 1, so once the page is already up (8) the list being looked at stays. */
static __attribute__((used)) void load_opened(u32 page)
{
    if (I32(page + 0x6B0) != 8) set_view(game_list);
    enumerate();
}
/* the save screen, every frame */
static __attribute__((used)) void save_keys(u32 page)
{
    int hit = white_hit();
    if (hit && U8(page + 0x4C) && !U8(page + 0x210) && !dialog_open())
        switch_list(page, 0x186055);
}
static __attribute__((used)) void save_opened(void) { set_view(game_list); }   /* it lists the slots itself */

/* ------------------------------------------------------------------------------------------------ date lines */
/* A row's date line now carries the version and title ID, and from 90 units along it runs off the panel: while the page
 * is drawn it starts just in from the name above it.  A page holds 8 rows of 0x34 bytes: the name's objects, then the
 * date's, each a vector (+4 first, +8 end).  An object's x is its matrix's 13th number; +8 bit 1 says it moved. */
#define DATE_BACK 80.0f                      /* the menu is 640 units wide */
static u32 moved[16];
static float moved_x[16];
static int moved_n;

static void dates_left(u32 rows)
{
    int i;
    u32 from, to, o;
    moved_n = 0;
    for (i = 0; i < 8; i++, rows += 0x34) {
        from = U32(rows + 0x10 + 4);
        to = U32(rows + 0x10 + 8);
        if (!from || to - from > 8) continue;           /* (at most two: the text and its copy) */
        for (; from < to && moved_n < 16; from += 4) {
            o = U32(from);
            moved[moved_n] = o;
            moved_x[moved_n++] = F32(o + 0x40);
            F32(o + 0x40) -= DATE_BACK;
            U32(o + 8) |= 2;
        }
    }
}
static void dates_back(void)
{
    while (moved_n) {
        u32 o = moved[--moved_n];
        F32(o + 0x40) = moved_x[moved_n];
        U32(o + 8) |= 2;
    }
}
/* only while the rows are on screen: on the pause menu's other tabs the lists can still name what has gone */
static __attribute__((used)) void load_rows(u32 page) { if (U8(page + 0x4C) && I32(page + 0x6B0) == 8) dates_left(page + 0x140); }
static __attribute__((used)) void save_rows(u32 page) { if (U8(page + 0x4C)) dates_left(page + 0x70); }

/* ------------------------------------------------------------------------------------------------ label */
static void label(void)
{
    static const char *const text[2] = { "1.0 SAVES    White: show 1.1", "1.1 SAVES    White: show 1.0" };
    float W = (float)I32(0x2C090C), H = (float)I32(0x2C0908), squeeze, unit, x, y;
    u32 keep[22], a, px, py, args[2];
    volatile u32 *font = (volatile u32 *)GAME(0x5185E8);
    u16 wide[40];
    int i;
    union { float f; u32 u; } bx, by;
    if (pack_active()) return;                                 /* one list: nothing to switch */
    squeeze = F32(0x5D4438) != 0.0f ? F32(0x5D4438) : F32(0x52A8EC);
    if (!(squeeze > 0.1f)) squeeze = 1.0f;
    unit = H / 480.0f;
    x = W * 0.5f; y = H - 34.0f * unit;
    for (i = 0; text[view][i] && i < 39; i++) wide[i] = (u8)text[view][i];
    wide[i] = 0;
    for (i = 0; i < 22; i++) keep[i] = font[i];
    U8(0x518603) = 0; U8(0x518604) = 0; U8(0x518605) = 1;
    F32(0x5185F4) = 0.0f; F32(0x51860C) = 255.0f;
    F32(0x518614) = W * 2.0f; F32(0x518618) = W * 2.0f; F32(0x51861C) = 0.0f;
    U16(0x518620) = 1; U8(0x518622) = 0;
    U16(0x518628) = 0;
    F32(0x5185EC) = 0.56f * unit / squeeze;
    F32(0x5185F0) = 0.90f * unit;
    U32(0x5185E8) = 0xFFFFFFFFu;
    U8(0x518600) = 0; U8(0x518601) = 1; U8(0x518602) = 0;
    bx.f = x; by.f = y; px = bx.u; py = by.u;
    args[0] = px; args[1] = py;
    a = (u32)wide;
    call(0x113D9F, a, 0, args, 2);                             /* CFont::PrintString */
    call(0x113705, 0, 0, 0, 0);                                /* CFont::DrawFonts */
    for (i = 0; i < 22; i++) font[i] = keep[i];
}
static __attribute__((used)) void load_label(u32 page)
{
    dates_back();
    if (U8(page + 0x4C) && I32(page + 0x6B0) == 8 && !dialog_open()) label();
}
static __attribute__((used)) void save_label(u32 page)
{
    dates_back();
    if (U8(page + 0x4C) && !dialog_open()) label();
}

/* ------------------------------------------------------------------------------------------------ glue */
static __attribute__((used)) void new_game(void) { game_list = (u8)own_list(); extra[0] = extra[1] = 0; }

#define STR2(x) #x
#define STR(x)  STR2(x)
__asm__(
    ".text\n"
    ".globl save_stub\n"            /* replaces: call 0x67066 (load scripts, eax = block) */
    "save_stub:\n"
    "  pushal\n  cld\n  push %eax\n  call load_convert\n  add $4,%esp\n  popal\n"
    "  push $0x67066\n  ret\n"

    ".globl write_stub\n"           /* replaces: call 0x66e74 (save scripts, eax = block, one argument: &size) */
    "write_stub:\n"
    "  push %ebx\n  push %eax\n  pushl 12(%esp)\n  movl $0x66E74, %ebx\n  call *%ebx\n  add $4,%esp\n"
    "  pop %eax\n  pop %ebx\n"
    "  pushal\n  cld\n  pushl 36(%esp)\n  push %eax\n  call save_retarget\n  add $8,%esp\n  popal\n  ret\n"

    ".globl cranesload_stub\n"      /* replaces: call 0x1612df (load cranes, eax = block) */
    "cranesload_stub:\n"
    "  pushal\n  cld\n  push %eax\n  call cranes_load\n  add $4,%esp\n  popal\n  push $0x1612DF\n  ret\n"

    ".globl phonesload_stub\n"      /* replaces: call 0x510c9 (load payphones, edx = block) */
    "phonesload_stub:\n"
    "  pushal\n  cld\n  push %edx\n  call phones_load\n  add $4,%esp\n  popal\n  push $0x510C9\n  ret\n"

    ".globl cranessave_stub\n"      /* replaces: call 0x161252 (save cranes, eax = block) */
    "cranessave_stub:\n"
    "  push %eax\n  push $1f\n  push $0x161252\n  ret\n"
    "1:\n  pushal\n  cld\n  pushl 32(%esp)\n  call cranes_save\n  add $4,%esp\n  popal\n  add $4,%esp\n  ret\n"

    ".globl phonessave_stub\n"      /* replaces: call 0x51069 (save payphones, edx = block) */
    "phonessave_stub:\n"
    "  push %edx\n  push $1f\n  push $0x51069\n  ret\n"
    "1:\n  pushal\n  cld\n  pushl 32(%esp)\n  call phones_save\n  add $4,%esp\n  popal\n  add $4,%esp\n  ret\n"

    ".globl slotcheck_stub\n"       /* replaces: call 0x130eba (check a slot's file: slot, 0, save name; 1.1 adds the root) */
    "slotcheck_stub:\n"
    "  pushl 16(%esp)\n  pushl 16(%esp)\n  pushl 16(%esp)\n  pushl 16(%esp)\n  push $1f\n  push $0x130EBA\n  ret\n"
    "1:\n  add $16,%esp\n  pushal\n  cld\n  pushl 44(%esp)\n  pushl 40(%esp)\n  call slot_checked\n  add $8,%esp\n  popal\n  ret\n"

    ".globl date_stub\n"            /* replaces: call 0x1995f8 (swprintf of a row's date: buffer, format, ...) */
    "date_stub:\n"
    "  popl date_ret\n  push $1f\n  push $0x1995F8\n  ret\n"
    "1:\n  pushal\n  cld\n  pushl 32(%esp)\n  call tag_row\n  add $4,%esp\n  popal\n  jmp *date_ret\n"

    ".globl sign_stub\n"            /* replaces: call 0x1927B0 (one argument, callee pops it) */
    "sign_stub:\n  jmp sign_begin\n"

    ".globl boot_stub\n"            /* replaces: call 0x182679 (ecx = the pause menu) */
    "boot_stub:\n"
    "  push %ebx\n  push %esi\n  push %edi\n  push %ecx\n  cld\n  call boot_pick\n  pop %ecx\n"
    "  pop %edi\n  pop %esi\n  pop %ebx\n  ret\n"

    ".globl newgame_stub\n"         /* replaces: call 0x569ED (CTheScripts::Init) from the game's own set-up */
    "newgame_stub:\n"
    "  push $1f\n  push $0x569ED\n  ret\n"
    "1:\n  pushal\n  cld\n  call new_game\n  popal\n  ret\n"

    ".globl loadopen_stub\n"        /* replaces: call 0x185B12 (ecx = the pause menu) */
    "loadopen_stub:\n"
    "  pushal\n  cld\n  push %ecx\n  call load_opened\n  add $4,%esp\n  popal\n  push $0x185B12\n  ret\n"

    ".globl saveopen_stub\n"        /* replaces: call 0x186019 (eax = the save screen) */
    "saveopen_stub:\n"
    "  pushal\n  cld\n  call save_opened\n  popal\n  push $0x186019\n  ret\n"

    /* the page classes' own virtual functions (ecx = page) */
    ".globl loadkeys_stub\n"
    "loadkeys_stub:\n"
    "  pushal\n  cld\n  push %ecx\n  call load_keys\n  add $4,%esp\n  popal\n  push $0x184ED7\n  ret\n"
    ".globl savekeys_stub\n"
    "savekeys_stub:\n"
    "  pushal\n  cld\n  push %ecx\n  call save_keys\n  add $4,%esp\n  popal\n  push $0x185D7C\n  ret\n"
    ".globl loaddraw_stub\n"
    "loaddraw_stub:\n"
    "  pushal\n  cld\n  push %ecx\n  call load_rows\n  add $4,%esp\n  popal\n"
    "  push %ecx\n  movl $0x184FF4, %eax\n  call *%eax\n  pop %ecx\n"
    "  pushal\n  cld\n  push %ecx\n  call load_label\n  add $4,%esp\n  popal\n  ret\n"
    ".globl savedraw_stub\n"
    "savedraw_stub:\n"
    "  pushal\n  cld\n  push %ecx\n  call save_rows\n  add $4,%esp\n  popal\n"
    "  push %ecx\n  movl $0x182E93, %eax\n  call *%eax\n  pop %ecx\n"
    "  pushal\n  cld\n  push %ecx\n  call save_label\n  add $4,%esp\n  popal\n  ret\n"

    ".globl savedir_stub\n"         /* replaces: call 0x1311C1 (write a slot; two arguments, callee pops) */
    "savedir_stub:\n"
    "  pushal\n  cld\n  call make_folder\n  popal\n  push $0x1311C1\n  ret\n"
);
