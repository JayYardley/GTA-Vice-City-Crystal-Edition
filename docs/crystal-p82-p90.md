# P82 to P90 (24 Dec 2026)

Build in `source/Tests/Crystal-P90`, md5 `a2084aecf1b2680e58ddabf95aa561d9`. Checked in emulation; not yet console tested.

| Build | Change |
|---|---|
| P82 | Shoulder camera: own right-stick aim, shots go to the crosshair, facing, lock-on, crosshair drawing |
| P83 | Shoulder camera: aim zoom, one-handed arm tilt |
| P84 | Crystal Config restyle (gradient and facet shards, drawn with the game's quad routine) |
| P85 | "Crystal Config" naming restored; 128 MB RAM used when present (XBE init flags 7 -> 3, bigger streaming budget) |
| P86-P88 | Trails split into Rich Lighting, Colour Boost and Motion Blur; tabs are Screen, Graphics, World, Camera, Controls |
| P89 | A background per tab, tab-switch animation |
| P90 | The game's Display page only leads to Crystal Config |

## Tests
`test_p82`, `p83`, `p84`, `p85`, `p86`, `p86b`, `p88`, `p89`, `p90`, `p78menu` and `restart78` cover this work. The older suites `crystal`, `legacy`, `p39_fps`, `p53`, `p56`, `p57_p71`, `p63`, `p64`, `p69`, `restart` and `saver` expect earlier layouts and fail.

## Assets
`tools/crystal/assets` holds the scripts that unpack the stock textures from the CAP recording and redraw the money and time digits.
