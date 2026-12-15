# Screen element calibration and 2D render coverage

Status: per-element geometry primitives implemented and host-tested; retail
draw-site catalog and native controller/INI/render integration remain pending.
This does not change R02, retail assets, saves or EEPROM.

## User requirement

Correct all screen-space presentation for the selected video timing and physical
display aspect before calibration. Calibration is fine control, including
independent movement of elements to any edge, corner, centre or custom location.
Preview and gameplay must consume the same resolved geometry. Support 480i,
576i, 480p, 720p, 4:3, anamorphic 16:9 and custom aspects; 1080i is arithmetic
only here, experimental and never automatically selected.

Offer whole-picture fit, HUD safe area, and Advanced / Individual Elements.
The latter should show groups and individual items with actual HUD artwork;
select one item, display its bounds, move it using the stick or D-pad, allow
fine increments and accelerated repeat, change anchor, pivot and scale, reset
one item or group, and optionally reset all. Use live edits, Apply/Cancel and
a safe independent menu/input layer. Keep retail draw order and visibility
rules. Show non-blocking overlap/offscreen warnings for simultaneous independent
items, but do not automatically move elements or forbid deliberate overlap.
Show sample states for transient HUD without modifying player or script state.
Provide external INI recovery if a user makes an element inaccessible.
Do not persist until Apply is accepted; failed writes leave the old file intact.

## Geometry contract (implemented)

`tools/native/screen_elements.h` extends `screen_geometry.h`.
The descriptor describes a nominal shape, its default anchor and pivot, and
local offset in physical 480-line reference units. A parent placement makes a
child follow the parent's original pivot and effective shape units. A zeroed
edit means default behavior. Relative edits add offsets, absolute edits replace
the anchor, pivot and offsets and detach a child from its parent. Scale defaults
to 1 (0 in serialized edit struct), with provisional nonzero range 0.25–4.
Original pivot origin is preserved for children when the user changes a group's
attachment pivot. The renderer still owns exact text justification, animation,
sprite texture coordinates and state. A nominal rectangle is not a glyph or
animation bound; derive conservative/dynamic bounds when useful.

Choose the anchor frame explicitly: HUD-safe, independent menu-safe, visible
presentation, or a specialized frame. Do not route every vertex through the HUD
frame. Physical pixel aspect is already factored into geometry units, so
circular sprites remain circular on anamorphic and custom displays. Resolve
parent-first into a staging cache and only publish on complete validation.
Keep stable semantic element IDs distinct from runtime draw order/index;
store sparse per-profile overrides keyed by IDs (not addresses or translated
names) in CrystalHD.ini once the user-supplied INI hook/schema is integrated.
Persist a schema version; unknown future keys must survive saves. Reset removes
the relevant overrides instead of baking another mode's pixel coordinates.

No heap allocation, renderer calls or per-frame config reads in the placement
primitive. Placement is 32 bytes and edit is 24 bytes with ordinary x86 C
layout; measure actual total table/cache/INI memory after catalog creation.
Use cached values in qualified draw paths; re-resolve only on mode, profile or
layout changes (including interactive edits). Preserve the independent menu
bounds. Collision and offscreen helpers are advisory and should run only in
editor/validation paths; compare active states, not a group against its own
members. No unconditional extra full-screen target.

## Candidate 2D coverage inventory

These are audit work items, not claims that every named feature exists on
retail Xbox or that a hook has been located. Each retail draw item must get
a stable ID, verified default anchor/pivot, size and style, visibility and
animation rules, draw phase, texture/font ownership, dependency group,
clip policy, input coupling and tested Rev0 address/instruction signature.
No blind global changes to screen-scale helpers. A second inventory sweep
must account for unknown calls and nested/batched primitives.

| Family | Elements / paths to verify | Calibration contract |
| --- | --- | --- |
| Player statistics | Clock, cash, health heart/value, armour icon/value, weapon icon/background, ammo, wanted stars, any secondary player statistics | Group plus individual controls; numeric justification and original relative spacing |
| Radar | Outer frame, map tiles, radar mask, player arrow, compass N, mission/entity blips, off-radar markers, altitude traces | Move/scale the complete radar and its clipping/local projection together; independent decorative adjustments only when coherent |
| Location labels | Zone/district and vehicle name | Independently movable, preserve fade/animation and original mutually exclusive states |
| Script HUD | Timers, counter labels/values, progress bars, odd-job/taxi fares, script-positioned sprites/text | Stable semantic IDs where possible, preserve script coordinates and timing; separate runtime instances from user offsets |
| Transient messages | Help box/text, subtitles, mission objectives, big messages, mission pass/fail, wasted/busted, radio station, other notices, pager-like legacy paths if reachable | Preserve alignment, wrapping, background, animation, fade and priority; use representative preview scenarios |
| Aiming/UI effects | Reticle, weapon scope mask/lines, target feedback | Audit aiming/ray/lock-on coupling; no misleading cosmetic displacement. Reposition only together with equivalent aiming/projection behavior when coupled |
| Frontend | Native Neo main/pause/options/save/load screens, labels, icons, selection, sliders, confirmation/error dialogues, controller prompts | Transform native layout and matching focus/hit regions; separate from gameplay HUD, use independent safe controls |
| Full map | Map viewport, legend, cursor, labels, markers, zoom/pan | Keep input mapping, clipping and local map projection coherent; separate from radar HUD |
| Other presentation | Loading/progress, logos, FMV rectangles, title, credits, stats, letterbox/fade, screen-space effects and overlays | Inventory each draw phase; adjust content bounds where appropriate; keep coverage-sensitive compositing/masks and input semantics valid |
| Excluded from HUD relocation | 3D world, world-projected mission arrows/markers, world-linked projected effects | Correct camera/viewport projection rather than apply screen-edge HUD anchors; distinguish world-linked overlays from fixed HUD |

Allow fine movement of independent elements and groups; for coupled or
full-screen layers, provide appropriate compositing/geometry controls rather
than blindly moving an aiming indicator away from its true aim point or
exposing stale backbuffer contents. Record any such limitation explicitly and
qualify before enabling.

## Reference and retail evidence

The user-provided 4:3 and 16:9 screenshots in issue #1 establish intended
visual grouping, not exact Rev0 constants. Original texture dictionaries and
controlled captures remain outstanding. Reuse native assets/routines where
possible; procedural guides, no duplicated HUD screenshot as the layout.

Reference-only: AltronMaxX/reVC commit
`9d44b7a5004a66d07b3e4b998a745502d8b2186a`,
`src/renderer/Hud.cpp` CHud::Draw (line 223), DrawAfterFade (1471),
Hud initialization and texture reload (1724/1751), help/zone/vehicle and
counter state globals. `src/core/Radar.cpp` DrawBlips (536), DrawMap (680),
DrawRadarMap (724), DrawRadarMask (755), DrawRadarSection (806),
DrawRadarSprite (854), TransformRadarPointToScreenSpace (1403),
DrawLegend (1671). These identify logical paths, not retail Xbox addresses;
Draw3dMarkers (484) is a separate world-projected concern. Reference
`src/core/Frontend.cpp` includes menu font/sprite calls but is not the
retail Neo frontend. References:
https://github.com/AltronMaxX/reVC/blob/9d44b7a5004a66d07b3e4b998a745502d8b2186a/src/renderer/Hud.cpp
https://github.com/AltronMaxX/reVC/blob/9d44b7a5004a66d07b3e4b998a745502d8b2186a/src/core/Radar.cpp

Prior retail evidence: see screen-geometry-foundation.md for 17 candidate
HUD/text sites (e.g. 0x118AB3, 0x119C5D, 0x119D5F, 0x119E30) and the
legacy 720x480 marker. See crystal-config-frontend.md for Neo event/state
strings and native frontend path. Do not assign semantics to addresses until
disassembly/callers and renderer signatures establish them. Next: qualify
all 2D draw entry points (fonts, sprites, immediate-mode primitives, radar,
Neo UI, movie and postprocessing); trace callers to semantic groups and
record separate draw-before/after-fade and clipping dependencies. Use actual
retail instructions, not reVC addresses. Compare known visual states and
capture unexplained draw paths. No new retail binary inspection in this pass.

## Verification

```sh
cd tools/native
cc -std=c99 -Wall -Wextra -Werror -O2 screen_geometry.c test_screen_elements.c -lm -o test_screen_elements
./test_screen_elements
```

Observed host result with local copies of the committed sources: 12 raster/
aspect cases passed (all nine anchors in each, circular physical proportions,
group move to opposite side, independent detach, relative movement/scale,
overlap/offscreen and invalid-input preservation). 32-bit freestanding probe
wrapping ce_element_place compiled with -m32 -ffreestanding
-fno-stack-protector -fno-pic -O2 -Wall -Wextra -Werror; object size reported
2069 bytes text including unwind/rodata, 0 data/BSS, no undefined symbols.
This is object size, not final XBE or measured runtime overhead.
No native menu bindings, INI persistence, resolved retail element coordinates,
real Xbox draw hooks or console qualification are implied.


## Font, slant and all-elements preview follow-up

User's additional screenshot references (chat only, not repository files):
mission passed / $800 and lower-centred record text (1000040138.jpg);
vehicle-entered label Admiral (1000040139.jpg); previous Ocean Beach label.
The first image is presented at 1536x864: mission banner approximately at
mid-screen, record note roughly 78–80% down the image. These are visual
observations, not verified retail Xbox output coordinates. The Admiral and
Ocean Beach labels are separate semantic items, with an upward baseline slope.

Community font identification:
https://gta.fandom.com/wiki/Fonts — Pricedown (heading/statistics/mission
passed), Rage Italic (vehicle/district/mission title), SF Arborcrest
(ammo/subtitles/general text), SF Arborcrest CAPS (radio). Not a retail
asset provenance claim. Prefer original Xbox glyph atlases, metrics, masks
and renderer; no external TTF dependency or font redistribution.

Concrete reVC reference evidence, pinned to AltronMaxX/reVC
9d44b7a5004a66d07b3e4b998a745502d8b2186a (not Xbox addresses):
- src/renderer/Font.cpp:454–505 loads MODELS/FONTS.TXD and binds font2/font2m
  and font1/font1m. 2072–2081 maps FONT_HEADING to FONT_STANDARD with
  bFontHalfTexture enabled. FONT_BANK is the script-style slot; do not infer
  a commercial font identity from this enum's name.
- Hud.cpp:810–831 (zone) and 910–930 (vehicle): FONT_BANK, right justified,
  scale (1.7,1.8) with language-specific X adjustments, black shadow 2,
  slant 0.15, slant reference and print at right minus 32, bottom minus
  128 (zone) or 105 (vehicle), respective colors/alpha.
- Font.cpp:896–897 and 949–950: baseline y=(slantRefX-x)*slant+slantRefY.
  This is a baseline slope in renderer coordinates, not a whole-sprite
  rotation. Move the slant reference with the text; transform slope by
  the ratio of vertical to horizontal coordinate scales (after verifying
  original pixel aspect and source coordinate convention); account for
  shadow, slope, glyph extents and language in overlap bounds.
- Hud.cpp:1377–1420: centred heading banner at half height minus 18, scale
  (1.8,1.8) or (1.6,1.8) French/German, centre width 590. Preserve
  banner/reward text semantics, scale, wrapping and fade. Do not assume
  mission reward is a separate draw call; it may be formatted in one
  localized string. Expose as one coherent banner unless safely separable.
- Hud.cpp:1207–1253 has centred lower message/subtitle paths, while
  1547–1627 has distinct big-message / odd-job result styles. Trace actual
  script message style for New Record Set!! before assigning a retail
  slot; screenshot alone cannot distinguish a shared lower-message path
  from a special record renderer. Expose independent result positioning
  where distinguishable without changing localization, message priority
  or script state.
- Hud.cpp:1634–1676 has separate mission-title FONT_BANK path, right 20,
  bottom 140, language-dependent scale; not automatically slanted like
  zone/vehicle text.

All Elements is the default gameplay HUD preview, including permanent
stats, radar, vehicle name, district name, mission title, mission passed,
record/result note, script timers/counters, help, subtitles, radio,
aiming and other transient 2D elements where applicable. Use representative
values and frozen preview animation/fade without mutating gameplay/script
state. Support normal gameplay preview and selected-element isolation
for overlaps. Incompatible full-screen states (scopes, fades, FMV,
frontend) have dedicated previews. Preserve gameplay visibility rules
and render order when leaving preview. Keep overlap warnings advisory,
distinguish intentional/mutually exclusive collisions, and keep the
editor's own navigation/recovery accessible.

Remaining gate: obtain/inspect original Rev0 font and HUD dictionaries,
verify Xbox glyph tables, slant math, scaling, localization and draw
callers before installing hooks. This follow-up is reference research
and specification only; no new XBE modification or runtime test.
