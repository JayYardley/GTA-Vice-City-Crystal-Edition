# Crystal Neo input router

Source-level host-tested continuation of neo-input-gate.md. No XBE
integration or stock hardware claim.

The 14 physical input callsites, three excluded callers, four function
signatures, original poll call and all fifteen button strings in the
committed audit were independently rechecked against the CRC-verified
Rev0 repository bytes. All matched. This was an equivalent direct byte
check, not execution of the Python audit on a local full XBE.

The router uses the existing CE_Input enum. The native event bitset
is processed once after a qualified physical poll. Select/Back take
priority over directions; Back wins if both are captured. Opposing
directions cancel within their axis. At most one semantic action is
emitted per poll. Repeats on subsequent polls remain possible. Proposed
mapping: btX hides/shows the panel, btRTrigger cycles the safe corner;
btLTrigger is consumed while owned but unassigned.

Zero-initialize CE_NeoRouter. ce_neo_begin requests a neutral-release
barrier; the host must assign the live owner and clear captured bits
before interception. An actual current-held mask (not absence of
repeat events) must be independently qualified. Wait for a valid
neutral poll without captured events before accepting inputs.
On CE_EXIT from ce_config_step, request exit, but keep input ownership
until CE_NEO_RELEASE_OWNER; then restore the exact parent selection and
clear both gate DWORDs. While waiting, no Crystal actions are emitted.
If the object is being destroyed or presentation changes, host must
clear gate ownership and queued actions, abort the router and abort the
configuration controller. Do not restore the previous mode's geometry.

This does not qualify the actual native held-state query, frontend
render callback, new selectable row, persistence transaction, or focus
restoration. Never turn on the gate until those contracts are complete.

Host test used local copies of the exact router sources and matching
CE_Input declaration. Observed PASS for release barriers, simultaneous
input precedence, conflicting directions, repeats, and forced abort.
Freestanding i386 compilation with -O2 -Wall -Wextra -Werror,
-fno-stack-protector and -fno-pic: 485 bytes text/readonly/unwind sections,
zero data/BSS, no undefined symbols. Router state is one enum.
Together with the 35-byte gate and eight-byte writable data, this
remains small; these are not total XBE size or measured runtime costs.

Reproduce:
    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror neo_input_router.c test_neo_input_router.c -o test_router
    ./test_router
    cc -m32 -ffreestanding -fno-stack-protector -fno-pic -O2 -Wall -Wextra -Werror -c neo_input_router.c -o router.o
