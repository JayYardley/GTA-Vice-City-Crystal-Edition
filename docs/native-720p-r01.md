# Native 720p — R01

Experimental Rev0 boot candidate; not a release or hardware-qualified build.

- Base: source/Rev0/34903733.xbe, CRC32 83A9CDC8.
- Private test executable: source/Tests/720p-R01/default.xbe, CRC32 EFEAA4EF, 3,072,000 bytes.
- Rebuild: `python tools/build_720p_r01.py source/Rev0/34903733.xbe default.xbe`.
- Original section digests verified (31); output digests verified (32). Four exact-byte guarded JMPs, new 227-byte executable payload, 4 KiB page. No retail source files changed.

## Verified Rev0 map

| VA | File offset | Finding |
| --- | --- | --- |
| 0x1937FD | 0x1837FD | XGetVideoFlags: low-word XAPI flags, includes bit 2 for 720p |
| 0x17518B | 0x16518B | Startup capability query; original 480p path tests 0x08 |
| 0x1750C7 | 0x1650C7 | Retail mode enumeration hardcodes 640x480 |
| 0x175114 | 0x165114 | Selected-mode dimensions hardcoded to 640x480 |
| 0x175201 | 0x165201 | Multisample parameter 0x1021 (2x) |
| 0x1809EE | 0x1709EE | Aspect/pixel-aspect mode selector |
| 0x2C090C / 0x2C0908 | globals | Screen width/height |
| 0x3C70F4 / 0x3C70F8 | globals | Secondary mode dimensions |
| 0x3D0050 | global | Legacy 720x480 widescreen-specific branch flag (inferred) |
| 0x52A8E8 / 0x52A8EC | globals | Display aspect and pixel aspect correction (inferred) |

Native 720p records already exist at file offsets 0x282300 and 0x28251C (12-byte records; dimensions at +4). Keep the SDK mode table untouched. On XGetVideoFlags bit 0x02, request 1280x720 with 0x50 progressive+widescreen, select existing widescreen aspect (16:9), override the legacy 1.19 correction to 1.0 and clear the 720x480-only marker. Preserve original lower-resolution branch if 720p is unavailable. No multisampling in HD (0x0011), retail 2x remains in SD. D24S8 retained until stencil usage is understood. Bink/secondary startup device path at VA 0x17662D still requests 640x480; intentionally untouched pending testing.

## Qualification

Use stock 64 MB hardware with component/720p enabled, preferably with saves backed up. Test boot logos, menu, new game, pause, gameplay, map, radar, cutscenes, rain and effects, then disable 720p in dashboard to test the retail fallback. Capture actual output mode, failure stage, FPS and free memory if available. Do not use valuable saves for the initial test. No CrystalHD.ini, overlay, save migration, mod support or frame-rate modifications in R01.

Lessons from Gladiator: preserve native mode table; use progressive+widescreen flags; investigate D16 and heap reduction separately if memory insufficient. Lessons from Steel Battalion: separate mode, aspect, viewport, UI and effect fixes; retain original timing; do not blindly expand every render target. Reference reVC for semantic names and compare to retail code. The exact square-pixel HUD behavior, menu geometry, other render targets, device creation success and 480p fallback remain unqualified on hardware. 720p video capability detection is not proof of a successful device creation.

