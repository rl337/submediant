# Modal bow feedback

## Protocol at d70351d

[FastBowedString](luthier2-sources.md#fastbowedstring), Silvin Willemsen
and contributors, processor header credited to Riccardo Russo. Compare
independent synthetic controls and an external core separately. No fit,
realignment, playback promotion or microphone comparison. Require every
gate in each question.

* **P88a.** A rank-one velocity solve should reproduce a dense implicit
  midpoint solve even on a falling friction curve. Fix 16 modes, frequencies
  220 times mode number in Hz, loss rates 1 through 16 per second, .69 m
  length, fractional bow position .13, 48 kHz, initial rest and 40 units
  of normal load in the normalized modal law. Check one step at .04,
  1/√200 and .10 m/s to include positive, zero and negative slopes.
  Then measure 1024 steps at .08 m/s. Use relative contact speed r,
  friction r √200 exp(.5−100r²) and its tangent at the beginning of
  each frame. Require maximum absolute displacement and velocity errors
  below 1e−9 in modal coordinates and normalized discrete energy balance
  error below 1e−10. Count every frame switching between rising and
  falling friction, our slip boundary proxy. Require a nonempty crossing
  set and exact timing. Report conditioning and single-thread timing
  independently of the verdict. Also reject a constructed singular solve.
* **IR88.** At 48 kHz use the pinned processor's A3 geometry, .085 m/s
  bow, pressure control 2, displacement tap .37 and gain 1. Compare
  positions .13 and reserved .215 at fixed drive, 2048 samples from
  rest. Freeze eight consecutive 256-frame windows per position, retaining
  RMS and complex mean projections at 220, 440 and 880 Hz. Require two
  identical host runs, native relative vector error below .005 in each
  window, and over .05 error on at least one reserved window when keeping
  the first position. These bounds allow floating-point precision and
  projection differences. Compare the core as built, including its
  zero-initialized modulus and zero integer-divided linear loss term.
