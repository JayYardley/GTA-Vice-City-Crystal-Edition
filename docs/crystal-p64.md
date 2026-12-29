# Crystal Edition P64

Build: `source/Tests/Crystal-P64/Crystal-P64.xbe` (same input and builder as P63).

## Mod packs
Cause of the P63 crashes (Liberty City, Biohazard, Myriad Island):
- Only files that also exist on the disc were redirected, so a pack's new map files were never found.
- `data\main.scm` was skipped unless listed in `mod.ini`.
- Name matching replaced stock `data\maps\cull.ipl`, `generic.ide` and `paths.ipl` with Liberty City's GTA III ones.

Now:
- Any file in the active pack at the same relative path wins, including new files and `main.scm`. No file count limit.
- Name matching is only used for files that are loose or in a folder the game does not have.
- A file that does not fit the 128-entry table no longer rejects the pack.

A pack with its own `main.scm` needs its own save games. Check: `python3 tools/crystal/test_p64.py out.xbe <folder with pack lists>`.

## Camera
Changing view distance with White was read as a wall squeeze (no up/down, slow turn) for about 10 s. The squeeze check now restarts on a zoom change (`PedZoomIndicator`, 0x43F530). Check: `python3 tools/crystal/test_p64_cam.py out.xbe`.

## Open
- K-Chat icon (`R3_Menu_602.dds`) from 10th Anniversary does not show in the Audio tab. The loader does point the game at the pack's copy, so where the game reads it from is unknown.
- SH Exotica not analysed (no pack list).
- Each pack ships its own `default.xbe`; any changes in those are not in Crystal.
- Emulation only so far.
