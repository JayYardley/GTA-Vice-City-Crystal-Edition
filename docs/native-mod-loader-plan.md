# Native resource mod loader and reVC references

2026-12-15. Target: clean retail USA Rev0 (34903733.xbe, CRC32 83A9CDC8).
This is a design and source-reference record, not a claim that a loader is
already hooked into the retail executable.

## Reference snapshots

- https://github.com/AltronMaxX/reVC/tree/9d44b7a5004a66d07b3e4b998a745502d8b2186a
  (miami; inspected 2026-12-15). Most directly relevant: docs/en/ModLoader.md,
  src/extras/modloader.h, modloader.cpp, modloader_folder.cpp, modloader_reVC.h,
  src/core/FileMgr.cpp, FileLoader.cpp, Streaming.cpp and CdStream_win.cpp.
  Header exposes separate data-file, SCM, RenderWare, directory, streaming,
  audio and special-model hooks. CdStreamAddImage redirects the image open
  through ModLoader_GetCdStreamPath_Unsafe when MODLOADER is enabled.
  Its documented desktop resource loader supports separate mod folders,
  profiles, priorities and pending-restart mod selection. Loose model
  replacements require streaming integration, not just a generic file open.
- https://github.com/mrxenginner/reVC/tree/a26fff4af555a8a425ac9f17d1dd718d00d1f942
  (miami; inspected 2026-12-15). src/core/FileMgr.cpp: myfopen (around
  lines 213-245) and ResolveBundledGameFile (388-430) show a read-only
  alternate asset lookup for macOS, including current-directory-relative
  resolution. Useful as a conceptual reference, not an Xbox ABI.
- Both: src/control/Script.cpp/.h and src/save/GenericGameStorage.cpp/.h
  are candidates for understanding script state and save serialization;
  src/core/FileLoader.cpp, Streaming.cpp, CdStream implementations,
  and main.cpp for asset loading, lifecycle and streaming. The two forks
  have different source revisions; do not assume identical code.
- Reference source is for identifying behavior and candidate symbols.
  Match signatures, calling conventions, memory layouts and branch behavior
  against the retail XBE before injection. Do not copy desktop ABI, assume
  PC file paths or import third-party binary plugins. Review applicable
  source licenses before incorporating any third-party implementation.

## New Rev0 save fixture status

source/Rev0/UDATA/soljahrev0.zip, blob
5f0f63f4806d08e6ae4aabf2cc8fdc1a48848921, 5121 bytes.
User describes it as a genuine Rev0 save. The ZIP central directory lists
only SaveImage.xbx (4096 bytes), TitleMeta.xbx (90 bytes), TitleImage.xbx
(10240 bytes). No Data.b or gameplay slot is present. This is title metadata
evidence only; obtain the actual 12-hex-character slot folder and Data.b.
User follow-up: Soljah confirms there is no Data.b directly in
E:\\UDATA\\5454000f\\. This is consistent with the known slot layout:
Data.b is expected beneath an individual 12-character save directory,
not at the title root. The root's missing Data.b is not itself evidence
of corruption. The supplied ZIP still has no nested gameplay payload;
ask for the full recursive title directory including slot folders (if
present), and retain the fixture as metadata-only until verified.
Do not claim native signature, checksum, mission or migration validation
from these metadata files. Keep the original save untouched. The existing
audit hardcodes the older archives; its new-fixture discovery must report
missing gameplay payloads and distinguish genuine from hacked fixtures.

## Required user-facing layout

```text
ViceCity/
  default.xbe
  data/
    handling.cfg
  models/
  mods/
    SuperAwesomeMod/
      data/
        handling.cfg
    Mod2/
      models/
        hud.txd
    Mod3/
      data/
        main.scm
```

The runtime directory is **mods**, not modloader. Every immediate child
folder is a separate mod. Paths inside it mirror the retail game root
exactly, including subdirectories. For example, a request for
`data/handling.cfg` may resolve to
`mods/SuperAwesomeMod/data/handling.cfg`. The mod root is not a recursive
basename search: do not substitute a root-level handling.cfg for a request
for data/handling.cfg. Actual asset paths must be verified against the
retail installation; illustrative HUD paths are not a retail file audit.
Existing packages that mirror the game root should need no reorganization
other than extracting into a named mod folder.

Use explicit order and enable state. The user will supply the clean INI
schema, defaults and filename. Store the template inside the XBE and
extract it to the native UDATA title root when absent; the previous
mods.ini-in-D: sketch is superseded. Never replace a user's existing INI
or assume its grammar until the template is provided. See
title-storage-and-config-plan.md for extraction, parsing and boot order.
Empty/missing mods folder must retain original behavior. A missing override
falls back to the original file; an existing override that cannot be
opened/validated is an error, not silent fallback. Changes apply on restart,
not while asynchronous streams or a save are active. The original game
assets are never overwritten or renamed by this loader.

Do not confuse filesystem paths with entries inside IMG archives. Full
IMG/DIR replacements must be resolved as a coherent pair from the same mod
(or the original game), not independently. Per-entry streaming overrides
are a separate feature requiring verified archive and streaming semantics.
Do not infer arbitrary filename-based aliases or merge unrelated files.
Executable binaries, save slots and writes are outside resource override
scope.

## Real original-Xbox mod-pack qualification candidates

- JohnnyBaboon's The Rad Mod: original Xbox resource-mod compilation
  including animations, HUD, particles, roads and timecycle.
  Installation walkthrough:
  https://www.youtube.com/watch?v=ikMfMAYl2vM
  Original forum thread:
  https://www.ogxbox.com/forums/index.php?/topic/2136-the-rad-mod-for-xbox-grand-theft-auto-vice-city/
- Vice City Mod Pack (Xbox files), ModDB:
  https://www.moddb.com/mods/grand-theft-auto-vice-city-mod-pack/downloads/vice-city-mod-pack-mod-pack-xbox-files
  XBOX_1.0.1.7z, advertised 691252 bytes, MD5
  20672316a462faae77f74a495da2a5b7. Described as including outfit, police,
  script changes and a bonus save. The save is a separate validation
  fixture, not an asset override.

Both target the original Xbox. Neither archive's actual internal tree
has yet been inspected; the download endpoints are not available through
the browser retrieval tools. Request user-uploaded original archives.
After acquisition, inventory paths and hashes against clean Rev0/Rev1
retail trees, identify wrapper folders, loose replacements, paired
archives, internal archive entries, executable patches and save data.
Document which entries can be used as-is with exact path overrides and
which require a separate feature or adaptation. Do not distribute these
third-party packages without permission.

## Native integration sequence

1. Reverse engineer Rev0 CFileMgr-like open, load, set/change-dir and read
   paths. Verify the actual retail file API, register arguments, return
   conventions and directory semantics. Audit separate RenderWare opens,
   audio/text/video and streaming image opens. Log observed read callers
   in a diagnostic build before choosing production hook sites.
2. Implement a bounded native resolver in new XBE code/data space. Accept
   game-resource read paths only; case-fold consistently with FATX, normalize
   separators, require containment under the game root, reject traversal,
   malformed components, device/volume escape and overlength paths.
   Exclude writes, UDATA/TDATA, title signatures, save/authentication calls,
   caches, config writes, device paths and other non-asset files. Preserve
   the retail fallback and error behavior. No global kernel file-open hook.
3. Build a compact index once at boot, with explicit caps on active mods,
   paths, memory and lengths. Use only FATX-compatible components. Resolve
   precedence deterministically; record conflicts and exact active file
   identities. Avoid directory scans per open, per-stream request or frame.
   Initially support full-file replacements for verified loose resource
   paths (e.g. handling, timecycle, text, texture and data files).
4. Qualify whole IMG/DIR pairs as coherent units; do not independently mix
   an image with a directory from another source. Then investigate per-entry
   DFF/TXD/other streaming overrides with retail sector offsets, alignment,
   directory/model identity, handle lifetime and asynchronous completion.
   Verify actual Xbox asset format; PC versions may be incompatible.
   Do not require repacking original archives for supported loose assets.
5. Add mod selection UI and persistent enable/order settings only after
   the resolver is stable. Restart required; safe boot with mods disabled;
   show which mod wins conflicts. No arbitrary ASI/DLL execution.
6. Optional later support for field-level data merges and multiple
   compatible mods targeting a single file. Initial policy is whole-file
   replacement, not implicit text/SCM merging.

## Mandatory independent save environments

User requirement (2026-12-15): enabling mods must never expose or overwrite
the vanilla game's save slots. Every distinct enabled mod configuration
has its own persistent, initially empty eight-slot save bank. Isolation
is the default for all enabled mods, even cosmetic-only mods. It is
independent of the existing semantic save compatibility work.

Examples (logical banks, not physical path assertions):
- No enabled mods: existing Rev0 vanilla bank, plus the existing
  load-only Rev1 discovery/import policy.
- SuperAwesomeMod: its own eight slots.
- Mod2: its own eight slots.
- SuperAwesomeMod + Mod2: a separate eight-slot bank. A different
  precedence order is also a separate configuration by default.

Returning to an identical configuration restores its previous bank.
Installing a disabled mod does not change the active bank. Determine
the bank once at launch, after finalizing the mod order and resource
catalog but before opening any save menu or restoring gameplay state.
Pin both the bank and resource catalog until a full game restart;
no hot switching or background writes across environments.

Proposed identity scheme: deterministic, versioned encoding of the ordered
enabled mod IDs (initially FATX-case-normalized folder identifiers; reserve
an optional persistent ID mechanism for renames). Use a sufficiently large
digest as a compact storage key, retain the complete canonical identity
in a validated manifest, and reject mismatches/collisions rather than
reusing a directory. Do not use a truncated hash as sole identity.
Content revisions are tracked independently by the actual base and
effective resource catalog fingerprints. A changed mod file must not
silently authorize a previously saved state. Keep the previous bank and
require qualified migration or a separate revision bank for incompatible
or unknown state. Ordinary compatible updates should not force users
to start over. No mod names alone establish compatibility.

Keep the Rev0 title ID and primary save authentication. The required
preferred physical layout for one enabled mod is the direct child
`E:\\UDATA\\5454000f\\<ModFolderName>\\` (native title-relative
`U:\\<ModFolderName>\\`), using the installed mod's folder name. Example:

```text
E:\UDATA\5454000f\
  TitleMeta.xbx
  TitleImage.xbx
  A06B59BD8914\            # illustrative existing vanilla slot
    SaveMeta.xbx
    Data.b
  SuperAwesomeMod\         # created on first enabled launch
    crystal-bank.ini       # proposed private identity manifest
    <native-slot-id>\
      SaveMeta.xbx
      Data.b
  Mod2\
    <native-slot-id>\
      SaveMeta.xbx
      Data.b
  CrystalProfiles\         # proposed reserved multi-mod namespace
    <bank-key>\
      <native-slot-id>\
        SaveMeta.xbx
        Data.b
```

Preserve any existing native root files and slots exactly. Do not move
vanilla saves or change their format merely to introduce mod support.
Create a bank only for a successfully resolved enabled configuration,
not on mod installation; no writes to vanilla slots during bank creation.
For multiple enabled mods use a separate deterministic combination bank
under the proposed reserved CrystalProfiles directory, never reuse any
single-mod bank. Keep the complete ordered configuration identity in
the manifest. The combination naming and manifest format are provisional.

Prevent FATX case-insensitive collisions: reserve title-level filenames,
the private multi-mod namespace, native slot-shaped names (including
12-hex-character names), device-like names, and any existing unowned
entry. Reject unsafe names or use a separately qualified private alias
with its own validated identity; never adopt, rename, or overwrite an
existing vanilla or unknown directory. A missing/corrupt manifest in an
existing bank is not permission to initialize it destructively. Keep
SaveMeta.xbx and Data.b inside nested slot directories, not in the
mod-bank root. The observed native save enumeration filter at 0x1930EE
opens SaveMeta.xbx; absence at the bank root is a candidate mechanism to
keep private banks invisible to unpatched games, not yet a dashboard
or native SDK qualification result.

Do not allocate alternate title IDs per mod, globally spoof U:, or
store progress alongside D: mod assets. Verify FATX path constraints,
SDK save API root handling, root-level enumeration behavior, dashboard
visibility/backup behavior and recursive title deletion risks. Use
explicit per-operation paths and a native slot-to-physical-path mapping.
If the SDK APIs cannot operate on nested directories, investigate
qualified title-relative I/O while retaining the requested physical
layout and native authentication; do not silently change layout or
fall back to vanilla. Do not write to the foreign title.

Mirror the same bank under E:\TDATA\5454000f\<ModFolderName>\ (or
the same multi-mod combination namespace) wherever qualified title-private
state requires isolation. Both original XBEs explicitly reference
T:\Preferences.cfg, including matched binary reader/writer paths; control
mapping paths require further tracing. Keep the vanilla TDATA root intact.
Do not globally redirect T:, system soundtrack paths, content/update APIs,
or cache paths. See title-storage-and-config-plan.md for verified static
addresses and the full storage qualification plan.

Mod packages may also require content-specific adaptation. Perform only
verified format/ID/script transformations, without rewriting source assets.
Stage derived outputs in a bank-specific writable directory if necessary;
bind save compatibility metadata to the actual transformed resource
catalog. Arbitrary SCM/IDE/IPL compatibility remains unproven.

All slot operations must bind to the same pinned bank and trusted
physical slot identity: enumerate/filter before the eight-slot limit,
display metadata, check occupancy and free space, authenticate, load,
create, overwrite, delete and close/commit. The default unmodded path
must retain original saves and foreign read-only discovery. Modded
banks must not enumerate vanilla/foreign saves, even if empty, missing,
full, corrupt, or inaccessible. No failed mod selection, resolver error,
missing manifest, or storage error can dispatch to a vanilla operation.
Reject unsafe paths, malformed identities, unknown ownership and stale
rows. On bank failure, disable saving/loading and report the failure;
an explicitly chosen no-mod safe reboot is a separate launch.

Keep the native save payload and authentication where feasible; store
bank and content provenance transactionally with each save, bound to
its authenticated digest. Preserve old files during failed migration,
partial writes or recovery. If an existing installation has directly
modified stock assets outside mods/, flag unknown base provenance and
apply the existing compatibility checks rather than assuming it is
identical to retail. Never automatically copy/import legacy saves into
a mod bank. Optional future explicit import/export is copy-only, with
compatibility checks, confirmation and a separate destination; no source
overwrite or cross-bank deletion.

The load/save menu should identify the active environment (Vanilla or
the enabled mod names) while keeping the native eight-slot UI. No
extra user configuration should be required to create a new empty
bank or return to an existing one.

Qualification additions:
- Distinct no-mod, A, B, A+B and B+A sessions each show only their own
  slots. Test identically numbered slots across banks, full banks,
  disabled mods, folder renames, duplicate IDs and injected key collisions.
- Save, load, overwrite and delete in each bank; reboot and restore each
  independently. Compare every non-target bank byte-for-byte.
- Mod update with compatible and incompatible SCM/catalog changes;
  interrupted writes, corrupt/missing manifests, failed bank initialization,
  stale selections, unavailable disk, and safe reboot.
- Unpatched Rev0/Rev1 and dashboard must not mistake private modded
  slots for native vanilla saves. Verify backup/restore and retention
  behavior for the selected storage layout.
- Keep the original eight-entry native arrays and validate all save
  consumers. No live native isolation or on-console testing is claimed.

## Save compatibility and resource isolation

Read this alongside docs/data-modification-save-compatibility.md.
Mod loader and save compatibility are separate but use the same effective
asset catalog. Save provenance must reflect the actual files opened, including
override priority and content, not merely mod folder names. Classify verified
cosmetic changes independently of serialized dependencies; handling and other
data changes require field-specific analysis. SCM, IDE/IPL, model IDs and
world state require semantic compatibility/migration before a changed save
is applied. Keep native authentication and validation, never rewrite a source
save on failed migration, and preserve the user's original progress.
An arbitrary incompatible mission script or removed entity cannot be made
universally loadable by path redirection. Preserve old saves even when their
current mod set cannot restore all state. Do not silently accept or erase
incompatible progress; a later recovery policy must be explicit and qualified.

## Qualification gates

- Stock boot/load/save/reload with no mods and with loader disabled.
- One loose override, multiple independent mods, duplicate paths with known
  priority, mixed case, missing override, malformed config and over-limit
  paths, invalid replacement, traversal attempts, and safe boot.
- Verify original data and save files unchanged by activation/deactivation.
- Confirm save and config writes bypass the resolver; authenticate legacy
  saves and test compatible cosmetic/tuning changes and incompatible SCM.
- Verify paired archive selection, streamed overrides and asynchronous
  handles before enabling streamed assets. Cold boot and repeated restarts.
- Measure peak memory, startup time, gameplay FPS and streaming latency on
  a stock 64 MB retail Xbox. No claimed native compatibility until tested.
