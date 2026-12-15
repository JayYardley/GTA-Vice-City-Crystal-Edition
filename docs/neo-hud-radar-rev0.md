# Rev0 HUD/radar handlers and optional Crystal Config radar row

Continues the five-slot decision in 3dc72bd. Native source/controller
integration only, not an installed retail hook or playable new XBE.

## Original retail evidence

Re-read the full original 34903733.xbe from the repository: 3,067,904
bytes, CRC32 83A9CDC8. All addresses are VAs. The event registration
uses EVENT_DoChangeRadar (string 0x2B2B14, event global 0x3D00BC) and
EVENT_DoChangeHud (string 0x2B2B00, event global 0x3D00C0). At 0x184A9D
and 0x184AB6 the dispatcher compares these IDs. The Radar branch gets
the main object at 0x184AA5, moves EAX to ESI and calls 0x18557D at
0x184AAC. The HUD branch gets the main object at 0x184ABE, moves EAX
to EDX and calls 0x1855A1 at 0x184AC5. These calling conventions are
distinct. Do not simply swap the comparison IDs or call targets.

Radar handler 0x18557D passes main+0x108 to 0x1B04C0 (the contents
of the field, not the field address), copies its result to main+0x8C,
then writes the DWORD to 0x440E7C. HUD handler 0x1855A1 toggles the
byte at main+0x90, copies it to 0x440E7A, then uses main+0x110 and
the inverted HUD state to refresh the native selection visual.
Both call the common routine 0x2E5AC (at 0x18559B and 0x1855D1) with stack argument 0xAC and
EAX=0 (effect not yet qualified; do not label it a settings save).
Display initialisation 0x1843AB uses the Radar DWORD directly and
the inverted HUD byte when updating these same selection objects.
The lookup sequence associates /RadarSelection/ and /HudSelection/
with the pairs at main+0x108/+0x10C and +0x110/+0x114 respectively.
Do not globally swap object pointers, which would mix two-state and
three-state controls and possibly corrupt other uses.

The path at 0x11B23B branches away when the radar DWORD equals 2;
the later compare at 0x11B27B branches away when it equals 1 after
an earlier draw call. The 0x09ED74 compare also suppresses a drawing
path for value 1. These support logical values 0 (map and blips),
1 (blips-only), 2 (off); confirm exact native wording and each
element visually. Eight exact operand references to the HUD byte
were found in rendering code around 0x118BAC, 0x118D5B, 0x118EB7,
0x1190F5, 0x119332, 0x1195A9, 0x119A68, and 0x11A80D. This is not
proof of which exact HUD elements are gated, or that radar already
honours the master flag. The full call graph and settings load/save
path remain to be qualified. No direct native writes were attempted.

## Implemented source changes

- Optional Radar Mode root action, stable ID 3. Registry includes it
  before Back only after a qualified backend reads a valid preference.
  Without a backend, the original Screen Calibration/Back root remains.
- Left/Right or Select cycles the three modes (Select cycles forward).
  A request retains the prior displayed value until successful commit;
  failure retains the original preference and displays a failure message.
  Calibration Apply/Cancel remains independent, and returning to root
  preserves the radar setting. No separate INI key or gameplay save field.
- New ce_neo_session_open_radar entry API accepts optional native settings
  callbacks. Existing session callers retain the old API and behavior.
  Read/commit are synchronous, non-reentrant. A failed read disables the
  row; a dirty result quarantines the session. Commit must compare the old
  value, persist and publish atomically, without changing master HUD or
  native focus. The retail implementation of these callbacks is not yet
  bound. The obsolete sixth-row entry does not use this API.
- radar_mode.h supplies the pure effective gameplay draw policy and
  mode labels. With HUD Off, the effective radar mode is Off without
  altering the independent preference. This helper is not a gameplay
  hook and does not override existing context gates or the pause map.

## Verification and remaining gates

Reproduce static binary checks:
    python tools/audit_neo_hud_radar.py source/Rev0/34903733.xbe

New/updated host fixtures (from tools/native):
    cc -std=c99 -O2 -Wall -Wextra -Werror test_radar_mode.c -o test_radar
    ./test_radar
    cc -std=c99 -O2 -Wall -Wextra -Werror screen_geometry.c screen_defaults.c crystal_config.c test_crystal_config.c -lm -o test_config
    ./test_config
    cc -std=c99 -O2 -Wall -Wextra -Werror crystal_ui.c test_crystal_ui.c -o test_ui
    ./test_ui
    cc -std=c99 -O2 -Wall -Wextra -Werror screen_geometry.c screen_defaults.c crystal_config.c crystal_ui.c neo_primitive_rev0.c neo_ui_rev0.c neo_input_router.c neo_session_rev0.c test_neo_session_rev0.c -lm -o test_session
    ./test_session

PASS: all 16 new region CRCs and seven direct call targets were
checked against the complete original XBE through the repository
connection (independent byte-level verification, not execution of the
Python wrapper on a local XBE). The standalone C99 radar policy fixture
compiled and passed locally with -O2 -Wall -Wextra -Werror. Local copies
matched the committed files by length/CRC32 (radar_mode.h: 1310 bytes,
4FB547F6; test_radar_mode.c: 913 bytes, 534F8A75). It covers all six
master/preference combinations, forward/reverse wrap and invalid
values. Updated controller, renderer and session fixtures are present
but have not been executed in this turn. No full build, emulator or
hardware qualification.

Next: resolve the original settings storage/load/save path, qualify the
radar draw entry and actual HUD element gates, then bind native labels,
value presentation, and action routing for the existing frames 43/44.
Keep the five-position native ring. Do not enable the old extra-row
interception. No XBE, original assets, saves, EEPROM or INI modified.
