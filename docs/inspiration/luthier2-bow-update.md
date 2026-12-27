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

## Measurement and verdicts

The [frozen comparison](https://github.com/rl337/submediant/blob/5ba08275289eda05a2592651420b9cd9ca3af033/tests/acceptance/bowupdates.py)
precedes [BowUpdateConfig](../../src/submediant/bow_update.py). Recheck with
`PYTHONPATH=src:tests python -m unittest test_bow_update`. These are offline
component comparisons with independently injected flat-slope and fixed-site
adverse controls.

**P88a verified** · `taloneth_friction_slope`. With time step k and contact
projection a, eliminate midpoint displacement to obtain a velocity-increment
matrix with diagonal 1 + (kω/2)² plus (k/2) times the loaded friction
slope times aaᵀ. The rank-one correction divides by one plus that
coefficient times the contact mobility. Reject absolute pivots ≤1e−12.
The dense control retains both equations. Compare the change in half the
sum of squared modal speed and squared ω-scaled displacement against
midpoint work of the tangent-linearized force and explicit damping.
Normalize by peak modal energy.

| Speed m/s | Peak 2-norm condition of velocity matrix | Minimum pivot | Largest state error | Peak normalized work residual |
|---|---:|---:|---:|---:|
| .04 | 1.144 | 1.125 | 2.17e−19 | 2.21e−16 |
| 1/√200 | 1.053 | 1 | 4.34e−19 | 0 |
| .10 | 1.128 | .921 | 6.51e−19 | 0 |
| .08 | 1.235 | .904 | 5.50e−14 | 3.27e−16 |

The dense stroke residual was 1.83e−14. All 19 transition frames agreed.
The two slopes change sign at either side of the peak in the friction
magnitude. This is not an empirical stick-slip observation. The singular
unit control fails closed. No general conditioning guarantee follows.
On Linux x86-64, single OpenBLAS thread, Python 3.13.18, one warmup
then seven calls each, median time for 1024 frames was 26.72 ms dense
versus 10.39 ms native including array setup. Timing reflects these two
Python implementations on this host only.

**IR88 verified** · `taloneth_bow_site`. Maximum relative window errors
were 1.912e−5 at .13 and 2.017e−5 at .215, versus a worst .41033 for
the fixed-position substitution. Each vector uses the Euclidean norm
of RMS and real and imaginary projections, phase reset at each window.
At 90 tension modes the processor does not transfer the supplied Young's
modulus to its oscillator field. The linear damping coefficient also
evaluates to zero. The native TensionString uses these effective physics.
This comparison does not qualify bending stiffness or the plugin UI.

## Reproducing the reference

Fetch these two processor files and Global.h from the
[pinned source](https://github.com/SilvinWillemsen/FastBowedString/tree/9b7c9ffbd52a6ecc36b50869a1e8d7a78d89a9e4/Source)
with original CRLF endings. Preserve the
[MIT notice](https://github.com/SilvinWillemsen/FastBowedString/blob/9b7c9ffbd52a6ecc36b50869a1e8d7a78d89a9e4/LICENSE).
In a private directory place them beside the two
[archived host files](https://github.com/rl337/submediant/tree/5ba08275289eda05a2592651420b9cd9ca3af033/scripts/bowupdates).
The shim supplies standard types and π only. For GCC 14.2 remove the
unused Eigen include and invalid storage qualifier on a type declaration.
The processor itself is unchanged.

```sh
sed -i 's/static struct String/struct String/; /#include "..\/eigen/d' Global.h
g++ -std=c++17 -ffp-contract=off -O2 -I. ModalStiffStringProcessor.cpp capture.cc -o capture
./capture > first.raw
./capture > second.raw
cmp first.raw second.raw
```

Both runs matched byte for byte. Read little-endian float32 displacement,
2048 samples per site in order, promote to float64 and apply
`observations` from the frozen comparison. Only projected summaries ship.

| Input or output | SHA-256 |
|---|---|
| ModalStiffStringProcessor.cpp | 6f3d2ba8d8bca2c8a8c556f2ed07c2e7fc312ca6718408a8ade02553b243841c |
| ModalStiffStringProcessor.h | 2e7eccdd72357829ab986272a429b385fd8acd6ef4fa4cb09b92f1ab1bab7d05 |
| Global.h original | 02cce5ddf1d78579f980ffe809df9796a86549f49de6b4161772da1f37472596 |
| Global.h portable | ef5ef1253d236378d3c4e30b501f3bdd742b37e400e44b1b4a207c401e9c7b50 |
| LICENSE | 476a1a4106cf89289469b289015df2567b8e70bd3e287f3f3239488970b58ecd |
| Both outputs | 679233770b90e8e12bc0706bca55978509a0bfdc301f16d56d4cee5eb0c4cdd8 |
