# Crystal P91-P98

Checked in emulation. Console testing is still to come.

## P91-P94
- Shoulder camera work, Crystal Config page rework and wider letter spacing.
- 1.1 build: Crystal's sections added to the 1.1 XBE. It uses the 1.0 certificate, so both builds share UDATA\5454000f and CrystalHD.ini.
- Saves made by either Crystal build load on the other (converted in memory on load). Stock 1.1 saves (UDATA\54540073) are not read. No genuine 1.1-layout save has been available to test against.

## P95-P97: cheat menu
- Off by default (Crystal Config > World). Click both sticks to open. 5% game speed while open.
- Shut during cutscenes and scripted scenes, which also end a working adrenaline pill.
- Placed and sized from Screen Calibration (Y).

## P98
- Every option with an Off button now has Off on the left (Radar, HUD, Subtitles, Cutscene Bars, Deadzone Fix).

## P99
- Cheat menu: every switch now turns off (the game only ever turns several on); added Normal weather and Normal game speed.
- Planes folder removed (scenery models; the likely cause of the Dodo crash).
- Skins: back to Tommy, more story characters, street people.
- 30% game speed while open (was 5%), with an edge gradient and a slight dolly zoom.
- Shoulder view eases out when Tommy heads for a car door.
- `tools/crystal/verify_cheats.py` checks the switches and skins against the game's own routines.

## Building the 1.1 XBE
1. `python3 r1/align.py` (from `r1/`, writes `align.pkl`, needed once).
2. `python3 port/gen_meta.py Crystal-P38-HUD.xbe` after ANY source change.
3. `python3 build_crystal.py Crystal-P38-HUD.xbe out-1.0.xbe`
4. `python3 port/build11.py out-1.0.xbe out-1.1.xbe`

Scripts expect the working folder at `/tmp/w`, with the repo at `/tmp/w/repo`. `test_save.py` also expects each revision's `data` folder and the save fixtures under `/tmp/w/scm`.
