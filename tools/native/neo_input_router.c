#include "neo_input_router.h"

enum { MASK=0x1ff, HELD_MASK=0x3ff, UP=1, DOWN=2, LEFT=4, RIGHT=8,
       SELECT=16, BACK=32, X=64, RTRIGGER=256 };
int ce_neo_begin(CE_NeoRouter *r)
{
    if(!r || r->phase!=CE_NEO_FREE)return 0;
    r->phase=CE_NEO_ENTER_RELEASE;return 1;
}
int ce_neo_request_exit(CE_NeoRouter *r)
{
    if(!r || r->phase!=CE_NEO_ACTIVE)return 0;
    r->phase=CE_NEO_EXIT_RELEASE;return 1;
}
void ce_neo_abort(CE_NeoRouter *r){if(r)r->phase=CE_NEO_FREE;}
CE_NeoResult ce_neo_poll(CE_NeoRouter *r,unsigned captured,unsigned held,
                        int held_valid,CE_Input *out)
{
    unsigned v;
    if(!r || r->phase==CE_NEO_FREE)return CE_NEO_NONE;
    captured&=MASK; held&=HELD_MASK;
    if(r->phase==CE_NEO_ENTER_RELEASE || r->phase==CE_NEO_EXIT_RELEASE){
        if(!held_valid || captured || held)return CE_NEO_NONE;
        if(r->phase==CE_NEO_EXIT_RELEASE){
            r->phase=CE_NEO_FREE;return CE_NEO_RELEASE_OWNER;
        }
        r->phase=CE_NEO_ACTIVE;return CE_NEO_NONE;
    }
    if(r->phase!=CE_NEO_ACTIVE || !held_valid || !out)return CE_NEO_NONE;
    if(captured&BACK)*out=CE_BACK;
    else if(captured&SELECT)*out=CE_SELECT;
    else if(captured&X)*out=CE_TOGGLE_OVERLAY;
    else if(captured&RTRIGGER)*out=CE_MOVE_OVERLAY;
    else if((v=captured&(UP|DOWN))==UP)*out=CE_UP;
    else if(v==DOWN)*out=CE_DOWN;
    else if((v=captured&(LEFT|RIGHT))==LEFT)*out=CE_LEFT;
    else if(v==RIGHT)*out=CE_RIGHT;
    else return CE_NEO_NONE;
    return CE_NEO_ACTION;
}
