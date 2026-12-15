# Native 720p R02 — radar geometry candidate

Development base remains the original Rev0 retail XBE (TT01502A, 34903733.xbe, CRC32 83A9CDC8, title ID 5454000F). Rev1 is not the patch base.

## Static findings

The retail .text section contains 223 raw occurrences of the width address 0x2C090C, 219 of height 0x2C0908, and 53 of the pixel-aspect scalar 0x52A8EC. These are byte-pattern counts, not a complete disassembly or function inventory. They show why a blanket change to a screen-size global is unsafe.

The radar transform at VA 0xA0B12 uses a separate frontend-map branch (flag 0x440EA1); its gameplay path begins at 0xA0BB2. The latter computes an X span from height / 480 / pixel-aspect * 94 and a Y span from height / 480 * 85. In R01 at 1280x720 with pixel-aspect set to 1, this gives 141 x 127.5 pixels, before borders. The transform is called by eight candidate direct CALL instructions in the retail .text section. The 94.0f constant at 0x2B3D7C is referenced by exactly four raw address occurrences in .text, all checked as complete MULSS xmm0,[abs32] instructions:

| VA | File offset | Role |
| --- | --- | --- |
| 0xA0C00 | 0x90C00 | Gameplay radar coordinate transform (not frontend-map branch) |
| 0x11B341 | 0x10B341 | Radar rectangle calculation, first pass |
| 0x11B496 | 0x10B496 | Radar rectangle calculation, second pass |
| 0x11E8E0 | 0x10E8E0 | Additional radar-shaped rectangle consumer; exact role needs runtime qualification |

0x2B3A78 holds 85.0f. 0x2B3938 and 0x2B3990 hold 1/640 and 1/480. The two radar sprite candidates at 0xA19B2 and 0xA1AC2 use height-based scaling divided by the pixel-aspect scalar for their X size and height-based scaling for Y; these are not changed in R02. R01 already sets the pixel-aspect scalar to 1 for 720p. Do not globally replace that scalar.

Reference: reVC src/core/Radar.cpp, src/renderer/Hud.cpp, src/core/common.h (AltronMaxX/reVC). The Xbox radar dimensions differ from the reference constants, so do not transplant PC constants.

## Candidate

R02 builds directly from verified clean Rev0 through the R01 builder. It replaces the four exact MULSS instructions with CALLs to one 45-byte helper at 0x5D40F0 in the existing executable page. Only when both screen dimensions equal 1280x720 does the helper use 85 instead of 94; otherwise it replays the exact retail MULSS. It preserves EFLAGS, does not change other registers or allocate another page, and leaves the frontend-map transform and R01 video selection intact. The existing rim padding, left/bottom anchors and blip drawing logic are unchanged; qualify their alignment before further edits. Expected core span in R01 720p is now 127.5 x 127.5, not proof of a visually circular completed minimap. An interim per-draw branch is used to keep SD behavior unchanged; a cached per-mode geometry scalar is preferred for the final unified renderer.

- Test XBE: source/Tests/720p-R02-Radar/default.xbe
- Size: 3,072,000 bytes, CRC32 3F4D9A07.
- Rebuild: python tools/build_720p_r02_radar.py source/Rev0/34903733.xbe default.xbe
- Static checks: R01 identity, four exact instructions, constants, executable payload bounds, all 32 section digests, changed-byte allowlist, final CRC. Helper independently assembled and disassembled with GNU as/objdump. No emulator or hardware run. No save, asset, SCM or Rev1 edits.

## Qualification and subsequent work

First qualify R01 boot (including dashboard-disabled 720p fallback); R02 inherits R01's unresolved device creation and Bink paths. Then compare R01/R02 at the same output. Confirm radar mask, tiles, rim, north/player markers, mission blips, arrows, clipping, pause map and map legend, map interaction and overlay overlap. Check SD 480i/480p behavior unchanged, including PAL where available. Verify visual aspect on actual displays; the Xbox video flag alone does not prove sink support.

Decouple layout by semantic group: radar, top-right clock/health/armour/money/weapon/stars, centred/edge text and subtitles, aiming/crosshairs, menus, fullscreen fills, shaped effects, render-target sampling, FMVs, camera projection. Use physical aspect and pixel aspect independently. Fullscreen fills must remain full-screen; shapes retain physical proportions; anchors use the calibrated viewport/safe area. Avoid scaling scene output to fix a single HUD element. Keep retail SD fallback and independently validate all modes. Screen Calibration and a cached common geometry context remain planned, not implemented.

