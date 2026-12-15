# Rev0 one-shot runtime Display capture

Continuation of 65c5704. **Debugger source, not an installed native hook,
not a patched XBE and not a completed calibration menu.** This is an
opt-in emulator-side alternative to injecting a diagnostic into the game.
The exact stock XBE was re-read in the previous correction, CRC32
83A9CDC8, and the instruction signatures below were extracted from it.

The operator must have a running Python-enabled GDB session attached to
an Xbox emulator with a remote debugging target that supports hardware
breakpoints. Neither xemu nor GDB is available in the current working
container, so the actual debugger command and runtime ABI have not been
exercised. No compatibility claim about any specific xemu build.

## Capture procedure

1. Start from the verified Rev0 game and navigate to Options > Display.
   Leave the desired stock row visibly selected and take a screenshot at
   native raster dimensions (not an upscaled emulator window). Pause
   execution in the debugger; disable other breakpoints.
2. Source tools/capture_neo_display_rev0.py. For HUD (authored root frame
   44), capture object 7 at 640x480:

       ce-neo-capture 44 7 640 480 source/Rev0/34903733.xbe hud-7.json

   The last path must not already exist. The original XBE path is a local
   identity reference; the running executable must also match the live
   instruction guards. The guest stops at the selected child return or
   earlier rejection. Remove any other debugger breakpoints and resume
   only when ready. Ctrl-C interrupts a remote continue that does not
   reach a requested site. No automatic resume, no fallback to software
   breakpoints, no guest register or data modification.
3. Repeat for object 8 and the remaining visible selection states 40..43,
   taking matching screenshots. For row-placement candidates, inspect
   300..304, 307..311 and 0/1/4/5 individually; these are leads, not proven
   screen rows. Once the SD capture is understood, repeat on the known
   720p test build only if the same live guards pass, using 1280x720
   raster dimensions. A patched build is not certified by those guards.

## Boundaries and interpretation

At 0x182F43 the original EDI is the Neo object and [ESP] the resource
argument. At 0x1AA057 [ESP] is the child object; 0x1AA05C is the return
before the caller adjusts ESP. The script correlates the direct child
with the original label, cursor, drained queue and three table identities.
At 0x1AC6BB/0x1ACA46 the stack contains packet/count/transform/flags.
At 0x1E5052 EDI points at descriptor+0xC (0x1E4DE7 loads the
descriptor, then 0x1E4DF0 adds 0xC). The live source bytes are guarded
before arming; the expected descriptor and FVF are checked against the
same packet including all 36-byte vertex records. Captures contain raw
geometry, packet digest, candidate WVP matrices and viewport. Projection
rejects clipped/nonfinite corners, returns a conservative envelope, and
does not imply pixel coverage. The debugger thread token identifies the
remote thread/vCPU, not necessarily an Xbox OS thread. The nested stack
and owner checks are diagnostic constraints, not lifetime proof.

Only one child per invocation, maximum four simultaneous hardware
breakpoints and 128 draw events; no persistent guest overhead. Cached,
hidden, other object types, no submission and mismatched projection
are reported rather than guessed. Unmatched raw events remain marked.
This does NOT capture all native geometry branches, final GPU viewport
bias, alpha, index contents or complete frame visibility. A successful
capture is evidence to compare with the actual screenshot, not a safe
empty rectangle or authorization to suppress native highlights.

Next: obtain the pair captures and compare the envelopes with the
screenshots in SD and 720p. Qualify native selection identity and
remaining occupied rows before installing the Crystal Config entry
render/input bridge. Keep all original assets, saves and EEPROM intact;
the genuine HUD asset request in issue #1 remains outstanding.

## Batch capture of candidate page objects

The same debugger script now also registers ce-neo-capture-page:

    ce-neo-capture-page 44 640 480 source/Rev0/34903733.xbe hud-page.json

This invokes the existing single-child capture 16 times, in order:
7,8,300..304,307..311,0,1,4,5. To capture only the moving pair, append
the optional comma-separated list:

    ce-neo-capture-page 44 640 480 source/Rev0/34903733.xbe hud-pair.json 7,8

Repeat once for each selection frame (40 through 44) and each actual
raster under investigation. These are repeated draws of one settled
selection, **not a simultaneous frame capture**. The command rejects a
changed owner/resource/scene/key table, root flags/time, child storage
base, debugger thread or menu dimensions; it preserves individual
unsupported, no-draw and projection-error reports. A changing animation
time can legitimately reject the batch: use the original individual
command if necessary. The output is created exclusively only after all
requested captures finish; a failure stops immediately without a
completed batch report. No new breakpoint sites, more than four
simultaneous breakpoints, guest writes or automatic final resume.
These indices are candidates, not a list of verified visible rows.

Host fixture:

    python tools/test_neo_capture_page.py

Four host test cases passed with the exact new batching helper in an
isolated shim: three raster sizes, invalid inputs, changed identity and
early capture failure. The committed fixture imports the full script
with a mock GDB command class; its full-script invocation and the live
debugger path remain untested. This reduces manual capture invocations,
but does not establish screen geometry, native input ownership or a
playable Crystal Config entry. No retail XBE or game data changed.
