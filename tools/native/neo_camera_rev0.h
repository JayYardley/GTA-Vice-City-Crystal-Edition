#ifndef CE_NEO_CAMERA_REV0_H
#define CE_NEO_CAMERA_REV0_H
/* Rev0 83A9CDC8. Read-only capture; do not install a hook until the
 * owner, active camera lifetime and draw boundary are qualified. */
typedef int (*CE_NeoRead32)(void *,unsigned,unsigned *);
typedef struct {
    unsigned owner,top,resource,width,height;
} CE_NeoCameraProof;
typedef struct { unsigned width,height; float z,rhw; } CE_NeoCameraSample;
/* proof must come from the live main-object draw and native top lookup
 * on the render thread, not reconstructed from stale globals. Output is
 * unchanged on failure. A reader must reject inaccessible addresses. */
int ce_rev0_camera_capture(CE_NeoRead32,void *,const CE_NeoCameraProof *,CE_NeoCameraSample *);
#if defined(__i386__)
/* Native reader: no exception handling, only for a qualified live frame. */
int ce_rev0_camera_capture_native(const CE_NeoCameraProof *,CE_NeoCameraSample *);
#endif
#endif
