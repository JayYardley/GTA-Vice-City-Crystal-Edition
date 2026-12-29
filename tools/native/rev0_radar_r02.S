.intel_syntax noprefix
.code32
.text
.global radar_width
/* R02: linked at 0x5D40F0 within R01's existing executable section. */
radar_width:
    pushfd
    cmp dword ptr [0x2c090c], 1280
    jne .Lretail
    cmp dword ptr [0x2c0908], 720
    jne .Lretail
    mulss xmm0, dword ptr [0x2b3a78]
    popfd
    ret
.Lretail:
    mulss xmm0, dword ptr [0x2b3d7c]
    popfd
    ret
