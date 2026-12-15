"""Read-only retail Rev0 Neo source-selection and update-order evidence.

Original source/Rev0/34903733.xbe, 3067904 bytes, CRC32 83A9CDC8;
blob 2d08f18b3b00c1dce5db0f1b64a34ef9d07c02fc at e9e8da6.
This audit does not establish dynamic ownership or install hooks.

SOURCE SELECTION
0x935C2 polls the controller manager, obtains selector object 0x52F6D8
from 0x18928B, calls 0x1892D4, then converts pad 0x441058 via 0x9379A
with selector zero. 0x18928B is lazy initialized; do not invoke it just
to observe state. Its initializer sets +8, +0x10 and +0x18 to -1.
0x1892D4 uses +8 (VA 0x52F6E0) as the current port, +0x18 as the
previous port, +0xC as a selection flag; +0x14 gates selection logic.
The unselected path scans four handles and tests activity via 0x18A041.
Selection is not necessarily port zero. Removal can set +8 to -1,
and the later branch can restore a previous still-connected port.
0x93854 and other conversion calls use 0x189457; its ESI is the
selector object and EBX is the input index. It loads [ESI+8] and passes
that port in EDX to 0x189E0C, manager in ECX and index in EAX.
0x189E0C checks the handle at manager+4*port, then dispatches input
reads; the raw state stride is 0x16 bytes.

IMPORTANT: 0x189457 returns zero for an unselected port. Also, if
the requested index equals [ESI+0x10] (VA 0x52F6E8), it suppresses
the value until the underlying input is zero, then sets +0x10 to -1.
0x8E5A0 explicitly sets +0x10 to 0xA during the menu-opening path.
Therefore a successful hardware read and zero converted state do not
alone prove physical release. The future mapping_known input to
ce_neo_poll_finish must require a valid selected port, successful
read for that port, stable port/handle identity, and no suppression
during conversion. Conservatively reject any active suppression
at conversion entry, even if it clears before dispatch. Reject
unproved intervening pad/selector mutations. Existing all-port
freshness policy stays in place until runtime qualification.
Do not write the selector or remove native suppression.

UPDATE ORDER
0x8F892 -> 0x8E557 -> 0x8E55A calls the poll/conversion routine.
The conditional menu-opening branch calls 0x185117 at 0x8E5BD;
0x185182 calls 0x182DA5 before its conditional late poll at 0x18519E.
0x8E5C7 also calls 0x186D59, which updates three Neo objects
at 0x186D61/6B/75 using 0x182DA5. Thus neither a rendered frame nor
a call to 0x182DA5 alone is a unique physical input epoch.
Another path polls at 0x8FB76 and conditionally calls 0x186D59
at 0x8FBE7 after other calls. These intervening calls have not all
been audited for pad writes. 0x182E62 is the call into 0x1830D0,
after the top-object and active-state checks. A future hook must
qualify owner identity and intervening writes, consume a fresh token
at most once, and must not credit a later poll to an earlier dispatch.
The call at 0x185163 -> 0x94025 -> 0x1894C1 -> 0x18A256 clears
per-port output words and submits native output, not a new input poll.
No additional hardware polling or gameplay-wide work is proposed.

Status: static source mapping and direct call edges established.
Original executable re-fetched and verified; 13 range CRCs and
20 direct CALL destinations independently checked from decoded bytes.
The Python CLI below has not been executed against a local full XBE.
Dynamic owner/epoch pairing, complete intervening-write audit,
native text/primitives, selectable row, and INI activation remain
unqualified. No XBE changes, hardware tests or release artifact.
"""
import argparse
import struct
import zlib
from pathlib import Path
from audit_neo_poll import audit as audit_poll

REGIONS = (
    (0x8E557, 0x20B, 0xC523CB3A),
    (0x8F871, 0x26, 0xB42EBF87),
    (0x8FB76, 0x76, 0xC74D18FF),
    (0x186D59, 0x2D, 0x2FA19FCF),
    (0x185117, 0x104, 0xAC10F85D),
    (0x1892D4, 0x183, 0x754F2DF2),
    (0x18928B, 0x49, 0x30F3470D),
    (0x189457, 0x49, 0xF874A8A4),
    (0x189E0C, 0x6E, 0xB4740513),
    (0x94025, 0x20, 0x4F274C72),
    (0x18A256, 0x40, 0xDC3F273F),
    (0x182DA5, 0x120, 0x91D4ED2A),
    (0x1830D0, 0x220, 0x970291B9),
)
CALLS = (
    (0x8F892, 0x8E557), (0x8E55A, 0x935C2),
    (0x8E5BD, 0x185117), (0x8E5C7, 0x186D59),
    (0x185182, 0x182DA5), (0x18519E, 0x935C2),
    (0x8FB76, 0x935C2), (0x8FBE7, 0x186D59),
    (0x186D61, 0x182DA5), (0x186D6B, 0x182DA5),
    (0x186D75, 0x182DA5), (0x182E62, 0x1830D0),
    (0x935CC, 0x18928B), (0x935D2, 0x1892D4),
    (0x935DE, 0x9379A), (0x93854, 0x189457),
    (0x189470, 0x189E0C), (0x185163, 0x94025),
    (0x94035, 0x1894C1), (0x1894D2, 0x18A256),
)

def audit(data):
    if len(data) != 3067904 or zlib.crc32(data) != 0x83A9CDC8:
        raise ValueError("Expected exact Rev0 retail XBE")
    tuple(audit_poll(data))
    def u(off):
        return struct.unpack_from("<I", data, off)[0]
    base, count, table = u(0x104), u(0x11C), u(0x120)
    sections = []
    for i in range(count):
        p = table - base + 56*i
        sections.append((u(p+4), u(p+12), u(p+16)))
    def read(va, size):
        for start, raw, length in sections:
            if start <= va and va + size <= start + length:
                off = raw + va - start
                if 0 <= off and off + size <= len(data):
                    return data[off:off+size]
        raise ValueError("Unmapped VA %08X" % va)
    for va, size, expected in REGIONS:
        if zlib.crc32(read(va, size)) != expected:
            raise ValueError("Source region mismatch at %08X" % va)
    for va, expected in CALLS:
        op = read(va, 5)
        if op[0] != 0xE8 or va + 5 + struct.unpack_from("<i", op, 1)[0] != expected:
            raise ValueError("Direct call mismatch at %08X" % va)
    return len(REGIONS), len(CALLS)

def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("xbe", type=Path)
    args = parser.parse_args()
    regions, calls = audit(args.xbe.read_bytes())
    print("PASS: %d source regions and %d direct calls; no writes." % (regions, calls))

if __name__ == "__main__":
    main()
