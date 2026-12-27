# Tract motion, closure memory and venting

## Registration

Base `66cdc32`. [PMS](luthier2-review-air.md#voice-choir-and-electronic-paths)
at e788369a3627 motivates a parallel vowel path. [Paul Batchelor's Voc](luthier2-sources.md#voc)
at 35b38ac3f7f92be685731c11d4c8d071220aa723 follows Pink Trombone.
Use separate synthetic controls and a direct, isolated upstream tract.
No fitted parameters, singing samples, physical calibration or promotion.

* XA13. With sound speed 340 m/s at 24 kHz vary length sinusoidally at
  10 Hz about 12 samples by ±2.3 samples. Observe the final second after
  one second of warmup. Compare linear delay to nearest-sample timing.
  Require at least 10 dB reduction in unwanted sideband power beyond
  ±200 Hz at 1 kHz both before and after adding 25% of the parallel
  formant path. Reference the analytic continuous delay. An equal direct
  and six-sample nasal return should suppress a 2 kHz probe by over 60 dB
  relative to 1 kHz before blending and by less than 30 dB afterwards.
* P39a. Carry constriction position, diameter and nasal opening over
  separate events. At 48 kHz with 512-frame updates, compare every step
  to a hand scheduled motion at 15 diameter units/s return, double closure
  speed and quarter speed nasal opening. Require error under 1e-9 model
  units, partition invariance, and at least .1 units difference on reset.
* P39b. At fixed drive and 40 ms closure, predict the energy proxy at
  release using a leaky compliant pocket. Compare normalized pressure
  squared to a two-pocket simulation with finite communication. Hold
  vent areas .02, .06 and .12 out of the sealed calibration. Require
  maximum absolute error below .03 and smaller error than a constant
  burst and Voc's .05 area gate on every holdout. Require zero releases
  with no prior closure. This proxy and the upstream impulse are separate.
* IR39. Match Voc's first 512 output samples after the transient begins
  on silent drive, with oral position 36 reopened at block 7 and 11 and
  reserved block 14 at 48 kHz. Repeat the reserve with a .30 vent instead
  of .01. Compare onset frame exactly and four consecutive 128-frame
  window energies within 0.1% relative each. Vented output must be silent.
  Require two identical fresh host runs. No alignment or gain adjustment.

## Frozen observations before native intervention

The independent ideal sweep gave 5.18e-26 out-of-band power, nearest
sample 1.70475e-4 (unit sine). The hand history uses six closure steps at
section 36 and three reopening steps. For P39b split a unit compliance
in half. Feed the first half from unit pressure through conductance 25,
join halves with conductance 2000, leak the second through 500 times
vent area. Conductance over compliance is in inverse seconds. The exact
matrix exponential gives distal normalized energies .722278, .405563
and .199983 versus constant (1,1,1) and area gate (1,0,0).

Direct host at 48 kHz, zero external drive, one obstruction at 36.
The [source](https://github.com/PaulBatchelor/voc/blob/35b38ac3f7f92be685731c11d4c8d071220aa723/tract.w)
is MIT CWEB, generated C public domain, documents separate CC BY-SA.
Downloaded codeload archive SHA-256
`3fdd8ff767143aafd97398abacef56c79a63416af6eb4c51e999ea3ad1af0020`.
In a private extract run `ctangle voc.w` (4.11), copy the archived
scripts/voc_host pair alongside voc.c (SHA-256
`5a93ba078d127184db5ddc43c336d2928b93e1a9864957c9dd9c8999f2754829`),
then `cc -O2 -ffp-contract=off voc_release.c -lm -o release` with GCC
14.2 and run `./release`. Double precision, zeroed instance, rate shim
only. Both fresh processes produced [the frozen rows](../../tests/fixtures/tracts/voc_release.txt)
with SHA-256 `88c6db5f5ccc60d319ce10558d253d27e8bb93d4f78c1ed0ad0cd8f6b1448e7a`.
Each row gives reopening block, first nonzero sample (−1 for silence)
and sums of squared samples, no trim or normalization. Upstream records
the closure before moving, hence the one-block lag after opening.

## Results

Host and controls at [c68db54](https://github.com/rl337/submediant/tree/c68db54703abbe279fc7b971f070eb586bb4fb04/scripts/voc_host).
Replay the current checks with
`PYTHONPATH=src:tests python -m unittest test_tract_motion`.

* **XA13 verified.** The minimum spur reduction was 37.31 dB. The isolated
  2 kHz cancellation exceeded 200 dB (numerical floor) and became 20.57 dB
  after mixing the 700 and 2050 Hz cascade at Q 2. Worst isolated RMS error
  against analytic delay was .002994. A .01 RMS regression guard was added
  after observation. This two-path approximation tests masking, without
  inferring the zero of a real singer.
* **P39a verified.** Worst history discrepancy was 2.23e-16 model units,
  split error zero and reset difference 1.34. A vented gesture suppressed
  the release. Moving the sealed constriction left one event at section 35.
* **P39b verified.** Combining the pockets into one state gave maximum
  normalized error .003275. The narrowest error advantage over the better
  simple control was .19768. There were no events without closure.
  This result applies only to the high communication conductance tested.
* **IR39 verified.** The first nonzero sample occurred at frames 4099,
  6147 and 7683. Largest relative window energy error was below 1.4e-14
  on development and reserve. The vented reserve stayed silent. The
  release has the same local shape across timings because the tube was at
  rest. The native comparison uses Voc's initialized internal nasal line,
  changing junction, double-rate scattering and prescribed symmetric
  impulse. It does not predict a voiced transition or later decay.
