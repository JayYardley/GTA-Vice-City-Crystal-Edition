#include "neo_poll_fresh_rev0.h"
#include <assert.h>
#include <stdio.h>

static void ready(CE_NeoPollFresh *s, unsigned epoch)
{
    ce_neo_poll_begin(s,epoch,5);
    ce_neo_poll_read(s,epoch,0,0);
    ce_neo_poll_read(s,epoch,2,0);
    ce_neo_poll_finish(s,epoch,5,0,1,1);
}

int main(void)
{
    CE_NeoPollFresh s={0};
    unsigned m, epoch=1;
    assert(!ce_neo_poll_take(&s,epoch));
    for(m=1;m<16;m++){
        unsigned p;
        ce_neo_poll_begin(&s,epoch,m);
        for(p=0;p<4;p++)if(m&(1u<<p))ce_neo_poll_read(&s,epoch,p,0);
        ce_neo_poll_finish(&s,epoch,m,0,1,1);
        assert(ce_neo_poll_take(&s,epoch));
        assert(!ce_neo_poll_take(&s,epoch++));
    }
    ce_neo_poll_begin(&s,epoch,0);
    ce_neo_poll_finish(&s,epoch,0,0,1,1);
    assert(!ce_neo_poll_take(&s,epoch));
    ce_neo_poll_begin(&s,epoch,17);
    ce_neo_poll_read(&s,epoch,0,0);
    ce_neo_poll_finish(&s,epoch,1,0,1,1);
    assert(!ce_neo_poll_take(&s,epoch));
    ce_neo_poll_begin(&s,epoch,3);
    ce_neo_poll_read(&s,epoch,0,0);
    ce_neo_poll_read(&s,epoch,1,1167);
    ce_neo_poll_finish(&s,epoch,3,0,1,1);
    assert(!ce_neo_poll_take(&s,epoch));
    ce_neo_poll_begin(&s,epoch,1);
    ce_neo_poll_read(&s,epoch,0,0);
    ce_neo_poll_read(&s,epoch,0,0);
    ce_neo_poll_finish(&s,epoch,1,0,1,1);
    assert(!ce_neo_poll_take(&s,epoch));
    ce_neo_poll_begin(&s,epoch,1);
    ce_neo_poll_read(&s,epoch,4,0);
    ce_neo_poll_finish(&s,epoch,1,0,1,1);
    assert(!ce_neo_poll_take(&s,epoch));
    ce_neo_poll_begin(&s,epoch,1);
    ce_neo_poll_read(&s,epoch,1,0);
    ce_neo_poll_finish(&s,epoch,1,0,1,1);
    assert(!ce_neo_poll_take(&s,epoch));
    ce_neo_poll_begin(&s,epoch,3);
    ce_neo_poll_read(&s,epoch,0,0);
    ce_neo_poll_finish(&s,epoch,3,0,1,1);
    assert(!ce_neo_poll_take(&s,epoch));
    for(m=0;m<8;m++){
        ce_neo_poll_begin(&s,epoch,1);
        ce_neo_poll_read(&s,epoch,0,0);
        ce_neo_poll_finish(&s,epoch,1,m&1,m&2,m&4);
        assert(ce_neo_poll_take(&s,epoch)==(m==6));
    }
    ce_neo_poll_begin(&s,epoch,1);
    ce_neo_poll_read(&s,epoch,0,0);
    ce_neo_poll_finish(&s,epoch,3,0,1,1);
    assert(!ce_neo_poll_take(&s,epoch));
    ce_neo_poll_begin(&s,epoch,1);
    ce_neo_poll_read(&s,epoch+1,0,0);
    ce_neo_poll_finish(&s,epoch,1,0,1,1);
    assert(!ce_neo_poll_take(&s,epoch));
    ce_neo_poll_begin(&s,epoch,1);
    ce_neo_poll_read(&s,epoch,0,0);
    ce_neo_poll_finish(&s,epoch+1,1,0,1,1);
    assert(!ce_neo_poll_take(&s,epoch));
    ready(&s,epoch);
    assert(!ce_neo_poll_take(&s,epoch+1));
    assert(!ce_neo_poll_take(&s,epoch));
    ready(&s,epoch);
    ce_neo_poll_finish(&s,epoch,5,0,1,1);
    assert(!ce_neo_poll_take(&s,epoch));
    ready(&s,epoch);
    ce_neo_poll_begin(&s,epoch+1,1);
    assert(!ce_neo_poll_take(&s,epoch));
    ready(&s,epoch);
    ce_neo_poll_invalidate(&s);
    assert(!ce_neo_poll_take(&s,epoch));
    ready(&s,~0u);
    assert(ce_neo_poll_take(&s,~0u));
    ready(&s,0);
    assert(ce_neo_poll_take(&s,0));
    printf("PASS: freshness, all port masks, errors, topology, epoch, one-shot; %zu bytes state\n",sizeof(s));
    return 0;
}
