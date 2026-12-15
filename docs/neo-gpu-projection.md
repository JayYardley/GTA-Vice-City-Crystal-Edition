# Rev0 Neo GPU projection candidate

Continuation of 4ef1e5e. Read-only diagnostic source, NOT installed, NOT
a verified native screen rectangle, NOT a playable calibration XBE.
Independently decoded the complete 3,067,904-byte Rev0 retail XBE and
verified CRC32 83A9CDC8. All addresses are virtual.

## Native submission chain

- 0x1D4270 builds a descriptor at [0x5AB478]+0x5AC2F8. Low 16 bits
  at +0 hold count, +4 source pointer, +8 stride (36), +0xC flags
  (caller flags OR 0x18), +0x10 an optional transform pointer.
  0x1D42EE invokes 0x1DC3C0 with the selected pipeline, descriptor
  and 1. 0x1D4340 sets descriptor+0x30 primitive, +0x34 indices and
  +0x38 count; 0x1D440A invokes the executor with a draw pipeline,
  descriptor+0xC and 0. Type 4 selects the +0x5AC2CC draw slot.
- The original binary's data at 0x2BB330+0x100 has CRC32 5882C732.
  Contains ImmInstance.csl and XboxSubmitNoLight.csl and their
  callback pointers. Getter 0x1E5270 returns 0x2BB378;
  0x1E5280 returns 0x2BB3D0. The pipeline builders at 0x1E07F5
  and 0x1E08F9 call those getters respectively. 0x1E0819 calls
  0x1D4530 to register the instance pipeline, and the second builder
  registers its draw pipeline for all five primitive classes.
  Instance callback 0x1E5250 stores the supplied descriptor in
  0x2CBA2C. XboxSubmitNoLight callback is 0x1E4DE0.
  These are static default-path findings; qualify actual selected
  pipelines and descriptor identity live.
- XboxSubmitNoLight constructs a 4x4 transform from the optional
  descriptor matrix (or uses identity for null/identity flag).
  Call 0x1E4F24 passes transform index 6 and a stack matrix to
  0x275840. At 0x1E504D it sets FVF 0x42 or 0x142 according to
  descriptor flag bit 0, using 0x1D7D60 (cache at 0x2CB500).
  At 0x1E5052 the call has returned and the native XYZ submission
  has not yet begun. The later loops copy XYZ and packed color,
  and optionally UV, into GPU submission storage, rather than
  writing CPU-projected XY. Indexed and non-indexed branches exist.
  Do not treat the raw strip as XYZRHW. Do not globally hook the
  shared submission routine or infer that every Neo object uses it.
- 0x275840 copies 16 DWORDs to [0x286BE8]+0xC60+index*64.
  0x1DA30D passes index 0 in the camera setup, and 0x1DA417
  passes index 1 after constructing the projection. The device
  transformation setup at 0x280280 uses +0xC60 and +0xDE0.
  Candidate row-vector transform order: world (+0xDE0),
  view (+0xC60), projection (+0xCA0). The native viewport setter
  region 0x275AE0 writes x,y,width,height,minZ,maxZ at +0xEE0
  through +0xEF4. These offsets are verified on Rev0, not borrowed
  from another title. GPU viewport scale/bias, clipping, render
  target and subpixel behavior still need live comparison.

## Candidate projection helper

tools/native/neo_projection_rev0.h connects the previous bounded raw
strip extent to the cached D3D transform/viewport state at the candidate
post-FVF interval. Requires same raw packet, correct descriptor fields,
primitive and count, FVF cache, device and stable matrices/viewport
before and after projection. Caller must establish owner, device,
same-thread lifetime, source packet contents and matching selected
pipeline and actual raster dimensions; these checks do not make a
native raw-memory reader safe. It does not qualify index contents,
other geometry batches, hidden/transparent shapes or cached path.

Projects eight corners of the raw XYZ AABB through the candidate
world/view/projection matrices, divides by positive W and maps to the
active viewport. With positive W throughout, the mathematical
linear-fractional envelope contains all vertices of that box. Rejects
any clipped corner, invalid float, unsafe span, or changed state.
This conservative rejection may omit valid partially clipped geometry.
The result is a float geometry envelope, not exact raster coverage,
and cannot yet authorize entry placement or highlight suppression.
SD/HD resolution derived from caller's validated live raster, not
hardcoded 720p. No heap, native calls, device writes, render target
or persistent storage. Do not invoke every frame in production.

## Tests and next milestone

Host copies of header and fixture (CRC32 6C60D796 and 19646919)
compiled and ran with:
    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror test_neo_projection_rev0.c -o test_projection
    ./test_projection

Observed PASS for five synthetic raster dimensions (640x480,
720x480, 720x576, 1280x720, 1920x1080), world/view translation
and scale, W division, subviewport, both FVF branches, 133 individually
failed reads, 65 changed rechecks, clip and nonfinite rejection and
unchanged failure output. Local build used an isolated dependency shim
matching the existing CE_NeoRead32 and CE_NeoStripBounds declarations,
not actual Xbox memory. Freestanding i386 -Os wrapper compiled:
2156 bytes text, 0 data/BSS, no undefined symbols. No measured Xbox
memory use or performance. Audit region/call guards expanded using
direct retail byte reads; complete local Python audit not run.

Next practical milestone is an opt-in, owner-scoped live diagnostic
build, not another speculative geometry layer: correlate raw strip and
post-FVF candidate samples from actual objects 7/8, compare projected
envelopes with retail menu screenshots at SD and 720p, and capture the
remaining native rows. If the default pipeline or shape type differs,
fail closed and identify the actual branch. Only then authorize a
free rectangle, native highlight/input ownership and Crystal Config
entry routing. No XBE, saves, assets, INI or EEPROM modified. Genuine
HUD assets (issue #1) remain outstanding.

Correction after 4e36fd6: the raw/projected packet checks now use the
retail scratch pointer at 0x5AAA44. Original operands at 0x1AC6B4 and
0x1ACA3F are 8B 0D 44 AA 5A 00; the separate index-array immediate is
0x5AA540. The earlier fixture used the incorrect 0x5AA544 too, so its
passing result did not validate the live address. Regression fixtures
now reject a reader exposing only the old address. No live capture yet.
