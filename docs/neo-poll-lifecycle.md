# Rev0 Neo controller polling and freshness

Status: static retail evidence and host-tested conservative freshness tracker.
No hook installed, no XBE generated. Actual controller-to-pad mapping and
frontend update binding are still required. Original XBE blob
2d08f18b3b00c1dce5db0f1b64a34ef9d07c02fc at parent
58cb4a30682669df73622fa60b82db5afb130a7d independently decoded to
3,067,904 bytes, CRC32 83A9CDC8. Addresses below are virtual addresses.

## Hardware poll and conversion

0x935C2 calls 0x189B3D (lazy controller manager), 0x189C44 (hardware
poll), 0x18928B (another lazy object), 0x1892D4 (input selection/processing),
then 0x9379A with pad base 0x441058 and selector zero. 0x9379A
copies 46 bytes from pad+0x18 to pad+0x46 before converting input into
the current slots. Other callers and branches can also mutate the pad.
Do not use a read of the array alone to infer that a poll occurred.

0x189B3D returns the manager at 0x530560. Four handle DWORDs start at
+0. The loop at 0x189C4E reads each nonzero handle and passes its
22-byte buffer at manager+0x10+port*0x16 to the native state-read
routine 0x288D7C, via CALL at 0x189C57. It does not test EAX before
calling 0x189D2F twice. The wrapper has distinct return codes for
invalid/unavailable state (e.g. 0x57 and 0x48F); it ends with RET 8.
A future observer must preserve this ABI, return value, flags and
live registers, without changing the original game's error handling.

At 0x189C7B, the loop obtains insertion/removal masks via
0x288CAD, passing manager+0x180 and +0x184. If changes are reported
it calls 0x189CA0. This routine closes removed handles via 0x288D70,
zeros the corresponding handle and a 20-byte per-port derived region
starting at manager+0x18C, and opens inserted handles via 0x288D1A.
A controller inserted after the reads cannot be credited with a successful
read in that cycle. Do not infer removal solely from a changed handle mask:
even same-port replacement may preserve the mask. No extra XInput call.

## Frontend boundary caution

0x182DC6 onwards checks live object+4, +0x4C, and later compares
the top object at 0x187712 to ESI and checks +0x60 before CALL
0x182E62 to 0x1830D0. This qualifies the physical poll object check,
not the complete frontend ownership lifetime.
0x185182 calls the 0x182DA5 object update before the conditional
0x18519E call to 0x935C2. Thus the late frontend poll cannot be
assumed to supply the input for the earlier Neo dispatch.
0x8E55A is another caller of 0x935C2; its complete scheduling,
any intervening state writes, controller selection/remapping and
the exact epoch to consume remain to be established. 0x1892D4 has
multi-port selection branches; do not assume port zero drives Neo.

## Conservative observer source

The pure tracker in tools/native/neo_poll_fresh_rev0.c is deliberately
unbound from the XBE. A qualified owner-side integration must begin an
epoch before the existing hardware poll, record each native read result,
and finish only after the same update converted the intended source into
0x441070. The epoch is a frontend update identity, not render FPS,
repeat events, a timer or zero pad state. Require all connected handles
to succeed as a conservative policy until contributing ports are known.
Require unchanged topology and no connection event; a new poll
invalidates a previous ready token. Take the token exactly once at
the verified Neo boundary and pass its result to the held-state decoder.
Invalidate on owner destruction, mode change, missed update or abort.
Do not consume a stale token in the next frame. A failed token must not
be treated as released input. Keep all of this disabled outside the
Crystal input ownership lifecycle. The tracker does not itself install
an observer, generate epochs, check native memory or prove the mapping.

Host test (local copies of the committed C sources):
    cd tools/native
    cc -std=c99 -Wall -Wextra -Werror -O2 neo_poll_fresh_rev0.c test_neo_poll_fresh_rev0.c -o test_poll
    ./test_poll
    cc -m32 -ffreestanding -fno-stack-protector -fno-pic -fno-asynchronous-unwind-tables -fno-unwind-tables -Os -Wall -Wextra -Werror -c neo_poll_fresh_rev0.c -o poll.o
    size poll.o
    nm -u poll.o

Observed PASS across all 15 nonempty port masks, zero/invalid masks,
read failures, missing/duplicate/unexpected reads, topology changes,
conversion and mapping flags, epoch mismatches/wrap, stale/repeated
consumption and abort. Host state 8 bytes; i386 object 222 bytes text,
zero data/BSS, no undefined symbols. These are not total hook overhead
or measured Xbox performance. All twelve new audit range CRCs were
calculated from the verified retail binary; Python audit wrapper not
yet run against a local full XBE.

Next: establish the actual source selection and earlier poll/Neo update
ordering; qualify the native text and primitive draw calls and select
Crystal Config without modifying existing Neo object fields. No release
hook, menu row, renderer binding or persistence activation until qualified.
