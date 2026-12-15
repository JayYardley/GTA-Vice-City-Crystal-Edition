/* Crystal Edition: freestanding main-script address relocation primitive.
 * Not wired to the XBE. Accepts normalized byte offsets, NOT raw save fields.
 * A trusted caller must authenticate the save, bind both SHA-256 identities
 * to actual SCM bytes, and verify semantic equivalence/instruction boundaries
 * of the map. An untrusted mod/save cannot authorize its own map.
 * This deliberately handles only ordered main-code relocations. No mission
 * addresses, local/global variables, model IDs or save ABI are inferred.
 */
typedef unsigned int u32;
typedef unsigned char u8;
_Static_assert(sizeof(u32) == 4, "requires 32-bit words");
#define MAX_REFERENCES (128u * 7u) /* one IP plus six returns per thread */
#define MAX_PAIRS 262144u /* resource bound, not a VM limit */

typedef struct { u32 old_ip, new_ip; } crystal_ip_pair;
typedef struct {
    u8 old_sha[32], new_sha[32];
    u32 old_begin, old_end, new_begin, new_end;
    const crystal_ip_pair *pairs;
    u32 count;
} crystal_ip_plan;

enum {
    CRYSTAL_RELOCATED = 1,
    CRYSTAL_BAD_ARGUMENT = -1,
    CRYSTAL_WRONG_IDENTITY = -2,
    CRYSTAL_BAD_MAP = -3,
    CRYSTAL_UNMAPPED = -4
};
static int sha_equal(const u8 *a, const u8 *b) {
    u32 diff = 0;
    for (u32 i = 0; i < 32; ++i) diff |= a[i] ^ b[i];
    return diff == 0;
}
static int in_code(u32 ip, u32 begin, u32 end) {
    return begin <= ip && ip < end;
}
static int translate(const crystal_ip_plan *p, u32 old_ip, u32 *out) {
    u32 low = 0, high = p->count;
    while (low < high) {
        u32 mid = low + (high-low)/2;
        if (p->pairs[mid].old_ip < old_ip) low = mid + 1;
        else high = mid;
    }
    if (low == p->count || p->pairs[low].old_ip != old_ip) return 0;
    *out = p->pairs[low].new_ip;
    return 1;
}
/* Input, plan, pair table, identity and output storage must remain stable
 * during the call. Output must be private scratch, disjoint from all input
 * storage; caller provides capacity >= n. No game state may be changed here.
 * No output bytes are touched unless every input has an explicit mapping.
 * Ordered injective mapping covers insertion/removal, not arbitrary reorder.
 */
int crystal_relocate_main_ips(const crystal_ip_plan *p,
                              const u8 *old_sha, const u8 *new_sha,
                              const u32 *input, u32 n,
                              u32 *output, u32 capacity) {
    u32 dummy;
    if (!p || !old_sha || !new_sha || !input || !output || input == output ||
        !n || n > MAX_REFERENCES || capacity < n) return CRYSTAL_BAD_ARGUMENT;
    if (!sha_equal(p->old_sha, old_sha) || !sha_equal(p->new_sha, new_sha))
        return CRYSTAL_WRONG_IDENTITY;
    if (!p->pairs || !p->count || p->count > MAX_PAIRS ||
        p->old_begin >= p->old_end || p->new_begin >= p->new_end ||
        p->count > p->old_end-p->old_begin || p->count > p->new_end-p->new_begin)
        return CRYSTAL_BAD_MAP;
    for (u32 i = 0; i < p->count; ++i) {
        const crystal_ip_pair *q = &p->pairs[i];
        if (!in_code(q->old_ip, p->old_begin, p->old_end) ||
            !in_code(q->new_ip, p->new_begin, p->new_end) ||
            (i && (q[-1].old_ip >= q->old_ip || q[-1].new_ip >= q->new_ip)))
            return CRYSTAL_BAD_MAP;
    }
    for (u32 i = 0; i < n; ++i)
        if (!in_code(input[i], p->old_begin, p->old_end) ||
            !translate(p, input[i], &dummy)) return CRYSTAL_UNMAPPED;
    /* Commit only to private scratch after a complete dry run. */
    for (u32 i = 0; i < n; ++i) (void)translate(p, input[i], &output[i]);
    return CRYSTAL_RELOCATED;
}

#ifdef CRYSTAL_RELOCATE_TEST
#include <assert.h>
#include <stdio.h>
int main(void) {
    crystal_ip_pair pairs[] = {{100,108},{120,135},{140,170}};
    crystal_ip_plan plan = {{1},{2},100,200,108,240,pairs,3};
    u8 old_sha[32] = {1}, new_sha[32] = {2};
    u32 in[] = {120,100,140,120}, out[] = {9,9,9,9};
#define RUN() crystal_relocate_main_ips(&plan,old_sha,new_sha,in,4,out,4)
#define SENTINEL() do { for (u32 j=0;j<4;++j) out[j]=9; } while (0)
#define UNCHANGED() do { for (u32 j=0;j<4;++j) assert(out[j]==9); } while (0)
    assert(RUN()==CRYSTAL_RELOCATED);
    assert(out[0]==135 && out[1]==108 && out[2]==170 && out[3]==135);
    SENTINEL(); in[3]=121; assert(RUN()==CRYSTAL_UNMAPPED); UNCHANGED(); in[3]=120;
    in[3]=200; assert(RUN()==CRYSTAL_UNMAPPED); UNCHANGED(); in[3]=120;
    old_sha[31]=1; assert(RUN()==CRYSTAL_WRONG_IDENTITY); UNCHANGED(); old_sha[31]=0;
    pairs[2].old_ip=120; assert(RUN()==CRYSTAL_BAD_MAP); UNCHANGED(); pairs[2].old_ip=140;
    pairs[2].new_ip=135; assert(RUN()==CRYSTAL_BAD_MAP); UNCHANGED(); pairs[2].new_ip=170;
    pairs[2].new_ip=240; assert(RUN()==CRYSTAL_BAD_MAP); UNCHANGED(); pairs[2].new_ip=170;
    assert(crystal_relocate_main_ips(&plan,old_sha,new_sha,in,4,out,3)==CRYSTAL_BAD_ARGUMENT); UNCHANGED();
    assert(crystal_relocate_main_ips(&plan,old_sha,new_sha,in,4,in,4)==CRYSTAL_BAD_ARGUMENT);
    assert(RUN()==CRYSTAL_RELOCATED);
    puts("SCM relocation primitive: host assertions passed.");
    return 0;
}
#endif
