# Crystal Config — native frontend and calibration controller

> **Updated menu layout (2026-12-16):** [Display slot reuse and HUD/radar policy](neo-display-slot-reuse.md) supersedes the earlier extra-row approach. Preserve the original functions, but move HUD Mode to the old Radar slot and Radar Mode into Crystal Config.

Status: source implementation and host tests; retail menu/asset audit.
No injected menu entry, no XBE build, no emulator or hardware claim.

## Required route

Main menu settings -> Crystal Config -> Screen Calibration.
Use the native Xbox Neo frontend, keep existing options intact, and return
to the exact parent selection. The new page will also be useful from
pause settings if the same safe frontend lifecycle is verified there.
Do not launch a second executable. Crystal Config is the user's chosen
label, replacing the earlier generic HD Patch Config label in the UI.

Calibration is optional fine adjustment for an unusual screen, not the
mechanism for correcting the game's HUD/camera/menu/rendering bugs.
Open it in the **exact currently active video mode and layout**, including
previous personal calibration, regardless of EEPROM flags for other modes.
Do not reselect a resolution, invoke device reset, or substitute factory
values on entry. Only explicit Reset previews mode-specific defaults.
The host must know the confirmed active mode and pass the live profile,
not guess it from the requested mode. Keep the configuration controls
reachable in an uncalibrated safe navigation layer even if the preview
is moved or scaled substantially. Cancel returns to the original layout.
The host must abort a session on a true presentation-mode transition and
discard its preview rather than apply an old raster to a new device.

## Retail Rev0 frontend evidence

Downloaded clean 34903733.xbe via the repo connection, verified size
3,067,904 and CRC32 83A9CDC8. All code addresses below are Rev0 VAs.
The old PC-like menu table begins at file 0x2BCE78 / VA 0x2C0B98.
Records have stride 226 (0xE2), ten header bytes and twelve 18-byte
item slots. Page 27 is Options at file 0x2BE64E / VA 0x2C236E,
with FEO_CON, FEO_AUD, FEO_DIS, FEO_LAN, FET_PS, FEDS_TB and spare
slots. Page 29 is the old start menu and page 32 the old pause menu.
However the table contains mouse and skin options. A raw 32-bit operand
scan found no exact table-base references in the primary .text section;
this is not proof it is unreachable, but it cannot be assumed to be the
active Xbox frontend. VA 0x2C0B90 is a nearby unrelated global (not
the table base). Do not patch the spare PC-style slot on this evidence.

Extracted neo/UserInterface/models/R3_Menu.anm from source/Rev0/neo.zip:
579,160 bytes, CRC32 DD278B55 (matches ZIP record). It has authored
animation/event names and selection states, including:

| Asset offset | Name |
| --- | --- |
| 0x180 | EVENT_StartAudio |
| 0x1B3 | EVENT_StartMain |
| 0x295 | EVENT_StartDisplay |
| 0x2F6 | EVENT_StartControls |
| 0x7C1 | EVENT_EndMenu |
| 0x9C6 | btVirtualAudio |
| 0xA1B | btVirtualDisplay |
| 0xF02 | DisplayStart |
| 0xF1B | BrightnessSelected |
| 0xF3A | TrailsSelected |
| 0xF55 | SubtitlesSelected |
| 0xF73 | RadarSelected |
| 0xF8D | HudSelected |

The same event and virtual-button names are present in the XBE.
The menu filename at VA 0x2B27D4 has an operand at 0x186F0E,
inside the Neo frontend loading path; R3_MenuSave.anm at 0x2B27C4
is referenced separately at 0x186F1E. The following event names
are passed to the same lookup routine in the sequence beginning
around 0x1845E8, along with a destination global. The corresponding
dispatch comparisons use those globals later in the same code area.

| Name | String VA | Name operand VA | ID destination | Comparison operand |
| --- | --- | --- | --- | --- |
| EVENT_StartControls | 0x2B2D04 | 0x184647 | 0x3D0064 | 0x184C49 |
| EVENT_StartAudio | 0x2B2CF0 | 0x18465A | 0x3D0068 | 0x184C32 |
| EVENT_StartDisplay | 0x2B2CDC | 0x18466D | 0x3D006C | 0x184C60 |
| EVENT_StartMain | 0x2B2CCC | 0x184680 | 0x3D0070 | 0x184BAC |
| EVENT_EndMenu | 0x2B2C70 | 0x1846CF | 0x3D0080 | 0x184A56 |
| EVENT_DoChangeBrightness | 0x2B2B40 | 0x1847D2 | 0x3D00B4 | 0x184B03 |
| EVENT_DoChangeHud | 0x2B2B00 | 0x18480B | 0x3D00C0 | 0x184AB8 |

Virtual-button lookup operands: btVirtualDisplay at 0x1830BE,
btVirtualAudio at 0x1830AC, btVirtualControls at 0x18309A.
Selection-object paths include /HudSelection/ (operand 0x184293),
/RadarSelection/ (0x184278), /TrailsSelection/ (0x184113), and
/SubtitlesSelection/ (0x1840F8). These are exact string-reference and
ID-comparison locations, not safe detour sites or proved signatures.
The native menu uses Neo/RW authored states, not a simple assumed
PC page table. Adding a new selectable item requires qualifying a new
node/state or a compatible native injected overlay and its input focus.
Prefer an in-memory extension using XBE-owned strings/state, keeping
retail assets unchanged; do not steal the Display/Controls item,
overwrite existing events, or claim a button works on the basis of
the dormant-looking table.

## Controller and guides (implemented)

tools/native/crystal_config.c/h implements two logical pages with
labels and a single selected row. Up/down navigates, left/right adjusts,
select enters/toggles/executes, and back cancels or exits. These are
semantic actions, not yet Xbox controller bindings. The host retains
ownership of controller edge/repeat events and native menu focus.
The calibration rows are horizontal/vertical scale, X/Y position,
independent HUD margins, aspect lock, display aspect, Reset, Apply
and Cancel. Provisional increments are 1% scale, 1 output pixel
position, 0.5 percentage points HUD margin, and 0.01 aspect; direct
custom aspect entry is also exposed. Reset preserves the preview's
chosen physical aspect and the actual raster/timing; it is reversible
until Apply. A subsequent screen transition cannot reuse an old preview.

The controller snapshots the active profile, validates every preview
and caches derived geometry/menu bounds. Opening the panel does not
change geometry. Apply issues a request; host acknowledgment of
successful acceptance/persistence advances the snapshot. Failure keeps
the preview open; Cancel returns the exact snapshot. No INI writer is
implemented until the agreed configuration schema and safe storage hook
are available.

The guide producer emits clipped line primitives for output border,
scene edges, quarter grid, four L-shaped corners, HUD safe outline and
a 32-segment physically round reference circle. It only runs while the
calibration panel is active, uses the current output raster, and has
no heap, SDK dependency or extra render targets. A native draw adapter
must give each guide type appropriate styling, use the existing
frontend device/primitive path and preserve render state. The controls
need fixed safe anchoring and an unambiguous single active-row highlight;
guide coordinates and control coordinates must remain separate.

## Tests and integration

From tools/native:
```sh
cc -std=c99 -Wall -Wextra -Werror -O2 screen_geometry.c screen_defaults.c crystal_config.c test_crystal_config.c -lm -o test_crystal_config
./test_crystal_config
cc -m32 -ffreestanding -fno-stack-protector -fno-pic -O2 -Wall -Wextra -Werror -c crystal_config.c -o crystal_config.o
size crystal_config.o
nm -u crystal_config.o
```

Observed: nine active-presentation cases passed, including 480i 4:3
and anamorphic widescreen, 576i 4:3/wide, 480p 4:3/wide, 720p,
1080i arithmetic only, and 32:9. Tests verify exact entry/cancel
snapshots, navigation, scaling above 100%, guide clipping and
physical circle proportions, reset, failed/successful apply acknowledgment
and invalidation. Freestanding 32-bit compilation passed; size reports
5,548 bytes of text/readonly/unwind sections and zero data/BSS.
Only unresolved symbols are ce_factory_profile, ce_geometry and
ce_menu_bounds from existing native modules. No final XBE RAM or frame
time measurement is implied.

Next integration gate: disassemble and qualify the Neo button/state
registration and event dispatch contracts, establish safe text/line
render and semantic controller hooks, add the genuine Crystal Config
entry to the native settings navigation, and route its Screen Calibration
item into this controller. Test return selection, native audio/focus,
live guide drawing and per-mode default layout on stock hardware.
R02 remains unchanged; no binary, EEPROM, save or asset writes.

## Compact calibration overlay (source revision)

The editor uses a dedicated safe output-space navigation layer rather than
following the scene or HUD being edited. Default panel: top-left, 234 x 141
physical reference units at 480 lines (about 37% of a 4:3 raster's width and
29% of its height; 27% width at 16:9), five visible rows, single highlighted
selection, scrollbar, and 184/255 straight background alpha (~72% opacity).
The panel is scaled down proportionally if the physical safe width/height
requires it. Labels/values are opaque for CRT readability. Only the panel
background is translucent, not the whole calibration preview.

Up/down scrolls the logical row list, including wraparound. The semantic
CE_MOVE_OVERLAY action cycles the four safe corners and CE_TOGGLE_OVERLAY
hides/restores the panel while leaving the guides visible. No adjustment or
selection is accepted while hidden; Back still restores the entry snapshot.
These actions are not mapped to Xbox buttons yet. The host must redraw on
focus/overlay changes even when CE_NO_CHANGE indicates unchanged geometry.
The overlay is based on factory safe margins and entry pixel aspect, not
on calibration offsets, HUD margins or the aspect currently being edited.
Re-entering starts in the top-left with the first row selected. The layout
is fixed in output coordinates throughout that editing session. The panel
metadata adds no textures, render targets, heap allocations or saved keys;
the future native adapter must blend its background with the existing
frontend draw path, preserve GPU state, and keep text/selection readable on
interlaced output. Actual controller bindings and extreme-aspect text fit
need hardware qualification; do not claim all per-element HUD editing is
implemented. Reuse this scrolling/overlay contract for the later element
selector after retail element bindings are qualified.

The host SVG preview now consumes the actual overlay state and layout; its
font and color treatment are illustrative, not a verified Xbox capture.
Build with the existing three geometry/controller sources and
preview_calibration.c. Optional second arguments: guides, last, hidden,
right. The expanded controller tests cover scroll wrapping, focus staying
visible, safe corners, hidden input isolation, and stable overlay geometry
across profile edits for twelve presentations. Test execution and XBE
integration are separate from this source revision.
