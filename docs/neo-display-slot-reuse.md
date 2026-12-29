# Display slot reuse and HUD/radar policy

Decision from the user's 2026-12-16 Display screenshot and menu proposal.
Status: approved direction for implementation; existing static navigation
evidence only. No new hook, changed retail asset, XBE or console test.

## Retain five authored positions

| Root 0 frame | Retail option | Crystal Edition option |
| --- | --- | --- |
| 40 | Brightness | Brightness |
| 41 | Trails | Trails |
| 42 | Subtitles | Subtitles |
| 43 | Radar Mode | HUD Mode (On / Off) |
| 44 | HUD Mode | Crystal Config (action, no On/Off value) |

The supplied 720x480 screenshot shows these five positions, in this order.
The existing typed label and navigation audits independently associate
RadarSelected with frame 43 and HudSelected with frame 44. Preserve the
native Up/Down ring 40 -> 41 -> 42 -> 43 -> 44 -> 40, including reverse
wrap, native selection visuals, navigation sounds where qualified, and
existing page transitions. Keep the internal retail label IDs unchanged
unless a later byte-verified implementation demonstrates a need to change
them. Do not treat internal label names as the new semantic option names.

No sixth row is required. Do not install the provisional terminal-Down
overlay takeover from neo_entry_rev0.c; its tests cover the earlier design.
Instead qualify an owner-scoped action for Select at frame 44. Left/Right
there must not toggle the stock HUD, enter the page, or mutate radar.
Frame 43 Left/Right must use the original HUD toggle semantics, not radar.
Preserve A/Select behavior for HUD if present in the original; verify
rather than guess. B on native Display retains the retail parent return.
B/Back from Crystal Config returns to the existing frame-44 highlight
through the release barrier; no opening event may be replayed to retail.

## HUD master and radar preference

Keep the master HUD flag and independent radar mode logically separate.
Move the original radar options into Crystal Config:
Map & Blips / Blips Only / Off (verify native wording and enum values).
Preferred default: use the player's existing native radar preference;
do not reset it on upgrade or menu entry. Use the qualified original
settings getter/setter and persistence path if possible, avoiding duplicate
INI keys or changes to save layout. If native persistence cannot be reused,
document an explicit migration before adding an INI key.

Effective gameplay radar visibility is governed by both settings and by
the original context-specific gates. HUD Off suppresses health, armour,
wanted level, weapon/ammunition, money, clock, minimap and radar blips.
HUD On restores the remembered radar preference, including Off. Do not
destroy the preference when disabling the master flag. Verify existing
retail HUD gating first; change only draw paths that remain visible when
they should not. Never disable simulation, wanted updates, map data,
mission progression, or the pause map to implement a visual toggle.
Keep subtitles, mission-critical text/prompts, menus, and calibration
samples independent of the master switch. Do not force HUD elements that
the stock gameplay context normally hides.

Root target: Screen Calibration, Radar Mode, Back (future settings may
expand the registry). Radar row should change the independent preference
and show its current value, including while master HUD is Off. Keep
CE_ROOT_ITEMS unchanged until the radar action and native persistence
backend exist; use explicit stable action IDs and a single settings source.

## Next implementation and qualification

1. Use clean Rev0 (CRC32 83A9CDC8) and original R3_Menu.anm
   (CRC32 DD278B55) to resolve the exact Radar/HUD value objects and
   action dispatch for Left/Right/Select. Verify original HUD/radar
   flags and save/load paths. Do not infer enum values or safe hook
   sites from reVC or event names alone.
2. Reuse the existing row highlight positions and native text presentation
   if qualified. Replace only the relevant labels/value output and dispatch
   within the live main-owned, settled Display page. The existing cursor,
   drain, camera and owner guards remain applicable. Do not publish a focus
   token from static frame numbers alone. Preserve stock UI on proof loss;
   avoid a partially remapped menu. Keep source assets unmodified on disk.
3. Route frame 44 Select into the existing session controller, preserving
   its release barrier, renderer state restoration and dirty quarantine.
   Frame 43 must never dispatch a radar-setting mutation. No additional
   framebuffer, heap allocation, or continuous geometry probes for this
   layout.
4. Add the radar setting only with a verified backend; test all six
   master/preference combinations, changing radar while HUD Off, re-enable,
   persistence across reboot, existing user settings and failed writes.
   Verify native wrap/return/held input, proof loss and original behavior
   of the other three rows. Test 480i/480p/576i/720p, 4:3 and widescreen;
   1080i remains opt-in experimental.

This supersedes the sixth-row/free-rectangle route documented before this
decision. Existing clean-binary audits and source tests are preserved, not
reclassified as tests of the new layout. No executable behavior changed.
