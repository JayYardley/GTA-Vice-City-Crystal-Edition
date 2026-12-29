#ifndef CE_NEO_HELD_REV0_H
#define CE_NEO_HELD_REV0_H
/* The current array contains 23 signed 16-bit native pad slots. The host
 * must confirm a fresh, valid frontend pad sample; neutral is not validity.
 * Held bit 9 represents native menu toggle slot 14 (release only).
 * On failure, return zero and leave a non-neutral mask if supplied. */
int ce_neo_held_from_pad(const volatile short *current, int deadzone,
                         int fresh, unsigned *mask);
int ce_rev0_neo_sample_held(int fresh, unsigned *mask);
#endif
