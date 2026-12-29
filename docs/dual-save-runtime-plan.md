# Dual-title runtime save discovery

Target: clean Rev0 34903733.xbe, CRC32 83A9CDC8, title 5454000F.
Keep the title ID, primary signing key and ordinary save writer unchanged.
The alternate root is 54540073. The user must not need a PC-side migration
step to discover compatible saves.

## Native evidence

All code addresses below are VAs in the clean XBEs. Both .text mappings
have VA minus file offset = 0x10000.

| Item | Rev0 | Rev1 |
|---|---|---|
| Enumeration entry | 00131345 | 00131936 |
| Slot state array (eight DWORDs) | 003C6E38 | 003C7940 |
| Slot metadata stride 0x8C | 003C6030 | 003C6B38 |
| Slot name stride 0x100 | 003C6638 | 003C7140 |
| Native U:\ pointer | 002C58F8 | 002C5EB8 |
| Data.b pointer | 002C58F4 | 002C5EB4 |

Enumeration initializes eight state entries and clears the corresponding
metadata and names. Do not increase loop bounds without relocating and
auditing all consumers. Direct enumeration callers in Rev0: 00185BD4,
00185C37, 00185DCE, 0018603B, 00186C4A. Rev1: 0018673D, 001867A0,
00186937, 00186BA4, 0018780D. The shared entry can become a dispatcher,
but each consumer must be traced before assigning load/save/delete context.

Rev1 explicitly attempts the equivalent of
XMountAlternateTitleA("U:\\", 0x5454000F, outputDrive).
It initializes a stack string to X:\ at 0013197F. The mount call at
00131998 targets 0019455F. It then calls the save enumerators at
001319B5 -> 00193F74, 001319C9 -> 0019407E, and closes the enumeration at
001319D3 -> 001940C5. It only unmounts after mount success
(001319E7 -> 00194722); the count is kept separately from the native list.
The native directory scan starts at 001319F6. This is not a direct
foreign-save loader. In particular, the old implementation attempts the
alternate enumeration even after a failed mount; do NOT reproduce that
behavior because the initialized X:\ may not belong to us.

The SDK-style mount body checks the certificate's alternate title list
(beginning at certificate+0x5C). Both clean certificates are at file
offset 0x184, size 0x1EC, with all 16 alternate title IDs zero. Therefore
the existence of the Rev1 code alone is NOT proof that its mount succeeds
on a console. The matching Rev0 mount routine has not been established;
its Rev1 byte signature was not found in Rev0. If backporting the helper,
resolve every relative call, absolute string address, thunk ordinal and
global, not just the entry point. Rev1 mount includes indirect kernel
ordinals 289, 203, 215, 187, 301 and an internal call at 001946F2 to
00195881. The unmount path includes 289, 69, 301. Confirm Rev0 equivalents
and missing imports before injecting code.

The certificate has a candidate alternate ID slot at file offset
0x1E0 and corresponding 16-byte alternate signature-key slot at 0x254.
Populate the latter, if required by a verified alternate-title API,
from the user's genuine Rev1 certificate rather than embedding a key in
the public repository. Preserve Rev0 certificate+0x08 and +0xC0.
A certificate change by itself is NOT a working dual-save patch.

Rev0 native U:\ pointer has references at 001311F2, 0013138D,
001316BE; Data.b pointer at 001316CC. These must be audited before any
path redirect. Do not globally replace U:\, because that risks directing
writes to foreign storage. Prefer explicit root per read operation.

## Interaction with mod save environments

The ordinary native/foreign bank selection below is the no-mod (vanilla)
policy. When any mod is enabled, the pinned mod-configuration bank is the
only visible and writable bank. Retain the same title identity and native
signature validation. Never use vanilla or foreign enumeration as a fallback
for an empty, inaccessible or invalid mod bank. Resolve and validate the
physical storage scope for every load/save/overwrite/delete operation,
including the original eight-slot UI consumers. The selected private storage
layout remains subject to native API and dashboard qualification; do not
redirect U: globally or create a new title ID per mod. See
native-mod-loader-plan.md for bank identity, revision handling, and tests.

## Runtime policy and qualification

- Keep native arrays at eight entries. Use a source bank selector in Load
  Game, with separate identity (title ID, physical slot directory).
  The host reference model also paginates unexpectedly larger banks.
  The game should preserve its original sorting where possible.
- Native root is the only writable root. Foreign root is read-only to
  Crystal Edition even if the SDK mount itself is writable.
- Fail closed on failed mounts; never inspect an arbitrary preexisting
  X:\ mapping. Close file/enumeration handles before unmounting.
- Native saves must remain visible when the alternate directory is missing,
  inaccessible, empty or contains malformed data.
- Route validation and actual loading through the same origin; revalidate
  before loading. Do not trust a cached menu entry or a folder name as
  proof of signature or SCM layout.
- Rev0-signed, Rev0-layout saves in either root are load candidates, not
  proven runtime-compatible. Genuine Rev1 layout requires the separate
  SCM conversion investigation. Unknown/corrupt saves are not loaded.
- After a successful foreign load, saving uses only the native save
  writer, with ordinary free-slot/overwrite selection and confirmation.
  Full native bank must not block read-only foreign loading.
- Test fresh HDD, native-only, alternate-only, both roots, full 8+8,
  identical directory names with different payloads, mount failure,
  corrupted signature, changed source after enumeration, repeated loads,
  native save/delete, and reboot. Check foreign files byte-for-byte.

tools/dual_save_discovery.py is a read-only host-side reference model,
not an XBE implementation. It validates known hook call sites, classifies
the supplied archive files independently of title directory, and tests
bank capacity, collisions, malformed files and signature routing with
synthetic inputs. Rev1 metadata offsets are predictions pending a genuine
fixture. The two hacked Rev1-directory fixtures are Rev0-format,
Rev0-signed. No runtime support is claimed, and no disc files or saves
are modified by this stage.


## Certificate experiment and restricted native mount shim (2026-12-15)

Both original binary CRCs were independently rechecked: Rev0 83A9CDC8,
Rev1 72FFA66D. Both certificates are at file offset 0x184, size 0x1EC;
all sixteen alternate IDs are zero, but all sixteen alternate key slots
contain nonzero data. The two primary certificate signature keys differ.
Do not treat the key area as zero padding.

tools/patch_alt_title.py generates an independent certificate-only XBE
from the two original inputs. It requires both clean CRCs and validates
certificate bounds, title IDs, versions, changed-byte count and output CRC.
By default it writes 73 00 54 54 at 0x1E0 and copies the raw 16-byte Rev1
certificate primary key from 0x244 to Rev0 0x254. All other bytes remain
unchanged, including the Rev0 primary signing key and remaining alternate
slots. No original is overwritten. No key bytes are logged or hardcoded.

    python tools/patch_alt_title.py --self-test
    python tools/patch_alt_title.py --output crystal-cert-only.xbe
    python tools/patch_alt_title.py --id-only --output crystal-id-only.xbe

Expected CRC32: 1090F458 for the ID+key experiment (19 changed bytes),
82CF4D3F for ID-only (3 changed bytes). The synthetic Python tests passed;
the real-source fingerprints were independently calculated from repository
bytes. The certificate edit invalidates the original RSA header signature,
so the generated XBE is for modded BIOS use. It does not change section
contents or section digests and does not mount anything by itself.

### Mount dependency resolution

The earlier assumption that the full Rev1 mount routine must be transplanted
is superseded by the discovery of the shared native directory-link helper.
Rev0 already has all six direct kernel imports used by the Rev1 mount/unmount
path. The table below lists verified addresses in both original binaries.

| Dependency | Rev0 VA | Rev1 VA |
|---|---:|---:|
| Native 6-argument directory-to-link helper | 0019541A | 00195881 |
| Formatting helper | 00198FC6 | 00199B56 |
| NtOpenSymbolicLinkObject (203) thunk | 0028E0AC | 0028E530 |
| NtClose (187) thunk | 0028DF6C | 0028E40C |
| IoDeleteSymbolicLink (69) thunk | 0028E0B0 | 0028E534 |
| IoCreateSymbolicLink (67) thunk | 0028E0A4 | 0028E528 |
| RtlNtStatusToDosError (301) thunk | 0028E038 | 0028E4E4 |
| XboxAlternateSignatureKeys (326) thunk | 0028E0B8 | 0028E560 |
| UDATA ANSI_STRING descriptor | 002B9468 | 002B99D0 |
| X: ANSI_STRING descriptor | 002B9060 | 002B9620 |

Both directory helpers have an 0x334-byte body and RET 18h; inspection
shows matching control flow and stack layout with relocated addresses.
The Rev1 UDATA branch calls it with (X: descriptor, UDATA descriptor,
eight-digit title string, 0, 0, 0). The child is opened with FILE_OPEN
when the fourth argument is zero; the UDATA parent uses FILE_OPEN_IF
and is already present during normal game execution. The helper does not
create a missing Rev1 child directory in this mode.

tools/native/alt_mount_rev0.S is a new narrowly scoped implementation
using that same six-argument helper, rather than copying all of Rev1's
mount routine, which also handles TDATA and other disk letters. It requires
the patched certificate, refuses a preexisting X: symbolic link, only
proceeds after STATUS_OBJECT_NAME_NOT_FOUND, and records ownership only
after successful mount. Unmount only accepts that caller-owned token;
failure retains the token. Caller must serialize, keep the token alive,
close all handles before unmount and ensure foreign I/O is read-only.
This does not make the filesystem mount itself read-only. The check and
link creation are separate operations; no concurrency guarantee beyond
serialized game callers is claimed.

Assembly and link check passed with GNU as/ld in 32-bit mode. At a
hypothetical test placement 0x610000 the mount entry is 0x610000 and
unmount entry 0x6100F0; code size 0x129. This is a link-test address,
NOT a reserved XBE location. No XBE section has been expanded or hooked.
Before live installation: allocate an audited executable range, confirm
thunk and descriptor values in the exact base, exercise mount/unmount in
a diagnostic harness, then hook load-only enumeration/validation/read.
Genuine Rev1 SCM state conversion remains a separate unresolved gate.

References:
- https://github.com/XboxDev/xbedump/blob/master/xbestructure.h
- https://github.com/Cxbx-Reloaded/Cxbx-Reloaded/blob/master/src/core/kernel/init/CxbxKrnl.cpp
- https://xboxdevwiki.net/Kernel


## Installed diagnostic builder (static qualification, 2026-12-15)

The probe is an opt-in, separate output XBE. No retail source binary is
modified or committed. Build from the repo root with Python 3 and GNU i386
binutils (Linux or WSL):

    python3 tools/build_mount_probe.py --link-test
    python3 tools/build_mount_probe.py --output crystal-mount-probe.xbe

The original header has zero-filled bytes from file offset 0xEDE to
0x1940, ending immediately before the original PE header. The builder
requires the selected range to remain empty and relocates the complete
31-entry XBE section table from 0x370 to 0xF00, appending a 32nd entry
at 0x15C8. Original name strings, reference counters, virtual addresses,
raw offsets, and section contents are retained. The new .crdiag section
is preloaded and writable/executable, with its own reference counter
and a private aligned 4 KiB virtual page at VA 0x5D4000; raw bytes are
appended at 0x2ED000. This is an experimental diagnostic allocation,
not a decision to use writable executable pages for the final patch.

A single nine-byte hook at 0x131345 branches to the probe once, then
restores registers and flags, replays the displaced function prologue
with an equivalent MOV encoding, and resumes at 0x13134E. The probe
mounts Rev1 UDATA using the restricted helper, records the result,
and immediately attempts unmount on success. It never opens a save
file, redirects a save path, or alters enumeration results. The
mount helper can open/create the existing parent UDATA directory,
but opens the foreign title child without creating it. A failed
unmount leaves the ownership marker set; reboot before other tests.

Static qualification: GNU as/ld assembled and linked the shim and
wrapper at the real proposed placement; objdump confirmed the hook
restores registers/flags and branches to the correct continuation.
An independent byte-level reconstruction using the two clean repository
XBEs reproduced CRC32s 83A9CDC8 and 72FFA66D, checked all 31 original
section digests (SHA-1 of little-endian raw size followed by raw bytes),
then verified all 32 output section digests. The reference result is
3,072,000 bytes, CRC32 4EDEAD09, with a 408-byte payload. The assembled
payload addresses were:

| Symbol | VA |
|---|---:|
| Mount | 005D4000 |
| Unmount | 005D40F0 |
| Hook | 005D4129 |
| State | 005D4180 |

No full Python builder execution, XBE load, xemu run, or retail-console
run has been performed. The reference fingerprint assumes identical
assembler output. The builder prints the actual addresses and CRC.
As with the certificate-only experiment, a modded BIOS is required.

### Probe state (six little-endian DWORDs, reference build)

| VA | Meaning |
|---|---|
| 005D4180 | Magic CMT1 (31544D43) |
| 005D4184 | Phase: 0 not entered, 1 in progress, 2 complete |
| 005D4188 | Mount Win32 result, initially FFFFFFFF |
| 005D418C | Unmount Win32 result, initially FFFFFFFF |
| 005D4190 | Mount ownership flag |
| 005D4194 | Drive character in low byte, X = 58h |

Enter the normal save/load menu to reach native enumeration. Expected
with an accessible 54540073 UDATA directory and unused X: link: phase 2,
mount 0, unmount 0, owned 0, drive 58h. With no foreign directory or an
existing X: mapping, mount must fail, unmount remains FFFFFFFF, owned 0,
drive 0. Ordinary native save browsing must still work. Compare both
UDATA roots before/after. The diagnostic runs only once per XBE launch;
relaunch to test a different scenario. A successful mount/unmount proves
directory-link access, not native foreign-save signature validation or
SCM compatibility. The next runtime gate is a load-only foreign scan
with explicitly routed validation and read calls; leave native writer and
delete paths untouched.


## Foreign-save count probe (opt-in, 2026-12-15)

The certificate remains data only: the existing alternate ID/key fields
are used, and the section table relocation in the prior probe is header
metadata only. The new assembly executes in .crdiag, never in the header.
The original mount-only mode remains available and unchanged by default.

The clean Rev0 XBE was re-read to resolve these APIs directly from native
enumeration call sites, including callee cleanup and the error helpers:

| Rev0 helper | VA | ABI |
|---|---:|---|
| XFindFirstSaveGame | 001935FE | stdcall(root, find_data), ret 8 |
| XFindNextSaveGame | 00193708 | stdcall(handle, find_data), ret 8 |
| XFindClose | 0019374F | stdcall(handle), ret 4 |
| GetLastError | 00192102 | no args |
| SetLastError | 0019212A | stdcall(error), ret 4 |

The native search routines match the corresponding Rev1 bodies up to
relocations. The native entry filter at 001930EE opens SaveMeta.xbx
with GENERIC_READ and OPEN_EXISTING and closes its internal handle.
The new probe calls the native search API only after a successful owned
mount, uses a zeroed 0x400-byte private stack buffer (larger than the
observed native find-data accesses), and never opens Data.b, edits slot
arrays, redirects U:, or invokes a save/delete function. It counts up
to 256 results, not just the eight visible menu slots. A count of 256
with status 3 means at least 256, not proven exhaustion.

Search last-error is cleared before each search/close call to avoid
confusing stale errors with exhaustion. Incoming Win32 last-error,
registers and flags are restored before the original prologue is replayed.
A search handle is closed on every path after a successful first result.
If the close fails, the probe deliberately retains the mount ownership
token and does not attempt unmount; reboot before another test.

Build the optional scan variant separately from the mount-only build:

    python3 tools/build_mount_probe.py --scan --link-test
    python3 tools/build_mount_probe.py --scan --output crystal-scan-probe.xbe

The state address is emitted by the builder. The first six DWORDs match
the mount-only state, with six additional DWORDs at relative offsets:

| Offset | Meaning |
|---|---|
| +0x18 | Foreign results counted |
| +0x1C | Scan status: 0 not attempted, 2 exhausted, 3 capped, 4 search error |
| +0x20 | Raw search last-error (FFFFFFFF not captured; 18 is exhaustion) |
| +0x24 | Native close result (FFFFFFFF not attempted; 0 failed) |
| +0x28 | Close last-error, captured only on close failure |
| +0x2C | SCN1 magic (314E4353) |

For the two supplied foreign save folders, expected outcome after
installation on a test HDD: count 2, scan status 2, error 18, close
nonzero, mount/unmount errors 0, ownership 0. This depends on the native
metadata filter accepting both saves. A different count is diagnostic,
not proof of Data.b corruption. An empty foreign root may report error
18 and count 0; other first-search errors are kept raw. Verify native
menus and all save files remain unchanged. Neither probe constitutes
runtime loading or genuine Rev1 SCM conversion.

Qualification: the scan wrapper was assembled with GNU as in i386 mode
and its relocations/stack cleanup were inspected. An attempt to execute a
mocked i386 harness was blocked by the host's ELF32 execution restriction.
No native search execution, complete scan XBE build, xemu or console test
is claimed. The builder verifies the exact clean-source CRCs, helper
fingerprints, hook bytes, section bounds and all output section digests.


### Independent static reconstruction

The combined mount shim and scan wrapper have now been linked at
0x005D4000 using GNU i386 binutils. The payload is 680 bytes
(CRC32 C0CA107F); the hook remains 0x005D4129, the state starts at
0x005D4278, and the final jump returns to 0x0013134E. Independently
reconstructing the patched XBE from both clean repository binaries
and the linked payload produced these reference values:

- Original CRC32s: Rev0 83A9CDC8, Rev1 72FFA66D.
- Scan output: 3,072,000 bytes; CRC32 D904BFE0.
- All 31 original and all 32 reconstructed section digests verified.
- All five native helper byte fingerprints and four original direct
  call sites verified.

These are static reference fingerprints, not a claim of successful
Python CLI execution or Xbox runtime behavior. The scan probe is not
a release build. Native testing must still establish the metadata
search and link lifecycle before load-path integration.
