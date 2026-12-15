#ifndef CE_RADAR_MODE_H
#define CE_RADAR_MODE_H
/* Logical values match the verified Rev0 draw branches. Wording is
 * Crystal's English UI, not a claim about every localized retail label.
 * Never write the saved preference to implement temporary HUD suppression. */
typedef enum { CE_RADAR_MAP_BLIPS=0, CE_RADAR_BLIPS_ONLY=1, CE_RADAR_OFF=2 } CE_RadarMode;
static inline int ce_radar_valid(unsigned mode){return mode<=CE_RADAR_OFF;}
static inline unsigned ce_radar_cycle(unsigned mode,int direction)
{
    if(!ce_radar_valid(mode))return mode;
    if(direction==1)return mode==CE_RADAR_OFF?CE_RADAR_MAP_BLIPS:mode+1;
    if(direction==-1)return mode==CE_RADAR_MAP_BLIPS?CE_RADAR_OFF:mode-1;
    return mode;
}
static inline const char *ce_radar_label(unsigned mode)
{
    switch(mode){
    case CE_RADAR_MAP_BLIPS:return "Map & Blips";
    case CE_RADAR_BLIPS_ONLY:return "Blips Only";
    case CE_RADAR_OFF:return "Off";
    default:return 0;
    }
}
/* Policy for a future qualified gameplay draw gate, not pause map or
 * calibration. Preserve all original context gates. No write or allocation. */
static inline int ce_radar_effective(unsigned hud,unsigned preference,unsigned *out)
{
    if(!out||hud>1||!ce_radar_valid(preference))return 0;
    *out=hud?preference:CE_RADAR_OFF;
    return 1;
}
#endif
