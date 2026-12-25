# Crystal P100 to P103 (25 December 2026)

Emulator-tested only; none of these has run on a console.

## P100 to P102: saves
- Two lists: `5454000F` (1.0 layout and key) and `54540073` (1.1 layout and key, through a `V:` link). White switches.
- Script block, payphones and cranes are converted between layouts; each save stays valid for its stock XBE.
- Each row shows the layout version and title ID. Cheat actions show the game's activated/deactivated message.
- A mod pack keeps one list in its own folder.

## P103
- The Display page's bottom line ("Press A to enter") is drawn only once the page is entered, with its A button.
- PAL v3, v4, v5 (both title IDs), v7 and Japanese v2 builds, plus patches for all eight releases in `patches/`.

## PAL and Japanese ports
- Dropped the same day: they aren't HD regions. Their patches were removed; the tools and stock XBEs stay.
- Built by `tools/crystal/build_intl.sh <crystal-1.0.xbe> <outdir>`; stock XBEs are in `source/Intl`.
- 1.0 to target and 1.1 to target instruction alignments (about 99% match). The 1.1 port's hand-made changes are
  carried across through the second one.
- PAL builds on title ID 5454000F have their own start-up screen-mode test (refresh rate in eax); it gets its own stub.
- The Japanese build has one extra screen-shape division in a path of its own, and does another in xmm0.
- One constant (7/24) is missing from the 54540073 PAL and Japanese builds, so the port brings it.
- `home_list` in `saves.c`: on these builds a new game saves to the disc's own title folder, and saves there keep the
  running data's layout, because their `main.scm` has not been checked.
- Screen-shape divisions left stock match the 1.1 build on every target (`intl/audit.py`).

- The eight save-slot dates are located from the table's second word: on Japanese v2 two misaligned pairs had outvoted
  the real start, so the newest-save pick at boot read the wrong memory.
- `intl/votes.py` and `intl/vals.py` check every chosen address against its neighbours and its initial value.

## Not verified
- Anything on hardware, PAL 50 Hz, Japanese text rendering, and PAL/JPN save layouts.
