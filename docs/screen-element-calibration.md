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


## Expanded reVC screen-space audit (both reference trees)

Cross-checked AltronMaxX/reVC at 9d44b7a5004a66d07b3e4b998a745502d8b2186a
against mrxenginner/reVC's miami branch (Hud.cpp blob
d7d8050fbb3150eb46fd84c7a93d356d31761ebe, main.cpp blob
a412a9864a632172f95a347b6afc75baa06313e9). Both contain the main HUD,
chase-stat display, slanted labels, script rectangles, separate mission
complete/failed and wasted/busted styles, and a distinct after-fade pass.
These are reference findings, not proof of retail Xbox availability, ABI
or exact coordinates. Do not transplant PC input or fork-only fixes.

### Additional gameplay preview candidates

| Proposed stable semantic ID / family | Reference evidence (AltronMaxX) | Audit / placement requirement |
| --- | --- | --- |
| hud.chase.value / hud.chase.rank | Hud.cpp 684–734, ShowChaseStatOnScreen | Optional media-attention score and descriptive chase rank, independent rows below stars |
| hud.message.mission_result | Hud.cpp 1376–1420, BigMessage[0] | Mission completion/failure, centered banner; preserve combined reward string |
| hud.message.mission_title | Hud.cpp 1634–1676, BigMessage[1] | Separate script-style mission title, lower right |
| hud.message.death_arrest | Hud.cpp 1431–1463, BigMessage[2] | Wasted/busted style, not the same anchor as mission passed |
| hud.message.oddjob_primary / secondary / result | Hud.cpp 1546–1627, BigMessage[3–5] | Three separate styles; retain fade/slide and suppression by mission title |
| hud.message.subtitle / help | Hud.cpp 1207–1253, 1262–1370 | Normal vs cutscene subtitle layout, wrapping and help background; record notice needs message-style trace |
| hud.timer / hud.counter.* | Hud.cpp 971–1088 | Label/value or bar, flash timing and independent row placement; verify actual slot count |
| script.text.* / script.rectangle.* | Hud.cpp 1128–1202, 1480–1540 | Text, textured sprites and solid rectangles before/after fade; preserve script coordinates, wrapping, font and original phase |
| hud.radio | main.cpp 1578, MusicManager.DisplayRadioStationName | Separate owner from CHud; verify station selection/fade |
| hud.pickup_text | main.cpp 1538, CPickups::RenderPickUpText | Verify whether screen-space or projected world-linked before exposing relocation |
| hud.rampage | main.cpp 1594, CDarkel::DrawMessages | Rampage-related messaging; trace individual components/actual shared styles |
| hud.garage_message | main.cpp 1595, CGarages::PrintMessages | Garage-related messages; identify shared vs separate rendering routes |
| system.controller_message | main.cpp 1596, CPad::PrintErrorMessage | Controller error prompts; check native Xbox handling and safe recovery |
| hud.replay | main.cpp 1537, CReplay::Display | Conditional replay display, if reachable on retail Xbox |
| presentation.credits | main.cpp 1656, CCredits::Render | Distinct after-fade presentation; scrolling bounds and speed preserved |
| aiming.scope / camera_viewfinder / laser_dot | Hud.cpp 274–422, main.cpp 1561–1576 | Scope/viewfinder and complementary border geometry; preserve true aim and clipping |
| effects.screen_2d | main.cpp 1591, CSpecialFX::Render2DFXs | Enumerate actual overlays and distinguish fixed from projected/coverage-sensitive effects |

The reVC HUD wanted stars are six FONT_STANDARD glyph draws (Hud.cpp
650–681), not six assumed texture files. The radar disc uses separate
shadow and color draws around map and blips (1091–1115). Preview each
complete semantic item including visual dependencies, not each draw call
as a separate editable widget by default.

### Draw ordering and dynamically authored content

The reference main.cpp 1527–1606 establishes the normal 2D pass:
replay/pickup messages, widescreen borders, scope mask borders, radio,
CHud, special 2D effects, timer/message producers, Darkel, garage,
controller message and font flush. 1644–1658 adds a separate after-fade
HUD, font flush and credits pass. Investigate both retail equivalents
plus Neo frontend and movie paths. Several producer functions may only
queue text or update state, so trace consumers rather than assume that
every listed call draws immediately. Do not execute these gameplay
producers to synthesize preview values.

Treat script-defined text/sprite/rectangle positions as runtime-authored
geometry. A stable class/style override is always preferable to guessing
that a temporary script array index is a permanent element ID. Where
persistent individual script IDs can be proven, namespace them by script
identity/version; preserve the actual script's authored motion and
before/after-fade phase. No SCM changes needed for the default editor.
The all-elements preview should include representative entries for each
qualified class/slot, with incompatible overlapping message styles
selectable in isolation. No claim that arbitrary future mod-script
instances can be listed statically.

Reference links:
https://github.com/AltronMaxX/reVC/blob/9d44b7a5004a66d07b3e4b998a745502d8b2186a/src/core/main.cpp
https://github.com/mrxenginner/reVC/blob/miami/src/renderer/Hud.cpp
https://github.com/mrxenginner/reVC/blob/miami/src/core/main.cpp

Next: use this coverage map to cross-reference retail Rev0 callers,
qualify semantic hooks and default coordinates, and identify any
Xbox-only paths absent from both source trees. No binary changes or
new runtime tests in this reference-only pass.


## Retail-first authority and independently checked asset references

User instruction: the original Xbox executable takes precedence over both
reVC trees. Treat reVC as a search aid only: even matching forks are not
independent proof. Exact Xbox assets, code, constants, modes, styles,
visibility, timing, calling conventions and tested retail behavior govern
all patches. Do not ship a guessed source-derived hook/default. Record
reference-only, retail statically verified, emulator tested and hardware
tested separately.

Fresh binary read: source/Rev0/34903733.xbe, Git blob
2d08f18b3b00c1dce5db0f1b64a34ef9d07c02fc; decoded size 3,067,904 bytes,
independently calculated CRC32 83A9CDC8, base VA 0x10000. .text maps raw
0x2000 to VA 0x12000, length 2,022,336. The following strings and raw
absolute operand references are confirmed from this exact binary. An
operand VA is not a function entry, and not by itself a safe detour site.

| Retail string | String VA | .text immediate operand VA(s) |
| --- | --- | --- |
| MODELS\\FONTS.TXD | 0x2AFE78 | 0x11315A |
| fonts | 0x2AFE8C | 0x11314D, 0x11329E |
| font2m | 0x2AFE70 | 0x113179 |
| font2 | 0x2AFE68 | 0x11317E |
| font1m | 0x2AFE60 | 0x11318D |
| font1 | 0x2AFE58 | 0x113192 |
| MODELS/HUD.TXD | 0x2AFEC8 | 0x117A16 |
| hud | 0x2AD5D0 | 0x9EA45, 0x117A09, 0x117D0D |
| CHSE | 0x2AFEA8 | 0x119C07, 0x119C2D |
| radar_centre | 0x2AD5C0 | 0x9EA5B |
| radar_north | 0x2AD5AC | 0x9EA74 |
| sitesniper | 0x2AFF50 | 0x117B1C |
| siterocket | 0x2AFF68 | 0x117B36 |
| sitelaser | 0x2AFF24 | 0x117B50 |
| laserdotm / laserdot | 0x2AFF00 / 0x2AFF0C | 0x117B69 / 0x117B6E |
| viewfinder_128m / viewfinder_128 | 0x2AFEE0 / 0x2AFEF0 | 0x117B87 / 0x117B8C |
| D:\\neo\\UserInterface\\fonts\\ | 0x2B3010 | 0x1828F6 |

Instruction bytes around the two dictionary load paths independently
agree on a common direct call target (0x12D274), with distinct filename
operands:
- at 0x113159: B9 78 FE 2A 00 E8 11 A1 01 00
- at 0x117A15: B9 C8 FE 2A 00 E8 55 58 01 00

The font atlas/mask pairs have matching direct call target 0x124FAF:
- at 0x113178: 68 70 FE 2A 00 68 68 FE 2A 00 68 6C 86 51 00 E8 23 1E 01 00
- at 0x11318C: 68 60 FE 2A 00 68 58 FE 2A 00 68 70 86 51 00 E8 0F 1E 01 00

These are strong initialization anchors, not proof of function ABI or
glyph semantics. The Neo font directory has a separate live-reference
candidate, so native frontend typography cannot be assumed to share
the gameplay atlas. The binary contains strings radardisc, siteM16,
siteM16m, sitesniperm, sitelaserm, bleeder and fist; a direct .text
reference was not found in this scan for those strings. Inspect pointer
tables and indirect references instead of treating them as absent.
No retail hook, asset extraction, coordinate validation or XBE change
was performed here.
