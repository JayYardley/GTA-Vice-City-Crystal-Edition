# Crystal Config physical-dispatch handoff

Continuation of 2c1c7a0. Implemented source-level coordinator between
the independent Crystal entry/session, physical event gate and draw
boundary. This is not an installed hook, live menu or new XBE.

The bridge binds once to the existing ce_neo_owner and ce_neo_actions
writable words and a caller-owned zero-initialized entry object. Sync
before the main owner's native menu-toggle check. Immediately before
the qualified physical Neo poll, begin with a freshly consumed
hardware/conversion epoch and independently decoded held mask.
Duplicate, older, invalid and non-fresh epochs cannot activate the
row, dispatch actions or satisfy a release barrier. Epochs may wrap.

At each of the fourteen qualified physical events, use a current
entry proof. Only the first main-object physical event of a fresh
Down-only poll can enter the independently drawn terminal row.
The activation edge is consumed once, owner is published immediately,
and subsequent events pass through the existing assembly gate.
Non-main objects continue unchanged. Never use this bridge for the
three programmatic event callsites. A loss of proof releases the
owner and discards pending captures; further main-object events in
that same physical poll are consumed, not sent to the parent.
Malformed owned event values invalidate the poll. End drains the
bitset once, ignores all actions in the opening poll, and republishes
ownership after the entry/session state machine. A failed fresh
sample is not a neutral sample. Draw synchronizes ownership outside
the poll and uses the same existing renderer/session.

Same-thread, synchronous, non-reentrant contract: the native caller
must bracket every physical poll, including no-event polls, and
complete end before drawing; do not skip end or pump events from
commit/draw callbacks. All entry proof fields and the real native
freshness/held mapping are still prerequisites. This code does not
manufacture a focus token, suppress the stock highlight, call any
native renderer function directly, or implement the actual detours.
Keep the assembly gates disabled until these prerequisites and the
native ABI-preserving pre-dispatch wrapper have been qualified.

## Verification

Original Rev0 XBE was re-read via the repository connection:
3,067,904 bytes, CRC32 83A9CDC8. No executable changes.

    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror neo_dispatch_rev0.c test_neo_dispatch_rev0.c -o test_dispatch
    ./test_dispatch

Observed PASS on local copies of the bridge and fixture with matching
API declarations and mock entry/gate: vanilla fallback, stale and
duplicate epochs, wrap, opening edge isolation, prior native event,
incorrect event value, mixed owners, repeated actions, drain once,
invalid capture, no-input release, nested begin/draw rejection, and
loss of proof during a poll. This is a boundary fixture, not a retail
hook or full entry/session integration test. Freestanding i386 -Os
compiled: 876 bytes text/rodata, zero data/BSS; only references the
five existing entry functions. Caller-owned bridge storage is 44 bytes
on i386, excluding the existing entry/session. Not measured console RAM
or FPS.

Next: bind actual live focus, visual bounds/highlight suppression,
native font/brush and HUD assets, and safe INI persistence. Do not
publish an XBE yet. The genuine gameplay HUD and FONTS dictionaries
are still outstanding (issue #1); original game files unchanged.
