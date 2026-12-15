# Rev0 Neo input ownership gate

Status: retail statically verified callsite evidence; assembly source built
and linked locally, not installed in an XBE. The real menu entry, native
render adapter, controller ownership lifecycle, and execution qualification
remain outstanding. No retail file, test XBE, save, or EEPROM was changed.

## Retail evidence

Fresh repository Rev0 34903733.xbe read: 3,067,904 bytes, CRC32 83A9CDC8.
The following are VAs, not offsets. The Neo button registration routine at
0x182FB0 calls 0x1B13D0 with object+offset, name, type 3, and object+4
as arguments. The fifteen consecutive fields are:

| Object offset | Name |
| --- | --- |
| 10 | btUp |
| 14 | btDown |
| 18 | btLeft |
| 1C | btRight |
| 20 | btSelect |
| 24 | btCancel |
| 28 | btX |
| 2C | btLTrigger |
| 30 | btRTrigger |
| 34 | btVirtualMap |
| 38 | btVirtualBriefs |
| 3C | btVirtualStats |
| 40 | btVirtualControls |
| 44 | btVirtualAudio |
| 48 | btVirtualDisplay |

Offsets are hexadecimal. The next field +4C is already tested and updated
as a byte in the object lifecycle (e.g. 0x182F6E, 0x182FAB). Therefore
appending a sixteenth field in place would overwrite existing state.
The authored animation/event system needs a separate Crystal selection
state, not an invented unused retail slot. No original button is stolen.

At 0x182E62 the active Neo object's update calls the physical input poll
0x1830D0 with EBX containing the object. This poll produces indices 0–8.
The 14 direct call instructions listed in tools/audit_neo_input.py all
target 0x1832E8, whose custom ABI is EAX=object, EDX=index, one DWORD
stack parameter (the physical calls push 0x80), RET 4. It reads
[object+4] and [object+0x10+index*4], and uses callback 0x1832B3 via
0x1AF4E0. There are three other direct calls at 0x184573, 0x184FB9 and
0x18507F; leave them intact. Do not globally detour 0x1832E8 because
those other callers can dispatch events programmatically. Callback
registration at 0x184EC7 pushes 0x184A0E; the handler compares the event
ID at [arg+8] against initialized globals and includes StartMain,
StartControls, StartAudio, and StartDisplay. It is not yet a safe
entry/return state selector.

## Implemented source

tools/native/neo_input_gate_rev0.S is a narrow call replacement. When the
owner is null or the object differs, it tail-jumps to the exact original
dispatcher, restoring EFLAGS and not changing the input arguments or stack.
When the current object is explicitly owned by Crystal, it consumes the
physical event and sets a bit 0–8 for later processing on the frontend
thread. Invalid indices in owned mode are ignored, never used to address
arbitrary memory. It uses no heap, no FPU/SSE changes, no extra render
target and no C callback in the per-event path. The bitset coalesces
same-index events until drained; it is not an ordered queue. Drain once
per qualified poll boundary, not per arbitrarily chosen render frame.

Future host integration must:
- link the two DWORDs in writable storage, initialized to zero;
- set the owner only after entering the newly registered Crystal row with
  a live Neo object and confirmed presentation; clear pending bits first;
- handle simultaneous inputs explicitly (Back takes precedence, conflicting
  directions cancel), map native indices to CE_Input, and preserve repeat
  behavior across polls;
- keep ownership through the activating/releasing button edge, prevent
  select/back leaking into the parent menu, and clear ownership before
  the object is destroyed or mode changes; do not retain stale pointers;
- restore exact native focus, sound and menu state on exit; abort preview
  on mode change; never touch the retail dispatcher or unrelated callers.
Until these conditions and the renderer are qualified, DO NOT install
the hook or enable ownership. A gate is not a working Crystal Config button.

The read-only audit requires clean Rev0, verifies signatures and strings,
and prints all 14 physical callsite file offsets. It deliberately has no
patch output. The retail bytes and mapping were checked directly from the
repository binary; this new Python audit wrapper is not yet executed on
the full file in this host session.

## Local qualification

GNU as --32 and ld -m elf_i386 succeeded. Linked test placement text
0x600000/data 0x610000 (illustrative ELF addresses only), disassembly
verified native tail JMP to 0x1832E8, EFLAGS restore on both paths and
RET 4 on the capture path. Object size: 35 bytes text, 8 bytes data.
These are not total XBE overhead or measured frame time.

Fixture, on a Linux host supporting i386 ELF execution:

    cd tools/native
    as --32 neo_input_gate_rev0.S -o gate.o
    as --32 test_neo_input_gate_rev0.S -o test_gate.o
    ld -m elf_i386 -e _start -Ttext 0x600000 -Tdata 0x610000 --section-start=.native_stub=0x1832e8 gate.o test_gate.o -o test_gate
    ./test_gate

The fixture assembled/linked, but execution here returned Exec format
error. It checks forwarding, same-object capture, invalid index, other
object forwarding, stack balance, registers and carry preservation.
No fixture runtime PASS, emulator or console test is claimed.

## Next binding

Qualify the native text/line draw and menu focus state, then implement a
genuinely selectable Crystal Config row with its own selection state.
Route Screen Calibration through the existing controller and draw adapter.
The genuine HUD/FONTS dictionaries remain required for accurate sample art.
The INI path stays T:\\CrystalHD.ini; no schema or save behavior changes
are made in this source revision.
