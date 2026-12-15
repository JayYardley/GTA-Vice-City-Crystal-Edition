# Screen calibration: factory profiles and boot contract

Status: factory profile and independent menu-safe geometry implemented as native
C, host-tested and compiled as a freestanding 32-bit object. Not yet linked
or injected into the retail XBE. R02 remains unchanged.

## Automatic starting point

Calibration is a fine adjustment, not the means of making the game usable.
Derive a complete factory profile from the confirmed active presentation at
boot. Dashboard/EEPROM flags, AV pack and region constrain mode eligibility;
they are not a measurement of a TV's physical aspect or overscan. Select
the permitted mode, then use the actual selected timing, coordinate raster
and effective SD anamorphic setting, not merely the highest enabled flag.
See screen-geometry-foundation.md for the audited retail startup path.

| Timing | Default display aspect | Scene scale X/Y | HUD and menu inset per edge |
| --- | --- | --- | --- |
| 480i 60 Hz (NTSC / PAL60) | 4:3 or 16:9 | 100% | 5% |
| 576i 50 Hz (PAL) | 4:3 or 16:9 | 100% | 5% |
| 480p 60 Hz | 4:3 or 16:9 | 100% | 3% |
| 720p 60 Hz | 16:9 | 100% | 2% |
| 1080i 60 Hz (experimental) | 16:9 | 100% | 3% |

These provisional insets are conservative anchor targets, not measured
overscan and not extra shrinkage of the scene. Do not add a second safe
margin to retail elements whose original positions already account for it.
Retain the original art, relative layout and intentional spacing; map each
element's authored offsets once into the corresponding coordinate system.
Default offsets are zero and aspect lock is enabled. HD signal timing
defaults to 16:9; explicit physical display overrides remain supported.
SD anamorphic mode comes from the effective presentation, not dimensions
alone. A 576-line output timing does not imply every internal surface has
576 lines; pass the actual coordinate raster to geometry. Experimental
1080i must never be selected automatically; its preset provides arithmetic
only, not permission to use that mode. No EEPROM writes.

## Consumer contract

- Scene/camera: use calibrated logical scene and physical scene aspect;
  keep camera/FOV correction separate from HUD inset. Never submit an
  out-of-bounds logical rectangle directly as a D3D viewport.
- HUD: map radar, clock, money, weapon/ammo, health, armour, stars and
  other edge-anchored indicators into HUD bounds with physically corrected
  shape units. Use original relative spacing. Radar mask, tiles, rim and
  blips must share the same transform. Preserve reticle/aim alignment to
  the actual projected scene, not an independent HUD offset.
- Text: preserve authored alignment; edge notifications and subtitles
  use appropriate safe anchors, central messages stay centered, and
  glyph proportions account for pixel aspect.
- Menus and pause/map/calibration UI: use the menu-safe rectangle derived
  from the calibrated visible scene and mode defaults. It does not change
  when HUD-only insets change. Fit authored backgrounds with their own
  aspect and preserve input/hit-test mapping.
- Full-output clears, fades, and coverage masks cover the full output;
  do not inset them like HUD elements. Distinguish physical shape effects,
  scene-projected effects, offscreen surface sampling and FMV content
  fitting from fullscreen coverage; no blanket resolution substitution.

These are integration requirements, not evidence that these retail
consumers are already hooked.

## Configuration and recovery (integration pending)

Key profiles by confirmed timing (including refresh/interlace), actual
coordinate raster and effective physical aspect; retain video standard
as a discriminator where needed for PAL60/NTSC. Keep custom aspect
profiles distinct from automatic 4:3 and 16:9. First boot and missing
profiles use factory defaults immediately. Existing valid saved
adjustments take priority; fill missing fields from that profile's
factory values. Malformed input must fall back in memory without
rewriting the user's file. No automatic copying of geometry between
different modes. Reset affects only the current profile and preserves its
chosen physical aspect. Cancel restores the exact pre-preview profile;
Apply persists only validated settings. Safe external recovery must be
available even if the selected calibration is unusable.

The user's INI schema is still pending, so no keys or persistence
format are imposed here. Use the embedded-default plan already documented
in title-storage-and-config-plan.md. Cache geometry and menu bounds on
mode/profile changes, not every frame. If device creation fails, do not
assume the requested mode succeeded; use a verified fallback/cleanup path.
The retail default remains unchanged until qualified mode hooks and
individual rendering consumers are available.

## Verification

From tools/native:

```sh
cc -std=c99 -Wall -Wextra -Werror -O2 screen_geometry.c screen_defaults.c test_screen_defaults.c -lm -o test_defaults
./test_defaults
cc -m32 -ffreestanding -fno-stack-protector -fno-pic -Wall -Wextra -Werror -O2 -c screen_defaults.c -o screen_defaults.o
size screen_defaults.o
```

Observed: 13 mode/aspect profiles passed (including custom 5:4, 16:10,
21:9 and 32:9), menu independence, centered HUD coordinates, calibration
changes and invalid-input rejection. The 32-bit object reports 883 bytes
of text including any read-only/unwind sections, no data or BSS.
This is not a measurement of the final XBE or runtime frame cost.
No emulator or stock-hardware execution; overscan and the consumer
integration remain to be verified. No XBE or saves modified.
