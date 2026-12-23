# Crystal P68 to P80

Current build: `source/Tests/Crystal-P80/Crystal-P80.xbe`. Not yet tried on console.

Build (from `tools/crystal`):

    python3 build_crystal.py ../../Crystal-P38-HUD.xbe P80.xbe

## Highlights
- New HUD art and radar (atlases embedded in the XBE; `hud_art.py`, `radar_art.py`).
- Controller mapping tab (`controls.c`, `controls_gen.py`).
- Aim up/down lockout fix, native-size crosshair, wider weapon rim, anti-aliasing option.
- Cutscene bars split evenly in Adaptive; subtitles low on screen with a translucent box.
- Helicopter rotor spin-up and wind-down scaled by time step.

## Open
- Helicopter feels too quick and responsive in free roaming: cause not found.
- Helicopter gun camera jitter.
- Calibration mission-title sample 1:1.
- Camera views (over-the-shoulder, first-person aim): ideas only.
- Crystal icon shortcut to the menu, CAP replacement, K-Chat icon, weapon icons, mod pack issues.

## Tests
`runall.sh <xbe>` runs every suite (paths assume the work directory `/tmp/w`). On P80 these superseded suites
fail, as they did on P79: test_crystal, test_legacy, test_p39_fps, test_p53, test_p56, test_p57_p71, test_p63,
test_p64, test_p69, test_restart, test_saver.
