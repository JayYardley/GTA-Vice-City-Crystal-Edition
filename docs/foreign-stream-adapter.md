# Rev0 physical stream adapter (development only)

The isolated assembly in tools/native/foreign_open_rev0.S is a building
block for load-only dual-Title-ID support, not an installed XBE patch.

## Native evidence

Fresh bytes from source/Rev0/34903733.xbe (clean Rev0, expected CRC32
83A9CDC8), mapped by section:

| VA | Raw offset | Bytes | Meaning |
|---|---|---|---|
| 00130F18 | 00120F18 | E8 2F 07 00 00 | Validator's shared open |
| 001310E2 | 001210E2 | E8 65 05 00 00 | Actual gameplay load's shared open |
| 00131705 | 00121705 | E8 69 88 06 00 | Native path-based stream open |
| 0029ADD8 | 00296ED8 | 72 62 00 | Native rb string |

The shared helper at 0013164C consumes logical name in EAX and mode on
the stack. At 001316EB it pushes the mode, at 00131702 it pushes the
resolved path, calls 00199F73 and pops both arguments. The adapter
constructs a stack-local physical Data.b path and calls that same
native stream opener with the original rb string. It returns the same
kind of stream pointer as the shared helper; no Win32 HANDLE is passed
to the game's stream readers.

crystal_open_foreign_rb accepts a pointer to a readable 17-byte record
containing exactly X:\, twelve hexadecimal characters, a trailing
backslash and NUL. It rejects malformed paths and NULL; the caller must
establish alternate mount ownership, lifetime and physical selection
before calling it. No raw logical-name inference, write-mode access,
directory creation, or native fallback on a failed foreign open.

crystal_route_read is a new explicit dispatch ABI, not a drop-in
replacement for either existing CALL: EAX is the native logical name,
EDX is the trusted foreign directory (zero for native), stack mode
argument is unchanged. Native routes tail-jump to 0013164C. Foreign
routes only accept the verified rb pointer. The wrapper preserves the
native caller-cleanup stack layout. A future call-site trampoline
must explicitly establish EDX, never rely on its incoming value.

## Build and test

From repository root, GNU binutils:

    as --32 -o /tmp/foreign.o tools/native/foreign_open_rev0.S
    ld -m elf_i386 -Ttext 0x5d4000 -e crystal_route_read \
      --defsym native_shared_open=0x13164c \
      --defsym native_stream_open=0x199f73 \
      --defsym native_rb_mode=0x29add8 \
      -o /tmp/foreign.elf /tmp/foreign.o
    objdump -d -M intel /tmp/foreign.elf

The example link address is illustrative, not an allocation in a
patched XBE. This assembled and linked successfully, with 164 bytes
of code. Disassembly confirmed both native targets, rb pointer,
tail-jump, stack cleanup and callee-saved registers.

The separate no-libc i386 regression harness links against fake
native openers:

    as --32 -o /tmp/test.o tools/native/test_foreign_open_rev0.S
    ld -m elf_i386 -o /tmp/test_foreign /tmp/foreign.o /tmp/test.o
    /tmp/test_foreign

Use qemu-i386 /tmp/test_foreign on a host without native i386 ELF
execution. Exit zero indicates success; exit one indicates a failed
assertion. Coverage includes physical-path construction, malformed
path rejection, null input, register/stack preservation, native
pass-through, foreign write-mode rejection, repeated reads and
propagation of an open failure without native fallback.

The harness assembled and linked but could not execute in the current
host (Exec format error; no qemu-i386 available). Its assertions have
NOT passed yet. Both committed assembly blobs match the local assembled
source files. No retail or diagnostic XBE was changed.

## Next integration gate

Keep native enumeration's validator calls on the native route. Only
the explicit preparation path (00130E38) may establish foreign
selection scope for the validator's open at 00130F18. Bind the
selected row to a copied physical path, retain the same identity
through the actual load at 001310E2, and clear it on cancellation,
validation failure or completed load. Failed foreign opens must
never become native logical-name opens. Do not enable the gameplay
hook until mount ownership/lifetime, stale selection rejection and
both-open consistency are established. Preserve the checksum and
20-byte signature comparisons and do not accept genuine Rev1 SCM
layout until the compatibility analysis supports it.

The adapter does not establish that the real Xbox CRT stream opener
accepts X: paths; that is a runtime qualification requirement.
