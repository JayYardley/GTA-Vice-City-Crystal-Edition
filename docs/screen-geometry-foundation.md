# Screen geometry foundation (post-R02)

Status: native C implementation, host-tested, 32-bit freestanding object compiled. Not injected into the retail XBE. R02 remains the current executable candidate. No save changes or new framebuffer allocations.

## Retail audit

Clean Rev0 34903733.xbe downloaded through the repository connection: 3,067,904 bytes, CRC32 83A9CDC8. The following findings come from its instructions and import thunk, not a PC reVC transplant.

- XGetVideoFlags at 0x1937FD queries EEPROM XC_VIDEO, shifts the value right 16, masks 0x5F, and clears flags 0x0E on failed eligibility. At 0x19382B it calls 0x194BBE, which dereferences the import at 0x28E0B4 (ordinal 356, HalBootSMCVideoMode). Only SMC mode 1 reaches the second check. At 0x193833 it calls 0x19438A (factory AV-region query, byte result), and region 3 also clears HD flags. Thus the retail R01 call already gates 720p on dashboard enable, boot HDTV pack detection and region; do not redundantly patch this query. This is not a live sink-capability query. The retail lower-resolution path is unchanged when 720p is not selected.
- Startup at 0x17513D sets width/height and presentation flags before calling the event dispatcher 0x131744 with event 0x18 at 0x175208, then event 0x15 at 0x17521D. Event 0x18 enters 0x8FCB4, calls 0x8DD4F and 0x1318D4. Event 0x15 enters 0x8FC77 and calls 0x8EEE8. Failure of event 0x15 follows the retail event 0x19 cleanup call at 0x17522B and exits. Do not blindly jump back to startup or retry renderer creation until ownership and teardown are mapped. Dashboard-disabled fallback is distinct from failed-HD-device recovery.
- The 720x480 legacy marker at 0x3D0050 has 35 raw address occurrences in the primary .text section, including the writer. 17 representative HUD/text candidates begin at 0x118AB3, 0x1191BC, 0x1194B0, 0x119963, 0x119C5D, 0x119D5F, 0x119E30, 0x11A6DB, 0x11A925, 0x11A9EC, 0x11AC47, 0x11AD4C, 0x11AE35, 0x11B056, 0x11B137, 0x11C814, 0x11C95E. These are exact instruction candidates, not proven semantic function labels. They conditionally compute width/height-dependent factors and separately use pixel aspect 0x52A8EC or width/height scale constants. For example, 0x118AB3 and 0x119C5D share the same shape-scale instruction sequence, while 0x119D5F and 0x119E30 use width-derived placement. No blanket global replacement; identify each HUD semantic group before wiring its consumer. A change to the marker would affect non-HUD consumers too.
- 720p R02 radar is a candidate only; confirm the retail intended mask/shape before promoting it to a final correction.

References: https://xboxdevwiki.net/AV_Cables (SMC mode vs kernel AV-pack constants), https://xboxdevwiki.net/Operating_System (ordinal 356), https://xboxdevwiki.net/EEPROM (video flag bits).

## Geometry implementation

The native screen_geometry module distinguishes output timing/raster dimensions, physical display aspect, a calibrated logical scene rectangle, clipped visible bounds and independent HUD anchor bounds. Physical pixel aspect = display aspect * output height / output width; scene aspect = display aspect * horizontal scale / vertical scale. Shape units use visible height / 480 and compensate X for non-square pixels. Anchor positions are separate from shape scale. No new framebuffer, heap allocation, persistent globals, SDK imports or per-frame calibration recomputation is required. Cache the 64-byte result on mode/profile changes; call sites can consume its values.

The first implementation deliberately limits scales to 25–200%, per-side HUD insets to 0–45%, and physical aspect to 1:4–8:1; these are provisional validation bounds, not yet final menu policy. Aspect lock uses horizontal scale on both axes. A logical scene rectangle may exceed the output; never pass it as-is to D3D SetViewport. The visible rectangle is clipped for anchors, not a substitute for projection or scissor implementation. Actual analogue pixel proportions and visible overscan must be calibrated on hardware. The 1080-line arithmetic case is not permission to select 1080i. Invalid inputs leave the previous output untouched.

## Reproduction

From tools/native:
```sh
cc -std=c99 -Wall -Wextra -Werror -O2 screen_geometry.c test_screen_geometry.c -lm -o test_geometry
./test_geometry
cc -m32 -ffreestanding -fno-stack-protector -fno-pic -O2 -c screen_geometry.c -o screen_geometry.o
size screen_geometry.o
```
Observed host result: 11 raster/aspect combinations passed, including SD, anamorphic SD, PAL raster arithmetic, 720p and custom displays; also independent HUD insets, locked/unlocked scale, 120% overscan, offset and invalid input rejection. Freestanding 32-bit object compiled (1043 bytes reported by size as text, including any read-only/unwind sections; no data or BSS). No Xbox ABI/linking or hardware validation yet.

Next: qualify R02 on stock hardware; identify individual HUD consumers and verify their anchor/shape semantics before integration. Maintain the exact SD retail path until calibrated profiles are intentionally enabled. Camera projection, live calibration grid/menu, persistence, device failure recovery and physical mode verification remain unimplemented.
