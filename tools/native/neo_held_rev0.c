#include "neo_held_rev0.h"

enum { UP=1, DOWN=2, LEFT=4, RIGHT=8, SELECT=16, BACK=32,
       X=64, LTRIGGER=128, RTRIGGER=256, MENU_TOGGLE=512, ALL=1023 };

int ce_neo_held_from_pad(const volatile short *current, int deadzone,
                         int fresh, unsigned *mask)
{
    int x,y;
    unsigned v=0;
    if(!mask)return 0;
    *mask=ALL;
    if(!fresh || !current || deadzone<0 || deadzone>32767)return 0;
    x=current[0]; y=current[1];
    /* Conservative barrier: include all nine Neo buttons and the separate
     * menu toggle, and do not apply repeat or edge logic. */
    if(current[8] || y < -deadzone)v|=UP;
    if(current[9] || y > deadzone)v|=DOWN;
    if(current[10] || x < -deadzone)v|=LEFT;
    if(current[11] || x > deadzone)v|=RIGHT;
    if(current[18])v|=SELECT;
    if(current[19] || current[15])v|=BACK;
    if(current[16])v|=X;
    if(current[4])v|=LTRIGGER;
    if(current[6])v|=RTRIGGER;
    if(current[14])v|=MENU_TOGGLE;
    *mask=v;
    return 1;
}

int ce_rev0_neo_sample_held(int fresh, unsigned *mask)
{
    if(!fresh)return ce_neo_held_from_pad(0,0,0,mask);
    /* Rev0 only, CRC32 83A9CDC8. No hardware read or state mutation.
     * Not callable until the native frontend sample lifecycle is qualified. */
    return ce_neo_held_from_pad((const volatile short *)0x441070,
                               *(const volatile int *)0x2c7c8c,1,mask);
}
