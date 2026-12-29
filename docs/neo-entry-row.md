# Rev0 authored Display menu and separate Crystal Config row

> **Superseded integration route (2026-12-16):** use the five existing Display slots as described in [Display slot reuse and HUD/radar policy](neo-display-slot-reuse.md). The sixth-row controller and its tests below remain historical source evidence; do not install its terminal-Down interception as the new entry path.

Status: source-level row rendering/focus handoff, with mock-session host
fixture passing. No retail patch, menu row coordinates, authored focus
read, installed hook, new XBE or Xbox runtime test is claimed.

## Original authored resource evidence

Independently decoded the exact repository Rev0 neo.zip (12,872,209 bytes,
blob 8977e265d6b2eecfbd2f260454ab58802c59272a), inflated its
neo/UserInterface/models/R3_Menu.anm (579,160 bytes, CRC32 DD278B55).
Initial chunk header: type 0x1B1, length 0x7AEB0, version/build
0x1003FFFF. The embedded names include these authored selection states
(offsets within ANM, NOT XBE VAs or runtime IDs):

- 0xF02 DisplayStart
- 0xF1B BrightnessSelected
- 0xF3A TrailsSelected
- 0xF55 SubtitlesSelected
- 0xF73 RadarSelected
- 0xF8D HudSelected

Separate event names and button names exist for each stock change and
navigation. This supports the five existing options and the existing
native Display page evidence. The string order does NOT prove the visual
row order, terminal row, runtime focus identity or navigation transitions.
The ANM must not be replaced merely to insert text. Reproduce the read-only
identity/string audit with:

    python tools/audit_neo_menu_asset.py source/Rev0/neo.zip

The archive was independently inflated and CRC-checked via the repository
connection; the Python wrapper has not been run on a locally mounted
copy of the full archive.

## Entry source

The new entry controller owns the existing session object and uses its
renderer scope. It draws the new label only on a qualified settled
Display context, requiring an unused row rectangle, valid raster, font
units, and a live native focus identity. It only intercepts a fresh
unambiguous Down from the independently proven terminal native row
after a successful draw of the exact same layout/focus. Native menu
fields remain unchanged. The source does not guess the terminal row.

Provisional navigation: Down at the last retail row enters Crystal focus;
wait for fresh neutral input; Select opens Crystal Config; Back from that
submenu returns to the highlighted Crystal row after a release barrier.
Up or Back on Crystal focus returns to the frozen retail selection after
neutral release. Down on Crystal focus does nothing. This avoids
repurposing a stock option or synthesizing a native event. Exact native
wrap behavior, sound events, selected styling, suppression of the frozen
native highlight (so only Crystal is highlighted while selected), and
layout spacing still require authored-state qualification before
installation. The pink highlight is a provisional Crystal UI style.

The row uses the scoped untextured rect only while selected and calls
the font backend after state restoration; it shares the session's dirty
quarantine rather than allocating another renderer or resetting the
device. Geometry, focus, owner, resource, generation and raster changes
invalidate stale draw evidence. No extra render target, heap, save,
EEPROM or INI changes. Nothing is published to gate globals by this code:
the same-thread native binding must sync before dispatch, intercept only
the qualified Down, publish owner, drain actions once, then resync and
publish owner before native dispatch resumes. On proof loss, never reuse
the old selection token. Existing proof, renderer, and poll cautions
still apply; specifically the poll epoch must actually precede the event
that is consumed.

## Host fixture

    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror neo_primitive_rev0.c neo_entry_rev0.c test_neo_entry_rev0.c -o test_entry
    ./test_entry

Observed PASS on local copies of entry/primitive sources with matching
header declarations, mock session and mock retail callbacks: nonterminal
and stale draw rejection, held/duplicate input, entry/exit release,
failed session open, return from submenu, focus/generation changes,
clean draw failure and dirty state restoration. This is not a full
session integration fixture; the existing session fixture must also
remain passing. The entry object compiled as freestanding i386 -Os,
without PIC, stack protector or unwind tables: 2,114 bytes text/rodata,
zero data/BSS, references only existing session, primitive and label
symbols. Persistent entry/session storage is caller-owned and not
included in that object size. No measured console RAM or frame time.

Remaining blockers: decode the authored navigation and live focus
read/visual row geometry; install verified native input and render
hooks; bind the retail atlas and HUD sample; establish actual scene/HUD
presentation and safe INI persistence. Genuine gameplay HUD/FONTS
dictionaries remain outstanding (issue #1). Do not ship or test a
patched XBE from this source alone.
