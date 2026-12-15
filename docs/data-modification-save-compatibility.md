# Modification-tolerant saves: asset identity and compatibility
2026-12-15. Development target: clean USA Rev0 XBE (CRC32 83A9CDC8).
The objective is automatic retention of progress across data modifications,
not the removal of save-integrity or runtime bounds checks.

## Retail archive comparison

Read-only comparison of source/Rev0/data.zip (blob
ad742df4a9470665f7e8c4819445d2b07126de26) and source/Rev1/data.zip
(blob 401213533664cca790aee4b114eb86c780a06500). ZIP directory inventory
compared member length and CRC32; every IDE and IPL member was decompressed
and independently CRC32-verified in a separate analysis. Results:

| Metric | Rev0 | Rev1 |
|---|---:|---:|
| Non-directory members | 137 | 137 |
| IDE files | 33 | 33 |
| Model records in recognized definition sections | 4417 | 4421 |
| IPL inst records | 9120 | 9124 |
| Duplicate numeric model IDs | 0 | 0 |

Eight member fingerprints differ, no added or removed filenames:
- data/debug.scm
- data/main.scm
- data/maps/docks/docks.ide
- data/maps/docks/docks.ipl
- data/maps/nbeach/nbeach.col
- data/maps/nbeach/nbeach.ide
- data/maps/nbeach/nbeach.ipl
- data/maps/washints/washints.ipl

No existing model ID changes section, model name (case-insensitive), or
vehicle subtype. No existing ID disappears. Four objects (4288, 4289,
4290, 4304) appear in the North Beach IDE, with four additional inst
records in its IPL. Existing IPL record identities/order, collision,
model properties and other semantic changes are NOT qualified by these
counts. Both default.ide and gta_vc.dat retain their member fingerprints.
The IDE hand section was observed but is not interpreted as a model
definition. This is an archive inventory, not a live model-table audit.

## New development components

tools/data_compat_audit.py: standard-library host comparison of data ZIPs
or extracted directories. Hashes files, inventories recognized IDE
definitions, produces candidate mappings by unique (section, model name,
vehicle subtype), flags changed definitions and missing/ambiguous IDs,
and reports changed IPL inst records without treating their ordinal as a
stable identity. Unknown IDE sections are reported. It does not authorize
loads or migrations. It does not yet resolve active DAT load order or
qualify all file grammars.

tools/native/model_relocate.c: freestanding typed model-reference
relocation primitive, supporting non-monotonic ID mappings including
swaps. Requires trusted source/target catalog fingerprints and a
semantically qualified map. Rejects missing references, wrong types,
duplicate destinations, invalid bounds and mismatched identities before
touching the private output array. The caller must supply disjoint,
stable buffers and retain ownership of scratch. No actual save offsets
or XBE hooks are assumed. The 65536 bound is a resource limit, not an
assertion of retail model capacity.

Verification: Python synthetic archive tests passed; native host
assertions passed; native C compiled with -m32 -Os -ffreestanding
-fno-stack-protector -fno-pic -fno-pie without undefined symbols. The
retail archive counts above came from a separate ZIP analysis, not an
execution of the new Python tool against the full archives. Runtime not
tested.

## Mod save isolation (required)

The separate bank policy in docs/native-mod-loader-plan.md takes precedence
when mods are enabled. Vanilla and each ordered enabled mod configuration
have independent eight-slot save environments; no automatic cross-bank
imports or fallback. Semantic compatibility remains necessary for changes
within a bank (e.g. a new version of the same mod) and any future explicit
copy-only migration. Base and effective asset provenance must be verified
before applying save state. This design does not promise that arbitrary
script or map changes are semantically compatible.

## Runtime architecture and non-negotiable safety policy

Keep the original Rev0 title identity and native save authentication.
New Crystal saves should capture compact, versioned compatibility metadata
automatically, bound to the exact authenticated save digest and the
actual loaded data catalog, not the directory name or an arbitrary
external manifest. Store metadata transactionally alongside the save,
with crash recovery and without requiring a PC tool. Never mutate the
foreign title bank. A missing, interrupted or stale metadata write must
not destroy a valid legacy save. Confirm available FATX/SDK commit and
rename semantics before implementation; no atomic rename assumption.

Store or reconstruct semantic identifiers for every verified serialized
reference (scripts, variables, model identities, pickups, stored cars,
world instances, paths, zones, weapons and other data-defined indices).
A hash is useful for identifying change, but not sufficient to translate
state without a qualified source catalog or stable identifiers.

At load, authenticate and validate first; build a migration plan and
stage all translations before touching live state. A changed texture,
dialogue or tuning parameter must not trigger a blanket rejection solely
because a file hash differs. Qualify the dependencies that the save
actually needs. Missing or renamed identities require explicit aliases,
a proven mapping, or a field-specific recovery policy. Do not guess
mission completion flags or automatically replace critical mission state.
Do not silently discard a player's garage cars or persistent progress.
For optional world state, a future recovery mode may rebuild or omit a
missing entity only after field-specific qualification; preserve the
original save and make any lossy recovery explicit to the player.

Legacy saves do not carry the full source data catalog. Recognize proven
retail layouts or verified mod metadata; do not infer an unknown old
catalog from the currently installed data. Arbitrary deleted missions,
invalid file formats, impossible resource demands or incompatible engine
changes cannot be guaranteed to load. The strong invariant is that a
failed load or failed migration does not damage the original save.

Next binary tasks: identify and verify native model catalog registration
and each serialized model-reference field in garage, pickup and
car-generator save routines; independently qualify instance-indexed
state; trace SCM loader/serializer ABI and global/thread mappings.
Keep compatibility work outside the per-frame gameplay hot path and
measure memory on the 64 MB retail Xbox. Do not activate hooks before
their field widths, sentinels, bounds and lifetime are established.
