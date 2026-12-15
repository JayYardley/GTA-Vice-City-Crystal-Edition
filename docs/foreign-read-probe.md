# Foreign physical-path read diagnostic

## New static audit (clean Rev0 CRC32 83A9CDC8)

The three references to the native U:\\ pointer (VA 002C58F8; file offset
002C1BD8, pointing at VA 002B04C4) are not interchangeable:

| Instruction VA | Consumer | Interpretation |
|---|---|---|
| 001311F0 | call 001311F6 -> 0019352E | Native save deletion in the save writer; followed by opening mode wb |
| 0013138B | call 00131391 -> 001935FE | Shared native enumeration |
| 001316BC | call 001316C2 -> 001932CB | Shared XCreateSaveGame-style open/path resolution |

The shared open entry 0013164C accepts a logical save name in EAX and a
mode string on the stack. Its helper at 00131624 tests a/A/w/W/+; the
disposition at 001316B7 is 3 for read-only and 4 for write-like modes.
The SDK helper 001932CB resolves a directory from a logical display
name; the 3 branch checks existing SaveMeta.xbx, while the other branch
can create directories and metadata. It appends Data.b and calls
00199F73. The Data.b pointer at 002C58F4 maps to raw offset 002C1BD4
and points to 002B04D0. Do not patch the global U:\\ pointer or redirect
the shared open helper. Preserve physical directory identity; duplicate
logical names are not safe identifiers.

The native load validation at 00130EBA uses rb through 0013164C
(call at 00130F18), reads blocks, and updates validation scratch globals.
It is invoked both from load preparation 00130E05 (call 00130E38)
and native enumeration (call 00131462). Subsequent actual state loading
also uses rb through 0013164C (call 001310E2). A final load-only hook
must route both validation and actual read consistently and leave
writer/delete untouched. Do not treat prefix inspection as validation.

## Read-only probe

    python3 tools/build_mount_probe.py --read-probe --link-test
    python3 tools/build_mount_probe.py --read-probe --output crystal-read-probe.xbe

The existing mount and count modes retain their behavior. The new mode
implies --scan and uses the same dedicated .crdiag section, alternate
certificate slots, once-only hook and mount ownership policy. Native
XGAME_FIND_DATA physical path is at +0x140 (verified path construction
and termination in 001930EE). The probe accepts only X:\\ followed by
exactly twelve hexadecimal characters, a trailing slash and NUL.
It copies that physical identity into a private record and opens its
Data.b directly using the Rev0 SDK CreateFileA at 001911F8
(GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING), not the game save helper.
It reads exactly 0x20B bytes using ReadFile at 00191665, and closes
using CloseHandle at 001921D4. All three are evidenced by direct calls
from existing native metadata-reading code. The code stops prefix reads
after eight entries but continues counting up to 256. If a data handle
cannot be closed, it stops enumeration, attempts to close the search
handle, retains the owned X: mount and reports scan status 5. Reboot
before further tests. No file writes, game slot changes or load calls.

RD01 memory state (address printed by builder), header: magic
0x31304452 and capacity 8; records start at +8, stride 52 bytes:

| Record offset | Meaning |
|---|---|
| 00 | Physical directory, 16 ASCII bytes, not NUL-terminated |
| 10 | Status: 0 unattempted, 1 rejected path, 2 open failure, 3 read failure, 4 short read, 5 complete prefix |
| 14 | Open/read last-error, if failed |
| 18 | Bytes read |
| 1C | First block size |
| 20 | SCR tag |
| 24 | Global allocation size |
| 28 | Embedded global jump target |
| 2C | Close result (valid only after open succeeded) |
| 30 | Close last-error (valid only if close failed) |

Expected for each supplied foreign fixture: status 5, bytes 0x20B,
first block size 0xAB60, SCR tag 0x00524353, global size and jump
0x8620, close result nonzero. This is only a prefix fingerprint,
not proof of valid SCM layout, file integrity, signature or loadability.
Genuine Rev1 may show 0x8628; genuine sample remains unqualified.
Record count and scan status are separate from the read statuses.

Static GNU i386 assembly/link test: read payload 1512 bytes, CRC32
773B03F0; hook 005D4129, scan state 005D42A4, RD01 state 005D4440.
Count-only payload still 680 bytes / C0CA107F. The exact new builder
and full output XBE still require execution against clean input binaries;
xemu and console tests remain outstanding. No source file is modified
by the builder. This diagnostic is intentionally not a playable release.

### Independent full-image reconstruction

A second byte-level implementation reconstructed the diagnostic XBE from
both repository binaries and the linked 1512-byte payload. It verified
both clean source CRCs (83A9CDC8 and 72FFA66D), all nine read-probe
dependency fingerprints, the original hook bytes, zero-filled header
allocation, all 31 original section digests and all 32 output section
digests. Reference output: 3,072,000 bytes, CRC32 **4D51141E**.
The reference reconstruction is not a run of the Python builder or a
runtime test. Neither retail source was modified.


### Native validation and load qualification

A fresh disassembly of the clean Rev0 XBE establishes additional constraints
for a future load-only redirect. The original validator at 00130EBA clears
the signature scratch at 003CFF2C..003CFF3F and checksum at 003C6F58,
starts XCalculateSignatureBegin with flags zero at 00130EE6, and stores
its handle at 003CFF28. It uses a shared block buffer at 003614F8 and
updates the native signature with each four-byte length and padded payload
(00130FCC / 00130FE4). The final trailer is read at 00131054 / 0013105F;
00131096 attempts a one-byte read and requires failure, then 001310A6
compares the checksum and 001310B5 compares all 20 signature bytes.
Only success publishes the first-block value to 003CFF48 at 001310BC.
The native validator is therefore not a side-effect-free discovery API.

The actual load routine begins at 001310C5, retrieves the selected logical
name from 003C6538, opens it again at 001310E2, and immediately begins
game-state restoration after its initial 0x3E7-byte read. Any foreign
physical path selection must survive both opens; do not infer the chosen
physical directory from the logical name alone. Do not invoke this path
from enumeration. A later redirect must be scoped to explicit selection
and must not change the shared U: pointer or writer/delete paths.

A host-only qualification tool, tools/qualify_foreign_save.py, classifies
candidate files using full bounded container inspection, additive checksum,
signature matching, SCR header, and observed Rev0 block layout. It can
inspect the supplied foreign archive or a standalone Data.b:

    python3 tools/qualify_foreign_save.py --self-test
    python3 tools/qualify_foreign_save.py
    python3 tools/qualify_foreign_save.py --file /path/to/Data.b

Ten synthetic cases passed locally against an extracted copy of the
repository audit helper's parsing and signing functions. The committed
classifier blob matches the tested file. The real-archive run has not
been executed in this pass. The fixed block-length checks are conservative
fixture-derived gates, not proof of every valid retail save layout.
The guessed Rev1 +8 main-header displacement is recorded only as a
hypothesis; all Rev1-layout saves remain on hold. Every result explicitly
denies load/write authorization. No changes to the installed XBE, source
files, slot arrays, signature verification or runtime behavior.
