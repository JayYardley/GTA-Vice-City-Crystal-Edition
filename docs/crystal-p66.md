# Crystal P65 / P66

Base: `Crystal-P38-HUD.xbe`, built with `tools/crystal/build_crystal.py`.

## P65: pack menu caches
A pack's `compressed_*.anm` is now used only if the same pack also ships the matching `.anm`; otherwise the game uses its own.
With the SH Exotica Biohazard pack, its cached pause menu stopped Crystal Config opening (selecting it toggled HUD Mode).
The cause is inferred, not confirmed on hardware. Checked by `tools/crystal/test_p64.py`.

## P66: naming
The Display page is titled Crystal Config, so the row on it, the window it opens and the Mod Hub "B:" hint now read Advanced Settings.
