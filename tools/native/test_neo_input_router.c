#include "neo_input_router.h"
#include <assert.h>
#include <stdio.h>
int main(void)
{
    CE_NeoRouter r={CE_NEO_FREE}; CE_Input a=CE_UP;
    assert(ce_neo_poll(&r,16,0,1,&a)==CE_NEO_NONE);
    assert(ce_neo_begin(&r));assert(!ce_neo_begin(&r));
    assert(ce_neo_poll(&r,0,512,1,&a)==CE_NEO_NONE && r.phase==CE_NEO_ENTER_RELEASE);
    assert(ce_neo_poll(&r,16,16,1,&a)==CE_NEO_NONE);
    assert(ce_neo_poll(&r,0,16,1,&a)==CE_NEO_NONE);
    assert(ce_neo_poll(&r,0,0,0,&a)==CE_NEO_NONE);
    assert(ce_neo_poll(&r,16,0,1,&a)==CE_NEO_NONE);
    assert(ce_neo_poll(&r,0,0,1,&a)==CE_NEO_NONE);
    assert(r.phase==CE_NEO_ACTIVE);
    { const unsigned bits[]={1,2,4,8,16,32,64,256};
      const CE_Input expected[]={CE_UP,CE_DOWN,CE_LEFT,CE_RIGHT,CE_SELECT,CE_BACK,CE_TOGGLE_OVERLAY,CE_MOVE_OVERLAY};
      unsigned i;
      for(i=0;i<8;i++){
        assert(ce_neo_poll(&r,bits[i],0,0,&a)==CE_NEO_NONE);
        assert(ce_neo_poll(&r,bits[i],bits[i],1,&a)==CE_NEO_ACTION);
        assert(a==expected[i]);
      }
    }
    assert(ce_neo_poll(&r,3,3,1,&a)==CE_NEO_NONE);
    assert(ce_neo_poll(&r,12,12,1,&a)==CE_NEO_NONE);
    assert(ce_neo_poll(&r,128,128,1,&a)==CE_NEO_NONE);
    assert(ce_neo_poll(&r,48|1,48|1,1,&a)==CE_NEO_ACTION && a==CE_BACK);
    assert(ce_neo_poll(&r,17,17,1,&a)==CE_NEO_ACTION && a==CE_SELECT);
    assert(ce_neo_poll(&r,4,4,1,&a)==CE_NEO_ACTION && a==CE_LEFT);
    assert(ce_neo_poll(&r,4,4,1,&a)==CE_NEO_ACTION && a==CE_LEFT);
    assert(ce_neo_poll(&r,512,512,1,&a)==CE_NEO_NONE);
    assert(ce_neo_request_exit(&r));
    assert(ce_neo_poll(&r,0,512,1,&a)==CE_NEO_NONE && r.phase==CE_NEO_EXIT_RELEASE);
    assert(ce_neo_poll(&r,32,32,1,&a)==CE_NEO_NONE);
    assert(ce_neo_poll(&r,0,32,1,&a)==CE_NEO_NONE);
    assert(ce_neo_poll(&r,0,0,0,&a)==CE_NEO_NONE);
    assert(ce_neo_poll(&r,32,0,1,&a)==CE_NEO_NONE);
    assert(ce_neo_poll(&r,0,0,1,&a)==CE_NEO_RELEASE_OWNER);
    assert(r.phase==CE_NEO_FREE);
    assert(ce_neo_begin(&r)); ce_neo_abort(&r);
    assert(r.phase==CE_NEO_FREE);
    puts("PASS: neutral entry/exit, action mapping, precedence, conflicts, repeat and abort");
    return 0;
}
