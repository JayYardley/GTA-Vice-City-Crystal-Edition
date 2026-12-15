# Five-position Crystal Config entry route

Source-level integration with the existing session and physical gate.
No installed retail hook, new XBE, emulator or console test.

The old terminal-Down / sixth-row design is obsolete for the approved
five-position layout. The new neo_display_route_rev0 module is an
alternative to neo_entry_rev0 + neo_dispatch_rev0, not another layer
to install on top. It preserves native Up/Down wrap, the original
Brightness/Trails/Subtitles rows, and native focus at frame 44 on exit.
It intercepts Left/Right and Select only at the proved frame-44 command
row when a complete native label/value/action remap is active. It
opens on a first, fresh, lone Select; drains the opening poll without
replaying it; waits for release even if opening fails. Once active
it delegates to the existing session and supports its optional radar
backend. Loss of lifetime/focus proof aborts the editor and prevents
same-poll event leakage. No additional framebuffer or heap allocation.

The new proof must come from a qualified live native binding that
atomically publishes the relabelled frame 43 HUD Mode and frame 44
Crystal Config, including suppression of their old value/action paths.
This module does NOT prove or install that binding, redirect the
original HUD handler, replace stock labels, or infer focus from a raw
root cursor. Frame 43 is forwarded to the qualified native remap.
The original hardware poll, camera, renderer and persistence gates
still apply. Never enable this route with fabricated proof. If the
native remap cannot be maintained, restore the complete stock layout
and dispatch together. Do not install the obsolete sixth-row route.

Radar Mode is one selectable row; Map & Blips / Blips Only / Off is
right-aligned on that same line (the existing crystal_ui.c renderer
already emits the label and value at the same baseline). Do not add
a separate Map & Blips option. The row remains unavailable unless a
qualified read/commit backend exists.

Retain the other conceptual Crystal Config entries in the backlog:
Video Settings, Performance Settings, Modern Controls, Mod Hub and
Diagnostics. They must eventually be real registry entries/subpages,
not fake interactive rows. No keys/defaults finalized without the
user's INI template. Keep Screen Calibration and Back available through
the existing controller. The five-row scrolling registry can expand
without adding retail menu slots.

Boundary fixture (not retail execution):
    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror neo_display_route_rev0.c test_neo_display_route_rev0.c -o test_display_route
    ./test_display_route

The fixture is supplied for qualification. It uses actual route source
with mocked session and assembly gate, not a live Neo frontend.
