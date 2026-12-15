# Rev0 native Display settings page and session guard

> **Updated layout (2026-12-16):** [Display slot reuse and HUD/radar policy](neo-display-slot-reuse.md) authorizes reuse of the last two Display positions. The previous prohibition against repurposing a Display option is superseded for Radar/HUD only. Page/owner/lifetime guard requirements remain unchanged.

Clean original Rev0 decoded independently from GitHub: 3,067,904 bytes,
CRC32 83A9CDC8. All addresses are VAs. No patch installed.

The native event comparisons for Audio (0x3D0068), Controls (0x3D0064)
and Display (0x3D006C) are followed by main-object getter calls and
handlers at 0x185349, 0x185367 and 0x18538E. Their page writes are 5,
4 and 6 respectively. The Display path at 0x184C6B invokes 0x18538E;
this copies current object+0x6B0 to +0x6B4, sets +0x6B0 to 6, and
calls 0x1843AB at 0x1853A5. The latter initializes the native Display
option objects (HUD, radar, brightness, trails, subtitles data).
The main update around 0x185030 compares old and current page and
updates +0x6B4 if they differ. The virtual dispatch at 0x184573
also derives its virtual button ID from the current page.
The original event string table contains separate Controls, Audio and
Display events, not a distinct EVENT_StartSettings string. This is
evidence of an actual Display settings context, not proof of the
authored row coordinates or available menu slot.

ce_rev0_settings_capture now requires the live main Neo identity,
resource, active flag, page 6 and matching prior page, current output
raster and caller-qualified generation/layout. It rereads page,
resource and active flag before publishing the proof. It does not
infer top identity, generation or mode from global flags. The session
also rejects a proof with a different page. Pass NULL to sync when
the capture fails; never reuse a stale success. Do not write retail
page fields to manufacture focus. This is a conservative scope for
the intended Settings extension; the actual Crystal Config row and
authored navigation/parent return still need to be bound. Do not
rename or replace an existing Display option.

Host session test on local copies of the source (matching declarations,
mock retail graphics/storage): PASS for entry/exit release barriers,
preview/cancel, failed/successful Apply, duplicate epochs, generation
loss, clean renderer failure and dirty quarantine. The new session
module compiled as freestanding i386 -Os without unwind/PIC/stack
protector: 1,366 bytes text/rodata, zero data/BSS; dependencies only
on the existing controller, input router and renderer. This is not a
full XBE payload or measured console overhead.

New capture fixture:

    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror neo_settings_rev0.c test_neo_settings_rev0.c -o test_settings
    ./test_settings

Reproduce static guard against the clean binary with:
    python tools/audit_neo_settings.py source/Rev0/34903733.xbe

Seven region CRCs, eight direct call destinations and page write bytes
were independently derived from the clean binary. The Python wrapper still requires execution against a locally mounted
full XBE. The capture fixture and updated integrated session fixture
both PASS on local source copies, with matching type declarations and
mocked native callbacks. The new capture module also compiles as
freestanding i386 -Os: 605 bytes text/rodata, zero data/BSS, no undefined
symbols. No new runtime claim; native Settings row, font/HUD binding, actual game presentation
application and INI persistence remain outstanding.
