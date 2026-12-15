# Extensible Crystal Config root

> **Planned next root entry (2026-12-16):** Radar Mode, before Back, per [Display slot reuse and HUD/radar policy](neo-display-slot-reuse.md). The [optional radar controller](neo-hud-radar-rev0.md) now has a guarded source-level registry entry and transaction contract; it remains hidden without a qualified native settings backend.

Continues 344ed0f. Crystal Config is a dedicated root page, not a direct
shortcut to Screen Calibration. The source-level root registry is now the
single list of currently implemented entries, with explicit stable action
IDs independent of their display position. Add a new ID, implement its
dispatch/page and renderer, and add its label to CE_ROOT_ITEMS before Back.
Do not show unimplemented placeholders or change native event IDs.

Current visible root: Screen Calibration, Back. Future video, performance,
controls and other approved settings can be grouped as subpages without
adding new retail Neo rows or modifying the physical event gate. Future
subpages need their own transaction policy and renderer; this is not a
claim that they are implemented. Reuse root_return with the corresponding
action to restore selection independent of registry order.

Root and calibration share five-row bounded scrolling and a proportional
scrollbar (only when needed). Up/Down wrap and scroll. Apply/Cancel/Back
from calibration return to its root action; the root panel resets to a
visible safe corner and refits the committed aspect. Selecting Back or
pressing B from the root still exits via the existing session release
barrier. No extra persistent storage, framebuffer, allocation or
per-frame work outside the existing menu. No changes to the retail XBE,
native dispatch hooks, save paths or timing.

Host fixtures updated: existing twelve-presentation controller test
now checks root action IDs, navigation, return, exit and shared window
bounds for 1–24 entries; renderer mock checks invalid selection and
stale scroll offset. Commands:

    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror screen_geometry.c screen_defaults.c crystal_config.c test_crystal_config.c -lm -o test_config
    ./test_config
    cc -std=c99 -O2 -Wall -Wextra -Werror crystal_ui.c test_crystal_ui.c -o test_ui
    ./test_ui

These tests are host-only. Native focus/highlight suppression, actual
retail font/brush/HUD binding, validated persistence and installed
detours are still prerequisites; no new test XBE is claimed.
