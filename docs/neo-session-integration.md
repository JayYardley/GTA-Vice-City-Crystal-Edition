# Crystal calibration session integration (Rev0 source)

This connects the previously separate calibration controller, semantic input
router and scoped Neo renderer into one owner-side session. No retail call
site, native button registration, XBE build or on-console test is claimed.

- Only the verified main object identity, live top identity, resource,
  generation, active timing/raster and stable profile identity can open
  a session. The caller must obtain those from a qualified Settings row
  activation; a caller-supplied proof is not itself evidence. A generation
  change invalidates even same-address resource reuse.
- Opening and cancelling do not write global geometry or the INI. Preview
  stays within the editor's own geometry; the existing HUD sample renderer
  must consume it. Apply is acknowledged only on a synchronous callback
  success covering both persistence and publication of validated geometry.
  A clean failure remains on Apply and displays a failure message. An
  uncertain or partial transaction quarantines further entry.
- A fresh one-shot input epoch and successful current-page draw are needed
  for actions. Reject duplicate epochs and never replay captured events.
  Release barriers suppress the opening/exiting edge, including Start.
  A clean draw failure closes the panel and begins release handoff. A dirty
  result quarantines new entry; ownership is released on fresh neutral
  input or immediate actual native owner loss. Never reset dirty graphics
  state automatically.
- A changed resource/mode/layout/top identity closes the editor without
  restoring coordinates from the old presentation. No device reset, EEPROM
  changes, save changes, allocations or additional render targets.
- The native caller must publish ce_neo_owner only after open succeeds,
  drain ce_neo_actions once at the qualified update boundary, and clear
  the gate on release/abort before the next native dispatch. It must supply
  the actual native Settings activation and preserve parent selection.
  The session does not install the input, draw or menu hooks.

Host fixture (mock native rendering and commit only):

    cd tools/native
    cc -std=c99 -O2 -Wall -Wextra -Werror screen_geometry.c screen_defaults.c crystal_config.c crystal_ui.c neo_input_router.c neo_primitive_rev0.c neo_ui_rev0.c neo_session_rev0.c test_neo_session_rev0.c -o test_session
    ./test_session

Still required before a runnable XBE: genuine Settings row and focus
binding; poll scheduling/epoch proof; native primitive and font callbacks
with complete state restoration; owned retail HUD samples; real camera
and geometry application paths; user-supplied CrystalHD.ini schema and
FATX-safe persistence. The current code is not a finished in-game screen.
