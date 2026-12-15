#ifndef CE_NEO_PRIMITIVE_REV0_H
#define CE_NEO_PRIMITIVE_REV0_H
/* Source-only, Rev0 83A9CDC8. Same thread, live camera, no nested scope.
 * Native bindings must be qualified before a retail hook calls this code. */
typedef struct { float x,y,z,rhw; unsigned argb; float u,v; } CE_ImVertex;
typedef char CE_ImVertex_size[(sizeof(CE_ImVertex)==28)?1:-1];
typedef struct {
    int (*get)(unsigned,unsigned *);
    int (*set)(unsigned,unsigned);
    int (*primitive)(unsigned,const CE_ImVertex *,unsigned);
    int (*line)(const CE_ImVertex *,unsigned,unsigned,unsigned);
} CE_ImOps;
typedef struct {
    const CE_ImOps *ops;
    unsigned old[7],dirty,live;
    float w,h,z,rhw;
} CE_ImScope;
/* Caller zero-initializes scope. Failed restoration leaves dirty bits for
 * retry; never continue drawing or discard a dirty scope silently. */
int ce_im_begin(CE_ImScope *,const CE_ImOps *,float,float,float,float);
int ce_im_end(CE_ImScope *);
int ce_im_rect(CE_ImScope *,float,float,float,float,unsigned);
int ce_im_line(CE_ImScope *,float,float,float,float,unsigned);
#endif
