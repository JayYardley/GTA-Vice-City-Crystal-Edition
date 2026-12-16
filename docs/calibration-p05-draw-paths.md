# Crystal calibration and P05 draw paths

Individual HUD positions must be adjustable. Preview and gameplay must use the same per-element offsets, anchors and scale rules. This is a runtime integration requirement. P05 (CRC32 588E8010, Rev0 title 5454000F) has CPU-tested geometry only. Live calibration of these paths and persistence are still pending. Recheck instructions against the target build before installing hooks.

## Coordinate rules

- Keep the active device dimensions (width 0x2C090C, height 0x2C0908) and video timing authoritative. Do not edit device parameters or EEPROM to move HUD elements.
- Use the existing aspect and pixel aspect at 0x52A8E8 and 0x52A8EC as mode inputs. P05 HD uses 16:9 and 1.0. Preserve SD anamorphic correction. Keep physical display aspect separately configurable. Avoid applying aspect correction twice.
- Preserve stock placement at neutral settings. Compute screen fit once, derive the independent HUD safe rectangle inside it, then resolve each element relative to its intended edge or centre. Apply its user X/Y offset once. Store signed offsets in resolution-independent units per output mode and aspect. Recompute on mode or setting changes. Never accumulate offsets on previously transformed coordinates.
- Use the same placement code in preview and actual draws. Keep text alignment, shadows, outlines, icons, angled overlays and clipping together. Avoid modifying shared float constants, allocating a framebuffer or parsing the INI per draw.
- Provide separate controls for radar, health, armour, weapon/ammo, wanted stars, clock, cash, mission timer, subtitles, vehicle and area names, mission results and records. Preview all groups together. Cancel restores the starting profile, Reset previews mode defaults and Apply commits only the active profile. Preserve unrelated INI settings.

## Rev0 virtual addresses

| Path | Integration notes |
| --- | --- |
| 0x175281 and 0x1DA09B | Initial screen rectangle and device call. P05 HD requests 1280x720 with flags 0x50 and samples 0x11. Keep independent of individual HUD offsets. |
| 0x182EF2 and 0x18021D | Menu rectangles use active dimensions. Apply screen fit consistently with focus and highlight geometry. Exclude HUD-only offsets. |
| 0x2B3990 and 0x2A9428 | Shared 1/480 scale and legacy 1.19 correction. Trace consumers and adjust local results. Neither is an individual position. |
| 0xA0B12 and 0xA0BB2 | Keep frontend map branch (0x440EA1) independent. Move gameplay radar centre, clipping, map, rim and blips together. Never change world coordinates. |
| 0xA0C00, 0x11B341, 0x11B496, 0x11E8E0 | P05 width adjustments. The last consumer needs visual identification. A 127.5 by 127.5 HD core span alone does not prove rim alignment. Inspect 0xA19B2 and 0xA1AC2 for blip scaling. Avoid adding offsets again to already transformed blips. |
| 0x1890BF to 0x189105, 0x189204 | Movie destination at raster height 720 is (160,0,960,720). Preserve source aspect under screen fit. Subtitle placement is independent. |
| 0x17662D and 0x176752 | BADFILE fallback device and centred 512 by 128 error graphic. Leave usable before profiles load. This is separate from movie playback. |

## Acceptance

Compare neutral and adjusted preview against gameplay at 480i, 480p, PAL and 720p, including 4:3, anamorphic and custom display aspects. Move one group on each axis and confirm unrelated groups remain still. Check spinning radar, edge blips, pause map, changing digit counts, multiline subtitles and angled banners. Verify cancel, reset, reboot persistence, mode isolation and external recovery. Measure free RAM and frame time on stock hardware. CPU checks stop before GPU device creation.
