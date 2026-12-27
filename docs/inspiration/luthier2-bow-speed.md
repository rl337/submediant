# REF21 · Can bow travel isolate speed from normal load?

## Registration at 367c907

Before comparing stopped pitches, ask whether a shared speed axis can
leave bow pressure and gain independent. No stopped pitches, transfer
filters or previous scoring cases enter this test. The dry native
[stroke](../../src/submediant/luthier_reference_voices.py) currently
exposes velocity and pressure. Inspect where each goes. Do not rename
note velocity as bow speed or assume a physical conversion from wave units.

Test the manual position route in [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L2231-L2239)
(MIT or Apache 2.0). Predict that doubling ramp slope doubles mean bow
speed within 5% while mean effective normal load stays within 5% of its
original value at each pressure. Require the mean speed to stay within
5% of its command and vary by at most 5% across pressures. Require both
seeds, unchanged output energy after observation, bitwise repeatability
and positive finite means. Any failed bound disqualifies the route.
A pass would still need a documented scale and an independent native
control. No fitting and no physical speed claim.

Run fresh single cello voices at 48 kHz, MIDI 50, velocity .82, no vibrato
or ambience, defaults otherwise. Fix output gain. Set manual position
at frame i to .5 + speed × i / (48000 × .05), using .04 and .08 in
engine wave units, pressures .35 and .65 and seeds 37 and 61. Read
actual velocity and [capped normal load](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L2470-L2486)
after the second oversampled tick of frames 7200 through 11999. Use
arithmetic means over the same 100 ms interval for both channels.
