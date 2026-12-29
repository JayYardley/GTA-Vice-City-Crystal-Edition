/* Development-only selection lifetime controller. No XBE hooks installed.
 * Serialized callers; owner and generation pointers must remain readable.
 * The private scope must be zero-initialized and inaccessible to menu rows.
 */
typedef unsigned int u32;
typedef struct {
    const u32 *owner, *generation;
    u32 epoch, phase;
    char directory[17];
} crystal_scope;
_Static_assert(sizeof(u32) == 4, "32-bit fields required");
#if __SIZEOF_POINTER__ == 4
_Static_assert(sizeof(crystal_scope) == 36, "unexpected Xbox scope size");
#endif

enum { IDLE, CHOSEN, VALIDATING, V_PENDING, V_OPEN, VALIDATED,
       LOADING, L_PENDING, L_OPEN, DONE, REJECTED };
enum { VALIDATION = 1, GAMEPLAY = 2 };

static int live(const crystal_scope *s) {
    return s && s->owner && s->generation && s->epoch &&
           *s->owner == 1 && *s->generation == s->epoch;
}
static int reject(crystal_scope *s) {
    if (s) s->phase = REJECTED;
    return 0;
}
static int valid_path(const char *p) {
    if (!p || p[0] != 'X' || p[1] != ':' || p[2] != '\\' ||
        p[15] != '\\' || p[16] != 0) return 0;
    for (u32 i = 3; i < 15; ++i) {
        unsigned char c = (unsigned char)p[i];
        if (c >= '0' && c <= '9') continue;
        c |= 32;
        if (c < 'a' || c > 'f') return 0;
    }
    return 1;
}
/* Row generation must equal the current owned-mount/bank generation.
 * Caller increments the live generation before rebuilding a bank or
 * unmounting/remounting, and never reuses an epoch while a row survives.
 * directory must point to a readable 17-byte record from that bank.
 */
int crystal_select_foreign(crystal_scope *s, const u32 *owner,
                           const u32 *generation, u32 row_epoch,
                           const char *directory) {
    if (!s || s->phase != IDLE || !owner || *owner != 1 ||
        !generation || !row_epoch || *generation != row_epoch ||
        !valid_path(directory)) return reject(s);
    s->owner = owner;
    s->generation = generation;
    s->epoch = row_epoch;
    for (u32 i = 0; i < 17; ++i) s->directory[i] = directory[i];
    s->phase = CHOSEN;
    return 1;
}
int crystal_begin_validation(crystal_scope *s) {
    if (!live(s) || s->phase != CHOSEN) return reject(s);
    s->phase = VALIDATING;
    return 1;
}
/* One stream open per phase. A non-null scope is ALWAYS foreign; a
 * rejected, stale or idle foreign scope returns NULL, not native route.
 */
const char *crystal_take_read(crystal_scope *s, u32 kind) {
    if (live(s)) {
        if (kind == VALIDATION && s->phase == VALIDATING) {
            s->phase = V_PENDING;
            return s->directory;
        }
        if (kind == GAMEPLAY && s->phase == LOADING) {
            s->phase = L_PENDING;
            return s->directory;
        }
    }
    reject(s);
    return 0;
}
void crystal_note_open(crystal_scope *s, u32 stream) {
    if (live(s) && stream) {
        if (s->phase == V_PENDING) { s->phase = V_OPEN; return; }
        if (s->phase == L_PENDING) { s->phase = L_OPEN; return; }
    }
    reject(s);
}
/* Validation success must come from the unchanged native validator,
 * including its checksum/signature tests; the caller confirms close.
 */
int crystal_finish_validation(crystal_scope *s, u32 success, u32 closed) {
    if (!live(s) || s->phase != V_OPEN || success != 1 || closed != 1)
        return reject(s);
    s->phase = VALIDATED;
    return 1;
}
int crystal_begin_load(crystal_scope *s) {
    if (!live(s) || s->phase != VALIDATED) return reject(s);
    s->phase = LOADING;
    return 1;
}
int crystal_finish_load(crystal_scope *s, u32 success, u32 closed) {
    if (!live(s) || s->phase != L_OPEN || success != 1 || closed != 1)
        return reject(s);
    s->phase = DONE;
    return 1;
}
/* Call only after all associated handles are closed, on cancellation,
 * failure or completion. Never clear while the adapter is on-stack.
 * Clearing does not release the mount; that remains caller-owned.
 */
int crystal_clear_selection(crystal_scope *s, u32 closed) {
    if (!s || closed != 1 || s->phase == V_PENDING || s->phase == L_PENDING)
        return 0;
    s->owner = s->generation = 0;
    s->epoch = 0;
    for (u32 i = 0; i < 17; ++i) s->directory[i] = 0;
    s->phase = IDLE;
    return 1;
}

#ifdef CRYSTAL_SCOPE_TEST
#include <assert.h>
#include <string.h>
#include <stdio.h>
int main(void) {
    crystal_scope s = {0};
    u32 owner = 1, generation = 8;
    char row[17] = "X:\\012345abcdef\\";
    const char expected[17] = "X:\\012345abcdef\\";
#define SELECT() crystal_select_foreign(&s, &owner, &generation, generation, row)
#define CLEAR() assert(crystal_clear_selection(&s, 1))
#define VOPEN() do { assert(crystal_begin_validation(&s)); \
    assert(crystal_take_read(&s, VALIDATION)); crystal_note_open(&s, 1); } while (0)
    assert(SELECT());
    row[3] = 'F'; /* menu row is reused, private selection stays unchanged */
    assert(crystal_begin_validation(&s));
    assert(!memcmp(crystal_take_read(&s, VALIDATION), expected, 17));
    assert(!crystal_clear_selection(&s, 1));
    crystal_note_open(&s, 1);
    assert(crystal_finish_validation(&s, 1, 1));
    assert(crystal_begin_load(&s));
    assert(!memcmp(crystal_take_read(&s, GAMEPLAY), expected, 17));
    crystal_note_open(&s, 1);
    assert(crystal_finish_load(&s, 1, 1));
    assert(!crystal_clear_selection(&s, 0)); CLEAR();
    assert(!crystal_select_foreign(&s, &owner, &generation, 7, row)); CLEAR();
    assert(SELECT()); VOPEN(); assert(crystal_finish_validation(&s, 1, 1));
    ++generation; assert(!crystal_begin_load(&s)); CLEAR();
    assert(SELECT()); VOPEN(); assert(crystal_finish_validation(&s, 1, 1));
    assert(crystal_begin_load(&s)); owner = 0;
    assert(!crystal_take_read(&s, GAMEPLAY)); CLEAR(); owner = 1;
    assert(SELECT()); assert(!crystal_begin_load(&s)); CLEAR();
    assert(SELECT()); assert(crystal_begin_validation(&s));
    assert(crystal_take_read(&s, VALIDATION)); crystal_note_open(&s, 0);
    assert(!crystal_finish_validation(&s, 1, 1));
    assert(!crystal_take_read(&s, GAMEPLAY)); CLEAR();
    assert(SELECT()); VOPEN(); assert(!crystal_finish_validation(&s, 0, 1)); CLEAR();
    assert(SELECT()); VOPEN(); assert(!crystal_finish_validation(&s, 1, 0)); CLEAR();
    assert(SELECT()); VOPEN(); assert(!crystal_take_read(&s, VALIDATION)); CLEAR();
    assert(SELECT()); assert(!SELECT()); assert(!crystal_begin_validation(&s)); CLEAR();
    row[3] = 'G'; assert(!SELECT()); CLEAR(); row[3] = '0';
    assert(!crystal_take_read(&s, GAMEPLAY)); CLEAR();
    assert(SELECT()); VOPEN(); assert(crystal_finish_validation(&s, 1, 1));
    assert(crystal_begin_load(&s)); assert(crystal_take_read(&s, GAMEPLAY));
    crystal_note_open(&s, 0); assert(!crystal_finish_load(&s, 1, 1)); CLEAR();
    assert(SELECT()); CLEAR(); assert(s.phase == IDLE && !s.directory[0]);
    puts("Foreign selection controller: all host assertions passed.");
    return 0;
}
#endif
