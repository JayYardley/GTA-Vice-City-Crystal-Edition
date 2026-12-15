# Rev0 Neo held-state qualification

Status: retail static evidence and host-tested mask decoder; native sample
freshness, menu focus/entry, renderer and XBE installation remain unqualified.
No executable or retail resource was modified.

Read the exact original Rev0 blob 2d08f18b3b00c1dce5db0f1b64a34ef9d07c02fc
at parent commit 8883fcffd4300c46464e1a4169d4fda28a3dab51. Size 3,067,904,
CRC32 83A9CDC8. Disassembled extracted byte ranges as i386, all addresses
below are VAs, not offsets.

## Current state versus repeat events

0x94B33 returns a 16-bit pad slot, [ECX+EAX*2+0x18] for selector zero
and [ECX+EAX*2+0x46] for nonzero selector; index 0x17 is special.
0x94B53 detects a nonzero current word and a zero previous word by
calling 0x94B33 with selector 1. The Neo physical poll at 0x1830D0
passes pad base 0x441058 to this edge detector. Thus the current word
array is at 0x441070; do not confuse it with previous words at
0x44109E or the 0x52B928 repeat bookkeeping object.

0x187211 first calls the non-repeat direction predicate 0x187114, then
tracks active bytes and timestamps in the repeat object. Initial interval
500, subsequent interval 200. A zero repeat result while a button is held
is normal and must not release Crystal ownership.

| Crystal action | Current native slot(s) | Retail evidence |
| --- | --- | --- |
| Up | 8 or axis 1 negative | 0x1831DE, 0x1871EB |
| Down | 9 or axis 1 positive | 0x1831FC, 0x18719B |
| Left | 10 or axis 0 negative | 0x18727A, 0x187176 |
| Right | 11 or axis 0 positive | 0x187299, 0x187151 |
| Select | 18 | 0x1872B8 |
| Cancel | 19 or 15 | 0x1872D8 |
| X | 16 | 0x183260 |
| L trigger | 4 | 0x18327E |
| R trigger | 6 | 0x183297 |

0x187114 compares signed current axis values against the live signed
DWORD at 0x2C7C8C (retail initial value 75), with strict comparisons.
The retail direction routine also has conditional special-mode behavior;
the new release-only decoder intentionally over-approximates by testing
all nine inputs even where a native branch suppresses one. It does not
replace the game's physical input or repeat processing. The action
router still consumes only events from the qualified physical callsites.

## Source and host qualification

ce_neo_held_from_pad computes the existing router's nine-bit mask.
The native adapter reads the identified current array and threshold
without writing either. It requires a separately established fresh
sample flag; an invalid/stale sample returns false and a non-neutral
mask. Never infer fresh from a zero array, a captured-event gap or
controller absence. Before activating the gate, establish the real
pad-update/connection lifecycle, including removal/reconnect, and
whether a snapshot before or after the native poll is appropriate.
Do not clear ownership on invalid input except through the established
object destruction/mode-change abort path. No hook is installed.

Host reproduction:
    cd tools/native
    cc -std=c99 -Wall -Wextra -Werror -O2 neo_held_rev0.c test_neo_held_rev0.c -o test_held
    ./test_held
    cc -m32 -ffreestanding -fno-stack-protector -fno-pic -O2 -Wall -Wextra -Werror -c neo_held_rev0.c -o held.o
    size held.o
    nm -u held.o

Observed PASS for all mapped buttons, both cancel slots, signed axis
limits/deadzone equality, combined inputs, and invalid samples, using
local copies of the committed sources. Freestanding i386 object
compiled: 540 bytes text/readonly/unwind, zero data/BSS, no undefined
symbols. Direct valid native memory reads are not host-executed;
there is no console RAM or frame-time measurement.

The six byte-range CRCs in tools/audit_neo_held.py were calculated
directly from the CRC-verified repository XBE. The read-only Python
audit wrapper itself has not been run against a local full binary.
Continue by qualifying sample freshness and the native frontend
text/line backend and selection lifecycle; do not install the input
gate or claim a working selectable Crystal Config row yet.
