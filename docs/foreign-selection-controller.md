# Foreign selection lifetime controller (development only)

This adds a private physical selection scope, not an installed patch.
The C controller is compiled as freestanding i386 and the assembly
bridges connect it to the existing native stream adapter. No original
XBE or diagnostic output has been changed.

## Selection contract

Keep the native eight-slot bank separate from the foreign bank. Each
foreign row must carry its physical X: directory and a nonzero bank
generation. The mount owner and generation DWORDs live in private
persistent storage. Increment the generation before a bank rebuild,
unmount or remount; never reuse a generation while a stale row survives.
The selected row must be a trusted bank record, not a logical name or
an arbitrary address. Keep the mount owned for both reads.

Allocate a zero-initialized private 36-byte scope on Xbox. Selection
copies exactly 17 bytes (including NUL), checks the directory syntax,
checks the mount token, and checks the row generation. Its path is not
a pointer into a mutable menu row. The state machine requires:

    select -> begin_validation -> validation open -> note_open
           -> finish_validation(success=1, closed=1)
           -> begin_load -> gameplay open -> note_open
           -> finish_load(success=1, closed=1) -> clear(closed=1)

Invalid transitions latch REJECTED; failed opens cannot fall back to
native names. Cancellation/failure requires an explicit clear after
all associated handles have closed. The scope is not a mount manager:
caller must serialize all operations, avoid reentrant callbacks and
hold ownership until every handle is closed. The generation and owner
pointers must stay readable. Pending opens cannot be cleared. Never
call the controller from untrusted menu data or on concurrent threads.

## Bridge ABI and native boundaries

crystal_validation_route and crystal_gameplay_route use EAX for the
original logical name, EDX for the private scope (zero ONLY when the
operation was explicitly native), and the original mode on the stack.
Both retain caller cleanup. Native dispatch tail-jumps to 0013164C.
Foreign dispatch uses the copied physical path, and only the existing
rb adapter may reach 00199F73. Failure returns NULL without a native
fallback. A stale/cleared non-null scope is still foreign.

These are not direct replacements for the CALLs at 00130F18 and
001310E2. The future preparation wrapper at 00130E38 must establish
validation context, while the enumeration validator call at 00131462
must explicitly take the native route. The gameplay wrapper must
check begin_load before any game-state restoration. Bind the selected
row at the actual UI selection boundary and audit every cancellation,
error and close path before installing either hook. Do not convert a
failed selection to a null scope. Keep the native save/delete paths,
global U: pointer, checksum and signature comparisons untouched.

Directory identity is NOT payload immutability: this scope prevents
menu-row and mount-generation confusion, but does not yet prevent
Data.b replacement between validation and loading. A stable read or
verified file-identity/content gate is still required before authorizing
gameplay, as is the genuine Rev1 SCM/signature compatibility work.

## Qualification

Run host tests (assertions enabled):

    gcc -std=c11 -O2 -Wall -Wextra -Werror -DCRYSTAL_SCOPE_TEST \
      -fsanitize=undefined -o /tmp/crystal_scope tools/native/foreign_selection_rev0.c
    /tmp/crystal_scope

Passed on the current host, including successful two-open lifetime,
copied path after row reuse, stale generation, lost mount ownership,
wrong stage, duplicate open/selection, malformed path, failed open,
failed validation, failed close confirmation, cancellation and clear.

Compile and link the isolated i386 code from repository root:

    gcc -m32 -march=i386 -std=c11 -Os -ffreestanding -fno-pie -fno-pic \
      -fno-stack-protector -fno-asynchronous-unwind-tables \
      -mpreferred-stack-boundary=2 -mincoming-stack-boundary=2 \
      -Wall -Wextra -Werror -c tools/native/foreign_selection_rev0.c -o /tmp/scope.o
    as --32 tools/native/foreign_selection_route_rev0.S -o /tmp/route.o
    as --32 tools/native/foreign_open_rev0.S -o /tmp/open.o
    ld -m elf_i386 -Ttext 0x5d4000 -e crystal_validation_route \
      --defsym native_shared_open=0x13164c \
      --defsym native_stream_open=0x199f73 \
      --defsym native_rb_mode=0x29add8 \
      -o /tmp/selection.elf /tmp/scope.o /tmp/route.o /tmp/open.o

Passed compilation and static linkage with no undefined symbols.
Reference code sizes: controller 702 bytes, route bridges 72 bytes,
previous adapter 164 bytes; combined 938 bytes. Disassembly confirms
the native tail jump and foreign-only scope check, mode forwarding,
cdecl cleanup and preservation of EBX, ESI and EBP. Reference link
address is illustrative and overlaps the existing diagnostic placement;
no allocation or executable injection is implied. Code sizes may vary
with compiler version.

The host still rejects ELF32 execution, and qemu-i386 is unavailable.
The C host assertions do not execute the i386 assembly bridges or
prove Xbox stream behavior. Native route regression, diagnostic boot,
mount/read tests, menu integration and same-payload validation remain
unqualified. Do not distribute this as a playable save patch.
