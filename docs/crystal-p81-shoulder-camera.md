# P81: over-the-shoulder camera (EXPERIMENTAL)

Stays experimental, and off by default, until Jay says otherwise. Not yet tried on console.

Crystal Config > Camera > Shoulder Camera (ini `ShoulderCamera=0/1`). Modern camera, on foot, closest White zoom.
Position and wall collision only: no reticle, and shooting and movement are the game's own.

Code: `tools/crystal/ots.c`, hook on the call at 0x81721. Test: `tools/crystal/test_p81.py`.
