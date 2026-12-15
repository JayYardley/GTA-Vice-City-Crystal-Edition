# Xbox Vice City save compatibility audit

2026-12-15. Read-only analysis of the supplied source archives. Crystal Edition
continues to target the original USA Rev0 XBE (5454000F, CRC32 83A9CDC8).
The alternate UDATA title is 54540073. Do not infer the script format from
the UDATA title directory alone.

## Input identity and provenance

| Archive | Git blob SHA |
|---|---|
| source/Rev0/UDATA/5454000f.zip | 4e9c3a7459548509cdd52d39598fd96e348b1d6c |
| source/Rev1/UDATA/54540073.zip | 650bb9038e327913005fd542e2ab84868cb94d0f |
| source/Rev0/data.zip | ad742df4a9470665f7e8c4819445d2b07126de26 |
| source/Rev1/data.zip | 401213533664cca790aee4b114eb86c780a06500 |

The ZIP members examined were decompressed and their CRC32 checked.
Both archives contain hacked saves, not certified retail-generated fixtures.

| UDATA title | Slot | Data.b CRC32 | Calculated/stored checksum |
|---|---|---|---|
| 5454000F | A06B59BD8914 | 7639E9DB | 008CE866 |
| 54540073 | A06B59BD8914 | 3A94DD7A | 008E7EC2 |
| 54540073 | 84E18DB06315 | C3B95B42 | 008E224A |

All three are 0x31478 bytes. The title metadata and both title/save images
are identical across the supplied archives by CRC32. The shared slot name
and its SaveMeta.xbx also match; Data.b does not.

## Additional Soljah Rev0 fixture

source/Rev0/UDATA/soljahrev0.zip (blob
5f0f63f4806d08e6ae4aabf2cc8fdc1a48848921) contains title-level image
and metadata files only. Soljah confirms no Data.b directly under
E:\UDATA\5454000f\. This is normal for the observed retail slot layout:
the gameplay file is inside the individual save directory, e.g.
E:\UDATA\5454000f\A06B59BD8914\Data.b in the older hacked fixture.
The supplied Soljah ZIP contains no nested Data.b or SaveMeta.xbx.
It therefore remains metadata-only, not a validated genuine gameplay
save and not evidence of corruption. Obtain a recursive directory
listing or a complete title-directory archive after an ordinary in-game
save. Do not invent a different payload name or assume a root-level
Data.b is required.

## Container

Little endian. Starting at file offset 0, read a uint32 payload length
followed by that many bytes, repeatedly until 0x31460. All three parse to
exactly 24 physical blocks. The first 23 are gameplay blocks; the final
block is consistent with padding containing repeated PTP data. The last
block's exact generation rule is not yet confirmed against the Xbox XBE.

At 0x31460 is a uint32 checksum equal to the sum of all bytes before it.
At 0x31464 is a 20-byte signature, ending at 0x31478.
Previous research reproduced signatures using the Rev0 key for all three
fixtures; this pass independently rechecked ZIP CRC32 and the additive
checksum, not the signature algorithm.

Block sizes (one-based physical block numbering):
| Block | Rev0 | Rev1 directory slot 1 | Rev1 directory slot 2 |
|---:|---:|---:|---:|
| 1 | 43872 | 43872 | 43872 |
| 2 | 1800 | 1800 | 1800 |
| 3 | 7880 | 7880 | 7880 |
| 4 | 264 | 264 | 264 |
| 5 | 16 | 16 | 16 |
| 6 | 20160 | 18752 | 18664 |
| 7 | 2416 | 2416 | 2416 |
| 8 | 1004 | 1004 | 1004 |
| 9 | 17560 | 17560 | 17560 |
| 10 | 2612 | 2612 | 2612 |
| 11 | 296 | 296 | 296 |
| 12 | 3612 | 3612 | 3612 |
| 13 | 35812 | 35812 | 35812 |
| 14 | 228 | 228 | 228 |
| 15 | 8172 | 8172 | 8172 |
| 16 | 8588 | 8588 | 8588 |
| 17 | 16 | 64 | 40 |
| 18 | 160 | 160 | 160 |
| 19 | 372 | 372 | 372 |
| 20 | 600 | 600 | 600 |
| 21 | 5384 | 5384 | 5384 |
| 22 | 304 | 304 | 304 |
| 23 | 748 | 748 | 748 |
| 24 | 39852 | 41212 | 41324 |

Blocks 4, 5, 10, 11 are byte-identical across the three samples by CRC32
and direct comparison to Rev0. Block 6 varies even within the same UDATA
title. Block 17 has an AUD tag and 0, 2, or 1 records; each record adds
24 bytes (16 + 24 * count). Do not treat those size variations as a
revision identifier. Block 24 compensates the variable payload sizes.

## SCM compatibility: actual revision identity

| Field | Rev0 main.scm | Rev1 main.scm |
|---|---:|---:|
| CRC32 | 5C4F80B2 | 1901E255 |
| Size | 1269133 | 1270045 |
| Global region end (first jump target) | 0x8620 | 0x8628 |
| Object header end | 0x994C | 0x9954 |
| Main code start | 0x9AE4 | 0x9AEC |
| Main size / first mission start | 0x31F34 | 0x31F3C |
| Largest mission | 0x7E98 | 0x7E98 |
| Mission count | 97 | 97 |
| Object count | 204 | 204 |

After accounting for the eight-byte header displacement, all 4900 bytes
of the object-table payload are equal. The common 34328 bytes of the
global allocation region (file offset 8) are equal; Rev1 allocates eight
additional bytes. The allocation difference alone does not establish
which global IDs were inserted or whether any existing IDs changed.

The main executable script region is 164944 bytes in both files; aligned
comparison shows 6430 changed bytes in 6016 runs. Early observed
differences include absolute script targets increasing by eight. This
does not prove every instruction can be translated by a single delta.

All 97 mission start offsets change. 85 missions have unchanged length,
12 have changed length (zero-based indices 19, 20, 27, 29, 57, 59, 62,
63, 65, 77, 83, 92). Eight mission payloads are exactly equal at their
respective starts. Deltas range from -34 to +912 bytes.

All supplied Data.b files, including both from the Rev1 title folder,
carry these **Rev0** script metadata values:

| Absolute file offset | Field | Value |
|---|---|---|
| 0x01F8 | SCR tag | SCR\\0 |
| 0x0200 | Global allocation size | 0x8620 |
| 0x0207 | Embedded SCM global jump target | 0x8620 |
| 0x8A64 | Main size | 0x31F34 |
| 0x8A68 | Largest mission | 0x7E98 |

Saved running-script structures appear at 0x8A74, with names at +8 and
0x88-byte record spacing. There are 62 candidate records through the
end of the first block at 0xAB64. Names include gangmem, save1, pickups,
cargen, and many others. The thread order differs among samples.
Do not match threads by ordinal or copy their runtime pointers blindly.
Verify the record count, instruction pointer and return-stack offsets
against the Xbox load routine before implementing a converter.

**Conclusion:** both files in the Rev1 directory contain Rev0 script
metadata, corroborating the previous signature provenance finding. They
are valid for testing title-directory discovery and Rev0-layout import,
but not genuine Rev1 SCM migration fixtures.

## Implementation gates

1. Preserve the Rev0 XBE title ID and signing behavior. Discover both
   UDATA title directories, and classify each file using validated
   container, signature and actual SCM metadata independently of path.
2. For Rev0 layout saves in the alternate directory, first qualify a
   non-destructive copy/import preserving gameplay bytes. Never overwrite
   an existing native slot. Do not loosen the save integrity checks.
3. Obtain a retail-created Rev1 fixture. Validate the actual Xbox
   serialized structure, signature and script header against it.
4. Map global variable operands, running-script IPs and return stack
   destinations using the two SCMs and verified instruction boundaries.
   Treat ambiguous/non-mappable addresses as a rejection rather than
   guessing. Mission-level starts alone are insufficient.
5. Inspect XBE save/load routines and the map/streaming differences
   before deciding whether non-SCM blocks require translation.
6. Rebuild the container and integrity trailer only after validated
   mapping; load, play, re-save and reload on actual hardware/emulation.
   Keep original source saves intact.

No XBE, SCM, save archive or save data was modified by this audit.
No runtime compatibility is claimed. These notes intentionally contain
only derived findings, so they can survive eventual removal of source/.

Reference for comparison only (PC format, not proof of Xbox ABI):
https://natillum.com/en/article/30/disassembling-vice-city-vm
