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
an earlier draw call. The 0x09ED74 compare selects whether a subsequent coordinate-related
routine is tail-called; see the refined evidence below. It does not by
itself establish suppression of a specific drawing path. These support logical values 0 (map and blips),
1 (blips-only), 2 (off); confirm exact native wording and each
element visually. Eight exact operand references to the HUD byte
were found in rendering code around 0x118BAC, 0x118D5B, 0x118EB7,
0x1190F5, 0x119332, 0x1195A9, 0x119A68, and 0x11A80D. This is not
proof of which exact HUD elements are gated, or that radar already
honours the master flag. The full call graph and settings load/save
path remain to be qualified. No direct native writes were attempted.

## Preferences.cfg and refined radar gates (2026-12-16)

Original file name at 0x2B2F30 is T:\Preferences.cfg; its stored
pointer is at 0x2C7BF0. The following conclusions are from the full
Rev0 binary (3,067,904 bytes; CRC32 83A9CDC8), not reVC:

- Reader 0x1838F9 opens the path in "rb" mode at 0x183937, checks
  file length 0x34 (52) at 0x18395E, then reads a 0x14-byte header
  and 0x20-byte payload. It generates a second 20-byte value from
  the payload and compares five DWORDs at 0x1839E1 onward before
  copying eight DWORDs to the destination and calling 0x1837E9.
  The integrity/signature mechanism must remain intact.
- Writer 0x183851 checks the record's byte +0x1F, generates a 20-byte
  value for the 32-byte record, opens "wb" at 0x1838C2, writes the
  20-byte value and 32-byte record, then closes the file. It does
  not return a qualified transaction-success status: a direct call
  cannot yet satisfy the Crystal radar commit contract.
- Direct read caller: 0x18369A. Direct write callers: 0x1836DF,
  0x1853E7, 0x185B73. Default construction near 0x183796 and
  successful loading both reach 0x1837E9. The latter directly
  publishes bytes +0x16 and +0x15 to 0x440E91 and 0x2C5258,
  processes bytes +0x0C and +0x10, checks +0x08, and tail-calls
  0x183A0D using DWORD +0x04. The visible apply routine has no
  direct HUD/radar global operands. Its callees and other
  initialization paths are not yet fully traced.
- Neither original HUD nor radar event handler calls 0x183851
  directly. 0x2E5AC dispatches via another subsystem (including
  global 0x3D5DA8 and call arguments); scanning for matching E8
  displacements found 58 candidates across executable sections.
  This is not a proved settings-write entry or a complete decoded
  call graph.
- Exhaustive raw operand scan across executable sections found
  five 0x440E7C references (0x09ED76, 0x11B23D, 0x11B27D,
  0x1843EE, 0x185590) and ten 0x440E7A references (the eight
  render references above plus 0x184401 and 0x1855B2). This does
  not exclude indirect, indexed or whole-record copies.
- For radar mode 2, JE at 0x11B242 lands at 0x11B52B. Mode 1
  JE at 0x11B282 lands at 0x11B526, executing the five-byte
  call that mode 2 skips. Both comparisons follow an earlier
  drawing loop, and other original context checks are present.
  A master-HUD guard at only the second comparison would not
  suppress the whole radar branch.
- At 0x09ED74, CMP mode 1 sets flags, followed by four MOVSS
  instructions (which preserve flags). JE 0x09ED94 skips a
  tail JMP at 0x09ED96 and reaches RET 0x09ED9B. Do not patch
  the coordinate-update path blindly or equate it with the
  primary radar draw entry.

Persistence decision: no native radar preference field has yet been
proved. Do not repurpose any byte in Preferences.cfg, change its
length, bypass validation, or claim the original handler persists
radar settings. If further tracing establishes no native field,
an explicitly migrated CrystalHD.ini preference in TDATA is the
safer alternative. Keep the radar row unavailable until the
transaction backend is qualified, and retain independent HUD/radar
state. A live settings-file comparison on stock hardware or xemu
will be useful to establish original persistence behaviour.

The audit now contains 30 region checks, 19 direct-call checks,
two near-JE target checks and the short-JE/tail-JMP/RET checks.
The 14 new region CRCs, 12 added call targets, two near-JE targets
and short-tail bytes were independently verified against the full
retail XBE in this turn; the Python wrapper and its prerequisite
audits were not run on a local full XBE. No file was written on
an Xbox; no retail XBE patch or emulator/hardware test.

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

Next: finish tracing native preference field publication and actual
HUD element gates, qualify a persistence backend, then bind native labels,
value presentation, and action routing for the existing frames 43/44.
Keep the five-position native ring. Do not enable the old extra-row
interception. No XBE, original assets, saves, EEPROM or INI modified.
