/* Native model reference relocation, not yet connected to the XBE.
 * Trusted caller binds SHA-256 catalog identities to actual loaded model
 * tables, qualifies semantic identity and identifies serialized fields.
 * ID swaps are legal; missing/ambiguous identities are never guessed.
 * All buffers must be disjoint and remain stable for the call. The seen
 * bitmap is scratch and may change on failure. Output is private scratch
 * and is untouched on failure. No live game/save bytes are changed here.
 */
typedef unsigned int u32;
typedef unsigned char u8;
_Static_assert(sizeof(u32) == 4, "requires 32-bit words");
#define LIMIT 65536u /* resource bound, not a claim about Xbox model capacity */
typedef struct { u32 old_id, new_id, kind; } crystal_model_pair;
typedef struct { u32 id, kind; } crystal_model_ref;
typedef struct {
    u8 old_sha[32], new_sha[32];
    u32 old_limit, new_limit, count;
    const crystal_model_pair *pairs; /* sorted by old_id, unique new_id */
} crystal_model_plan;
enum { MODEL_OK=1, MODEL_ARG=-1, MODEL_IDENTITY=-2, MODEL_MAP=-3, MODEL_MISSING=-4 };
static int same_sha(const u8 *a, const u8 *b) {
    u32 d=0;
    for (u32 i=0;i<32;++i) d |= a[i]^b[i];
    return d==0;
}
static const crystal_model_pair *find(const crystal_model_plan *p, u32 id) {
    u32 lo=0, hi=p->count;
    while (lo<hi) {
        u32 m=lo+(hi-lo)/2;
        if (p->pairs[m].old_id<id) lo=m+1; else hi=m;
    }
    if (lo==p->count || p->pairs[lo].old_id!=id) return 0;
    return &p->pairs[lo];
}
int crystal_relocate_models(const crystal_model_plan *p,
                            const u8 *old_sha, const u8 *new_sha,
                            const crystal_model_ref *input, u32 n,
                            crystal_model_ref *output, u32 capacity,
                            u8 *seen, u32 seen_bytes) {
    if (!p || !old_sha || !new_sha || !input || !output || input==output ||
        !seen || !n || n>LIMIT || capacity<n) return MODEL_ARG;
    if (!same_sha(p->old_sha,old_sha) || !same_sha(p->new_sha,new_sha))
        return MODEL_IDENTITY;
    if (!p->pairs || !p->old_limit || !p->new_limit || p->old_limit>LIMIT ||
        p->new_limit>LIMIT || !p->count || p->count>p->old_limit ||
        p->count>p->new_limit) return MODEL_MAP;
    u32 bytes=(p->new_limit+7)/8;
    if (seen_bytes<bytes) return MODEL_ARG;
    for (u32 i=0;i<bytes;++i) seen[i]=0;
    for (u32 i=0;i<p->count;++i) {
        const crystal_model_pair *q=&p->pairs[i];
        if (!q->kind || q->old_id>=p->old_limit || q->new_id>=p->new_limit ||
            (i && q[-1].old_id>=q->old_id)) return MODEL_MAP;
        u32 idx=q->new_id/8, mask=1u<<(q->new_id%8);
        if (seen[idx]&mask) return MODEL_MAP;
        seen[idx]|=(u8)mask;
    }
    for (u32 i=0;i<n;++i) {
        const crystal_model_pair *q=find(p,input[i].id);
        if (!q || q->kind!=input[i].kind) return MODEL_MISSING;
    }
    for (u32 i=0;i<n;++i) {
        output[i].id=find(p,input[i].id)->new_id;
        output[i].kind=input[i].kind;
    }
    return MODEL_OK;
}
#ifdef CRYSTAL_MODEL_TEST
#include <assert.h>
#include <stdio.h>
int main(void) {
    crystal_model_pair pairs[]={{130,131,1},{131,130,2},{300,301,3}};
    crystal_model_plan plan={{1},{2},400,400,3,pairs};
    u8 old_sha[32]={1}, new_sha[32]={2}, seen[50];
    crystal_model_ref in[]={{130,1},{131,2},{300,3},{130,1}};
    crystal_model_ref out[]={{9,9},{9,9},{9,9},{9,9}};
#define RUN() crystal_relocate_models(&plan,old_sha,new_sha,in,4,out,4,seen,sizeof(seen))
#define RESET() do {for(u32 i=0;i<4;++i) out[i]=(crystal_model_ref){9,9};} while(0)
#define UNCHANGED() do {for(u32 i=0;i<4;++i) assert(out[i].id==9 && out[i].kind==9);} while(0)
    assert(RUN()==MODEL_OK && out[0].id==131 && out[1].id==130 && out[2].id==301 && out[3].id==131);
    RESET(); in[3].id=132; assert(RUN()==MODEL_MISSING); UNCHANGED(); in[3].id=130;
    in[3].kind=2; assert(RUN()==MODEL_MISSING); UNCHANGED(); in[3].kind=1;
    pairs[2].new_id=130; assert(RUN()==MODEL_MAP); UNCHANGED(); pairs[2].new_id=301;
    pairs[2].new_id=400; assert(RUN()==MODEL_MAP); UNCHANGED(); pairs[2].new_id=301;
    pairs[2].old_id=131; assert(RUN()==MODEL_MAP); UNCHANGED(); pairs[2].old_id=300;
    new_sha[31]=1; assert(RUN()==MODEL_IDENTITY); UNCHANGED(); new_sha[31]=0;
    assert(crystal_relocate_models(&plan,old_sha,new_sha,in,4,out,4,seen,49)==MODEL_ARG); UNCHANGED();
    assert(crystal_relocate_models(&plan,old_sha,new_sha,in,4,out,3,seen,50)==MODEL_ARG); UNCHANGED();
    assert(RUN()==MODEL_OK);
    puts("Model relocation primitive: host assertions passed.");
    return 0;
}
#endif
