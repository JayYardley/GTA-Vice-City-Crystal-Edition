# Crystal Config — renderer and TDATA bootstrap source

Status: native renderer-command adapter and native Rev0 INI create-new routine
implemented in source. No new XBE has been produced. The Neo hook, native
renderer/controller binding, INI template and profile parser/writeback are
still required. Do not confuse source-level implementation with a working
in-game menu.

## Menu and screen

Main Menu -> Settings -> Crystal Config -> Screen Calibration.
Preserve the existing Neo items, their authored events, and the selection
returned to the parent. The current adapter emits the Crystal Config page,
Screen Calibration page, live guide commands, values, one selected-row
highlight, five-row scrolling list, scrollbar and independent translucent
safe overlay. Move/hide stays in the existing controller. The caller must
bracket graphics state with begin/end and consume native controller actions
only while the injected UI has focus. ce_settings_extension_label supplies
the new item label, not its registration or button event. No patch to the
old PC-style menu table or repurposing of a retail option.

The HUD sample callback is deliberately separate: the same qualified retail
asset/element renderer used for gameplay must draw fixed representative
values with preview geometry, not mutate player/script/mission state. If
unavailable, draw guides and clearly report missing HUD artwork. Do not
invent substitute textures. Cache resources on entry, release only owned
references on exit; never load TXDs every frame or add a full-screen target.

## Original Xbox resource audit

Fresh CRC32 verification of source/Rev0/34903733.xbe: 83A9CDC8, 3067904
bytes, 31 sections. Retail strings: MODELS/FONTS.TXD at VA 0x2AFE78;
MODELS/HUD.TXD at VA 0x2AFEC8; font1/font1m/font2/font2m at 0x2AFE58
through 0x2AFE70; radardisc at 0x2AFF5C. Nearby names include bleeder,
viewfinder_128/m, laserdot/m, sitelaser/m, siteM16/m, sitesniper/m,
siterocket, camera/A, bomb/A, minigun/A, m60/A, flamer/A, laserscope/A,
sniperA, ruger/A, m4/A and mp5A. These are literal names, not proven
draw-site bindings. Do not extract artwork by copying arbitrary XBE ranges.

Rev0 txd.zip contains 23 entries: directory, intro/loading/news/splash
TXDs, no gameplay HUD/font dictionary. data.zip contains no TXD. neo.zip
contains the exact retail Neo frontend assets listed by the extraction
tool: RWFont.dds (65,664 bytes, CRC E624918F), RwFont.met (3,398 bytes,
020D2FED), RWSFArborcrestHeavy.dds (65,664 bytes, 1D6E26E0),
RWSFArborcrestHeavy.met (3,411 bytes, CE1EBB1D), UserInterface.txd
(1,312,040 bytes, 74019EA0). These are archive entry checksums, not evidence
of successful GPU upload. The two reVC reference trees were checked:
AltronMaxX 9d44b7a5004a66d07b3e4b998a745502d8b2186a and mrxenginner
a26fff4af555a8a425ac9f17d1dd718d00d1f942. Neither includes the original
HUD.TXD or FONTS.TXD; extra/replacement fonts_r.txd and frontend assets
are not qualified replacements. Do not substitute them.

Run the private extraction helper:
    python tools/audit_calibration_assets.py --output local-calibration-assets
If the original models folder is available, pass --models-dir pointing
directly to it. Verify hashes from a clean original Xbox dump before
embedding these candidates. Radar tiles and weapon textures may require
the original model/streaming archives; audit actual ownership first.
Do not commit generated game art to a public repository.

## CrystalHD.ini

User specified the final name and title storage location:
T:\CrystalHD.ini = E:\TDATA\5454000F\CrystalHD.ini. This supersedes earlier
UDATA placement proposals. Global display settings must not follow mod
banks or foreign save mounts. Use the native title drive mapping, never
hardcode the E: path or create a duplicate INI in UDATA.

ce_rev0_ensure_ini takes a pointer to the embedded template and byte count.
It uses native CreateFileA with CREATE_NEW, GENERIC_WRITE and no sharing,
checks the complete synchronous WriteFile byte count and closes the handle.
Existing-file results (80 or 183) are success/no change. No truncate,
delete, overwrite, or change to Preferences.cfg. Non-existence errors are
not treated as success. A failed/interrupted first write may leave a partial
file; do not overwrite it on the next launch. Report failure and provide
explicit external recovery. This routine does not parse or rewrite INI.
The final user template is not available yet; do not materialize an empty
placeholder that would block later extraction. No invented schema keys.

Native Rev0 ABI evidence (VA, entry signatures):
- CreateFileA 0x1911F8: 558BEC83EC208B45184853568B750C
- WriteFile 0x191752: 558BEC83EC105356578B7D1433DB
  Synchronous path calls thunk [0x28DF60] at 0x1917DA; raw thunk value
  0x800000EC (NtWriteFile), callee returns RET 0x14 at 0x191825.
  Retail writer call sites include 0x1773B0, 0x1773CB, 0x177B52,
  0x1934C8, 0x1A00F8 and 0x1A015D.
- CloseHandle 0x1921D4: FF742404FF156CDF280085C07C05
- GetLastError 0x192102: 640FB605240000003C027306
- SetLastError candidate 0x19212A: native calls around CreateFileA failure.
  Preserve last-error across any future detour.
- Preference reader entry 0x1838F9: 558BEC83EC48, called at 0x18369A.
  This is a useful lifecycle lead, NOT a qualified boot detour. Confirm
  storage is mounted before invocation and the read runs on clean boot.

Build the source with GNU i386 as and verify the above original signatures
in the XBE builder before linking. Keep all mutable state separate from
the read-only injection reserve. No change to R01/R02 or retail assets/saves.
INI persistence on Apply requires a separately qualified FATX-safe update
path preserving existing unknown keys, failed-write recovery and per-mode
profiles. Do not acknowledge Apply until persistence and live acceptance
are both successful.


## Additional verification

Independently inflated all five selected archive entries from the actual
Rev0 neo.zip, checked output length and CRC32; all matched the central
directory. Both DDS font atlases have DDS magic, 256x256 dimensions and
DXT5 FourCC. UserInterface.txd is an RW dictionary (chunk 0x16), ten
native texture chunks (0x15), native platform 5, containing background,
mapTop01/02/03, mapMid01/02/03, mapBot01/02/03. It does not contain a
gameplay radar frame or weapon HUD dictionary. A frontend map tile is
genuine retail art, but not a verified gameplay radar tile. This does not
establish native GPU upload or gameplay font metrics.

Local renderer-adapter unit test (controller/draw callbacks mocked):
    cc -std=c99 -Wall -Wextra -Werror -O2 crystal_ui.c test_crystal_ui.c -o test_crystal_ui
    ./test_crystal_ui
Observed PASS for closed/config/calibration/scroll/hidden/missing-art/
backend failure using local copies of the source and matching declarations.
The freestanding -m32 compile succeeded; object text/rodata/unwind total
3523 bytes, zero data/BSS; only unresolved symbols ce_config_guides,
ce_config_label, ce_config_title. This is not runtime RAM measurement.

INI assembly built and linked as i386, object text+rodata 193 bytes.
Disassembly of linked image confirmed every CALL targets the intended
Rev0 address. The mock executable could not run in the host container
(Exec format error for ELF32); failure-path execution is NOT verified.
A runnable fixture for a compatible Linux i386-capable host is included:
    as --32 crystal_ini_rev0.S -o crystal_ini_rev0.o
    as --32 test_crystal_ini_rev0.S -o test_crystal_ini_rev0.o
    ld -m elf_i386 -e _start -Ttext 0x200000 \
      --section-start=.stub_open=0x1911f8 \
      --section-start=.stub_write=0x191752 \
      --section-start=.stub_error=0x192102 \
      --section-start=.stub_close=0x1921d4 \
      crystal_ini_rev0.o test_crystal_ini_rev0.o -o test_crystal_ini
    ./test_crystal_ini
The fixture checks invalid inputs, creation, both existing-file error
values, other open error, short write, failed write, failed close,
stdcall arguments and cdecl preserved registers/stack. It is a host-only
test, never an XBE payload. Stock console TDATA/FATX behavior remains
unverified.
