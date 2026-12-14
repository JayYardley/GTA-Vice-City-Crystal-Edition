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
