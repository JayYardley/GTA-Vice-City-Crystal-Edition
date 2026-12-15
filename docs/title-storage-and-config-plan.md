# Title storage audit, mod state, and embedded configuration

2026-12-15. Target: original USA Rev0 5454000F, with Rev1 compatibility
research. This is a read-only static audit and design, not an installed hook.

## Evidence

Both original repository XBEs were fetched as binary bytes, independently
CRC32 checked, and scanned for printable ASCII paths, UTF-16LE T: paths,
and absolute references. XBE section headers were used to convert raw
offsets to VAs (do not assume a fixed VA/file delta in data sections).
Rev0 34903733.xbe: 3067904 bytes, CRC32 83A9CDC8, 31 sections.
Rev1 47A47B2B.xbe: 3293184 bytes, CRC32 72FFA66D, 37 sections.
Neither source revision currently includes a TDATA dump. Actual files
created on a clean HDD are not yet inventoried.

| Literal / pointer | Rev0 raw offset | Rev1 raw offset |
|---|---:|---:|
| T:\Preferences.cfg | 0x2AF030 | 0x2B0158 |
| Preferences path pointer | 0x2C3ED0 | 0x2C4EC8 |
| t:\ (control-mapping path candidate) | 0x2ADD2C | 0x2AEE44 |
| T:\ (other pointer-table entry) | 0x2AE424 | 0x2AF53C |
| t:\$u\%s | 0x28A85C | 0x28B9F0 |
| T:\$C\%08X%08X | 0x28AAFC | 0x28BB5C |
| \Device\Harddisk0\Partition1\TDATA\%08x\$u\%s | 0x2B56E0 | 0x2B6718 |

The preferences string VA is 0x2B2F30 in Rev0, 0x2B34F8 in Rev1.
Its sole direct 32-bit pointer occurrence is at VA 0x2C7BF0 in Rev0
and 0x2C81A8 in Rev1. Each pointer has six absolute reference operands
in matching code. These are operand addresses, not function entries:

| Rev0 operand VA | Rev1 operand VA |
|---:|---:|
| 0x183656 | 0x184152 |
| 0x183847 | 0x184336 |
| 0x183866 | 0x184355 |
| 0x1838BE | 0x1843AD |
| 0x183901 | 0x1843F0 |
| 0x183933 | 0x184422 |

Rev0 has a candidate delete path at 0x183845 (push pointer; call
0x1923B2), write function entry 0x183851, read function entry 0x1838F9.
The writer passes wb (VA 0x2ABC60) to the stream opener 0x17D108 at
call VA 0x1838C2. It writes one 0x14-byte block and one 0x20-byte
block, then closes. The reader passes rb (VA 0x29ADD8) to the same
opener at 0x183937, seeks/tells and compares size to 0x34 (52 bytes),
then reads 0x14 and 0x20 bytes. Those are directly observed instruction
sequences; full validation, error handling, payload layout, signature
algorithm and creation lifecycle are still to be traced. The filename
extension does not make this a text INI. Do not edit the binary CFG as
text or transplant it blindly between banks.

Rev0's t:\ pointer is at VA 0x2C7164, with operands 0x178163,
0x1781BB, 0x17835E, 0x1784C4. Rev1's corresponding pointer is
0x2C771C, with operands 0x1789C1, 0x178A19, 0x178BBC, 0x178D22.
Rev0's neighboring literals at raw offsets 0x2ADD30 and 0x2ADD38
are d:\neo\ and ControlMapping#.txt. This is a strong lead for
generated controller mapping paths, not a verified inventory of
actual TDATA filenames or write operations. Trace callers and the
dynamic filename construction, including defaults from D:\neo\.
The other T:\ pointer (Rev0 VA 0x2CA850, Rev1 0x2CAE10) has no exact
32-bit absolute references found; table/indexed access remains possible.

Both XBEs also reference the dashboard soundtrack directory and ST.DB
under TDATA\FFFE0000, plus SDK-looking $u and $C content/update paths.
These are not evidence that Vice City writes gameplay state there.
Do not redirect dashboard music, system content/update APIs, mounted
device roots or arbitrary T: paths globally. Audit cache X/Y/Z and
relative/dynamically built paths separately.

Original Xbox storage reference:
https://xboxdevwiki.net/Xbox_Savegame_System
https://consolemods.org/wiki/Xbox:Files_and_Directories

## Storage policy

- The existing vanilla UDATA and TDATA contents stay in place.
- An enabled single mod uses U:\<ModFolderName>\ for saves, as specified
  in native-mod-loader-plan.md. If it uses title-private writable
  state, mirror its identity at T:\<ModFolderName>\ (physical
  E:\TDATA\5454000f\<ModFolderName>\). The same canonical combination
  bank identity must resolve on both drives for multiple enabled mods.
- Preferences.cfg is a concrete candidate for per-bank isolation.
  Redirect its qualified read, write, existence and delete operations
  together, not only the read. Initialize new mod preferences from
  verified native defaults, or explicitly qualified safe user settings;
  never share a writable file across banks or copy unknown state.
- Classify each TDATA path by ownership, persistence, content and
  mod dependencies. Share only proven-safe data (e.g. system read-only
  resources); isolate mod-sensitive writes and derived artifacts.
  Create mod TDATA directories only when required; do not invent files.
- Treat UDATA/TDATA paths as separate from the D: resource resolver.
  A storage error or identity mismatch disables affected operations
  and never falls back to a vanilla write. Keep foreign title storage
  read-only. Do not hardcode an installation drive for game resources.

## Mod content adaptations

Folder overlays alone cannot solve binary data compatibility. Inspect
real mod archives against both clean revisions; classify loose data,
archive pairs, individual streamed entries, script code and resources.
Qualify Xbox file formats, model IDs and names, IDE/IPL links, script
globals/threads/mission offsets, and limits relevant to serialization.
Preserve the original distribution and vanilla files. Never automatically
rewrite unknown main.scm, assume all PC assets are usable, or bypass
native save validation. Any supported transformations must be deterministic,
versioned, bounded, and staged separately (candidate derived-artifact
directory under the corresponding mod TDATA bank). Use verified input
hashes, target revision and transformation version; record output hashes
and the effective content catalog used by saves. Invalidate stale derived
data and preserve the prior bank when an incompatible update is detected.
Require qualified migration or a fresh isolated revision environment for
incompatible state; no silent loss of player progress.

## Embedded INI template and boot order

The user will supply the clean INI schema/template, names, comments and
defaults. Do not finalize keys or syntax independently.
The earlier D:\mods\mods.ini sketch and UDATA placement are superseded.
User specified T:\CrystalHD.ini (physical E:\TDATA\5454000F\CrystalHD.ini)
as the global Crystal Edition config, independent of mod banks.
The template should be compiled into an allocated XBE data section,
like the existing Steel Battalion pattern, and materialized as a file
on first launch when absent. No external default INI is required for
distribution; mods remain separate resource folders.

The filename is CrystalHD.ini; parser grammar, default contents and hook
contract await the user's template. Use bounded parsing, validated paths/IDs and deterministic
priority; do not execute code from an INI. Include a schema version
only once agreed with the user. Never replace an existing user INI
simply because the XBE is newer. Missing-key handling and migrations
must preserve user values and unknown keys where possible; any explicit
reset must be deliberate. On first-run creation use create-new semantics,
check all write/close results, and avoid destructive replacement; qualify
FATX recovery semantics for interrupted creation. Never silently repair
an existing malformed config by overwriting it. Preserve it and report
the error; offer an explicit no-mod safe restart if appropriate.

Proposed initialization ordering:
1. Native title storage is available; qualify the U: and T: lifetime.
2. Locate/extract the embedded user template at T:\CrystalHD.ini when absent.
3. Parse once; validate selected mods and priority.
4. Build the effective asset catalog and qualify required adaptations.
5. Bind the paired save/title-state environment, initialize owned
   directories, and validate manifests. Fail closed if isolation fails.
6. Only then allow mod resource reads and bank-specific save/preferences
   operations; retain stable context until a full restart.

Identify the real native boot hook before injection, ensuring it runs
before any preferences/settings or resource/save initialization that
depends on the environment. Never place executable code in the XBE
header or assume old probe sections are available for this feature.
Prefer a read-only template and separate mutable state. No per-frame
INI parsing or repeated filesystem scans.

## Runtime qualification

Capture recursive manifests (relative paths, sizes, SHA-256, timestamps
where available) of both clean title directories before launch, after
boot, changing settings, creating/loading/deleting a save, playing
music, and restarting. Include any relevant cache paths with read-only
inspection; never delete actual user data for a test. Test Rev0 and Rev1
on separate disposable HDDs/test backups. Record empty directories as
well as files. Instrument native open/create/delete/rename and dynamic
path generation in an opt-in diagnostic, recording ownership, mode,
resolved path and result without recording signing keys or save payloads.
Audit TDATA operations before declaring save isolation complete.

Test missing INI, extraction, valid existing INI left byte-identical,
read-only/full disk, partial write, invalid/oversized config, mod name
collision, change of mod combination, vanilla/mod preferences lifecycle
and no cross-bank changes. Compare all non-target files byte-for-byte.
Qualification includes actual XBE execution and 64 MB memory/latency
measurement; none has been performed by this static audit.
