#include "radar_mode.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void)
{
    unsigned hud,mode,out;
    for(hud=0;hud<2;hud++)for(mode=0;mode<3;mode++){
        out=99;assert(ce_radar_effective(hud,mode,&out));
        assert(out==(hud?mode:CE_RADAR_OFF));
        assert(ce_radar_cycle(ce_radar_cycle(mode,1),-1)==mode);
        assert(ce_radar_cycle(ce_radar_cycle(mode,-1),1)==mode);
        assert(ce_radar_cycle(mode,0)==mode);
    }
    out=99;assert(!ce_radar_effective(2,0,&out)&&out==99);
    assert(!ce_radar_effective(1,3,&out)&&out==99);
    assert(!ce_radar_effective(1,0,0)&&ce_radar_cycle(3,1)==3);
    assert(!strcmp(ce_radar_label(0),"Map & Blips"));
    assert(!strcmp(ce_radar_label(1),"Blips Only"));
    assert(!strcmp(ce_radar_label(2),"Off")&&!ce_radar_label(3));
    puts("PASS: HUD/radar policy, all six combinations, wrap and invalid values");
    return 0;
}
