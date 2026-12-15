#include "neo_camera_rev0.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define CAM 0x123400u
#define RASTER 0x567800u
#define RES 0x234500u
static struct {unsigned address,value;} words[]={
    {0x5a4b68,0x2b2690},{0x5a4b6c,RES},{0x5a4bb4,0x101},
    {0x5ac2c0,1},{0x5ac2e0,2},{0x5ac2e4,3},{0x5ac2e8,4},{0x5ac2f0,5},
    {0x3c70e8,CAM},{0x5aacd4,CAM},{CAM+0x60,RASTER},
    {RASTER+0x0c,1280},{RASTER+0x10,720},{0x2c0908,1280},{0x2c090c,720},
    {0x5ac2d8,0x3e800000},{CAM+0x80,0x3f000000}
};
static unsigned reads,fail_address,change_address,change_count;
static int read32(void *ctx,unsigned address,unsigned *out){
    unsigned i;(void)ctx;reads++;
    if(address==fail_address)return 0;
    for(i=0;i<sizeof(words)/sizeof(words[0]);i++)if(words[i].address==address){
        *out=words[i].value;
        if(address==change_address&&++change_count>1)*out=0;
        return 1;
    }
    return 0;
}
static CE_NeoCameraProof proof={0x5a4b68,0x5a4b68,RES,1280,720};
static CE_NeoCameraSample sample;
static void reject(void){CE_NeoCameraSample before={111,222,3,4};sample=before;
    assert(!ce_rev0_camera_capture(read32,0,&proof,&sample));
    assert(!memcmp(&sample,&before,sizeof(sample)));
}
static void bad(unsigned i,unsigned value){unsigned old=words[i].value;words[i].value=value;reject();words[i].value=old;}
int main(void){unsigned i;
    assert(ce_rev0_camera_capture(read32,0,&proof,&sample));
    assert(sample.width==1280&&sample.height==720&&sample.z==.25f&&sample.rhw==2);
    proof.top=0;reads=0;reject();assert(!reads);proof.top=proof.owner;
    proof.width=640;reject();proof.width=1280;
    for(i=0;i<sizeof(words)/sizeof(words[0]);i++){fail_address=words[i].address;reject();}
    fail_address=0;
    bad(0,0);bad(1,1);bad(2,0x100);
    for(i=3;i<=7;i++)bad(i,0);
    bad(8,1);bad(8,0xffffff80u);bad(9,0);bad(10,1);bad(11,640);bad(12,480);bad(13,640);bad(14,480);
    bad(15,0x7fc00000);bad(15,0x3f800001);bad(16,0);bad(16,0x7f800000);bad(16,0xbf800000);
    change_address=0x5aacd4;change_count=0;reject();change_address=0;
    words[11].value=words[13].value=proof.width=640;
    words[12].value=words[14].value=proof.height=480;
    assert(ce_rev0_camera_capture(read32,0,&proof,&sample)&&sample.width==640&&sample.height==480);
    puts("PASS: camera identity, owner/resource, raster and depth, failed reads, stale context, unchanged output, SD/HD");return 0;
}
