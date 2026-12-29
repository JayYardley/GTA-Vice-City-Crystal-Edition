# Crystal Edition P63

Build: `source/Tests/Crystal-P63/Crystal-P63.xbe` (input: `Crystal-P38-HUD.xbe`, which is already patched; it is not stock).

    pip install keystone-engine unicorn capstone
    python3 tools/crystal/build_crystal.py Crystal-P38-HUD.xbe out.xbe

The HUD layout for a new ini comes from `tools/crystal/hud720.ini`. Tests are `tools/crystal/test_*.py`.

True stock XBE for comparisons: `source/Rev0/34903733.xbe` (CRC32 83A9CDC8).

## Since P39
- One `CrystalHD.ini` (created on the Xbox if absent), read line by line; only written when a setting is changed in the menu.
- Crystal Config rows: frame rate, camera mode, camera speed, camera follow, FOV, deadzone fix, trails and the stock display settings.
- Modern camera (free orbit on the right stick), HUD ammo centring, calibration fixes.
- Mod Hub file packs no longer need to match the stock `gta3.dir`.

## New in P63
- **FOV** 70 (stock) to 90 in steps of 5. Applied only to the on-foot, car and boat cameras while they use the stock 70.
- **Camera Follow** 1 to 10 (default 4). Share of the game's own follow movement, and of the pull behind the player, in Modern mode. 10 is the previous behaviour. The game's deliberate recentring is not slowed.

## Font: dot before capital M
Stock `RwFont.met` data bug: capital L's foot runs into capital M's box. The XBE moves M's left edge from 112 to 115 as the metrics load (only for that exact stock row).

## Status
- Confirmed on hardware by Jay (before P63): deadzone fix, trails, first-run ini, no camera snap when running backwards.
- Emulation only so far: M fix (P62), FOV, Camera Follow. At wide FOV, check for extra clipping into walls.

## Next
- Flip the camera behind a player running backwards, holding the old stick reference until the stick is released or moved.
- One-page Crystal Config on the native display page, with scrolling.
