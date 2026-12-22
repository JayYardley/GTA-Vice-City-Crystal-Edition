# Crystal P67: running direction held, Camera Follow default 6

Not yet tried on hardware.

- Camera Follow defaults to 6 (was 4). An existing `CrystalHD.ini` value is kept.
- Modern camera, on foot: pull the stick back (within 50 degrees of straight back) and the running direction is held.
  After 0.5 s the follow camera is allowed to swing all the way round behind (about 4 s at follow 6).
- The hold ends when the stick is released or moved more than 40 degrees, the right stick is used,
  shoulder 1 or Circle is held, or the follow camera stops running (vehicle, pause, cutscene).
- It works by rotating pad 0's left stick by the camera's turn since the hold began. State at 0x600FA0-0x600FC0.

Check: `tools/crystal/test_p67.py`.
