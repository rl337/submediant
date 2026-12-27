# Choir control and operator history

## Protocol frozen before the interventions

Agreement experiments at 66cdc32. All gates must pass in each study.
No fitting or post-alignment. Synthetic isolated inputs only. No playback
or singer calibration claims. No instrument presets or performances.

* XA14. At fixed jaw, a flow observer should separate timing, gain and
  aspiration. At 24 kHz use six cycles of 120 samples, with the first
  60 open on a raised cosine and a silent remainder. Independently
  alternate lengths by ±4 samples or gains by ±0.08, or introduce
  0.04 fractional breath amplitude using random signs opposed across
  the symmetric open pulse (seeds 11 and 17). Include dry and combined
  cases. Expect exact cycle spacing, gain and normalized residual per
  pulse within 1e−9. The analytic reference uses symmetry to cancel
  breath in the pulse projection. No true timing marks go to the observer.
* XA15. A bounded change of front area should bring the first resonance
  closer to a nearby section target without moving every vowel. Use equal
  half-length tubes at 343 m/s with a closed inlet and open lips. Front
  to rear area ratios 0.30 and 0.50 represent rounded and open controls.
  Bass, tenor, alto, soprano lengths in cm are 17.8, 16.8, 15.5, 14.5
  and test fundamentals in Hz are (150,190), (165,200), (370,440),
  (410,500). For lower parts seek twice the fundamental only within
  ±20% area. Upper parts open toward 1.03 times fundamental with up to
  50% added area. Compare fixed and adjusted poles with transfer matrix
  zeros within 1e−6 Hz, record R1/f0, require at least one improvement
  over 1 Hz per section, no regression and one unchanged case. No dispersion.
* IR27 and IR28. Compare the same synthetic pair with both related
  scalar FM engines at 24 kHz. On each of eight 64-frame windows measure
  normalized RMS and complex means at 187.5, 562.5 and 937.5 Hz. Require
  each vector's relative error below 0.0001 at two host partitions
  (512 and 37+90+385), with identical partition outputs and repeated
  upstream captures. Carrier step 1/128, modulator step 1/64, 3/16 cycle
  depth, both initially zero phase, two-sample mean feedback scaled by
  2^−shift. Carrier gain ramps from zero to 0.5 then holds. Baseline shift
  4, attack 128 frames. Reserve shift 2 for Dexed and attack 256 frames
  for Android. Require using the baseline on each reserve to miss at
  least one window by over 1%. Q24 table rounding and interpolation make
  this a bounded observation comparison, not a bit match.

## Measured results

The [frozen measurements](https://github.com/rl337/submediant/tree/acce41f0b48edfd8459e47f1ea778783cec2bff4/tests/acceptance/choirs.py)
precede ChoirSourceConfig. Replay with
`PYTHONPATH=src:tests python -m unittest test_choir_source test_feedback`.
The adverse controls remove breath detection, immobilize the jaw and
ignore the reserved feedback and attack settings.

**XA14 verified.** FlowCycles identified all periods exactly without
cycle markers. Across dry, timing, gain, aspiration and combined cases at
both seeds, absolute gain error stayed below 4.45e−16 and residual fraction
error below 2.69e−16. An open flow multiplied by sign noise with opposed
pairs has exactly the prescribed relative residual norm. Unpaired air
noise could leak into the gain estimate. This test needs silent closures.

**XA15 verified.** SplitTract predicts the first pole from the arctangent
of the square root of the area ratio. Independent pressure roots agreed
within 1.14e−13 Hz. Values below give fixed → adjusted R1/f0 in pitch
order from the protocol. These are area proxies, without anatomical data.

| Section | Rounded low | Rounded high | Open low | Open high |
|---|---|---|---|---|
| Bass | 2.0490 → 2 | 1.6177 unchanged | 2.5168 unchanged | 1.9869 → 2 |
| Tenor | 1.9736 → 2 | 1.6283 unchanged | 2.4242 unchanged | 1.9999 → 2 |
| Alto | 0.9540 → 1.03 | 0.8022 → 0.9459 | 1.1717 unchanged | 0.9853 → 1.03 |
| Soprano | 0.9203 → 1.03 | 0.7546 → 0.8898 | 1.1303 unchanged | 0.9269 → 1.03 |

Best improvements by section were 7.36, 4.35, 63.24 and 67.60 Hz.
Six controls stayed fixed, none worsened and two high rounded vowels
still fell below the fundamental at the area limit.

[Pajupilli](luthier2-sources.md#pajupilli) at 066976b4340e, Apache-2.0,
motivates both controls. SHA-256 for the [singer](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/singer.cc)
is `af90fdc8398605fdeace54afdb6142ff4a4f79d4783d6a2761bf060187206aca`
and for the [section notes](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/choir.h)
`e02e439d4035ced42aa0cb92e91e3ec7ce2d9d18cb7abc4a4ac3f96c083b70f4`.
The controls use independent ideal simulations.

**IR27 and IR28 verified as one related family.** CarrierEnvelope adds
a separate carrier attack to OperatorPair. The original two engines
gave identical baseline samples. Worst relative window errors on that
baseline stayed below 3.39e−6, on the held Dexed setting below 3.37e−6
and on the held Android attack below 3.57e−6. Reusing the baseline on
those reserves missed by up to 4.15% and 100.00% respectively. All
partition differences were zero. These are left-aligned observations of
two isolated kernels, without plugin or hardware equivalence.

## Reproducing the direct controls

Use the [archived host](https://github.com/rl337/submediant/blob/acce41f0b48edfd8459e47f1ea778783cec2bff4/scripts/choirs/measure.cc)
in a private build directory. Pinned GitHub codeload tarballs and raw
measurement hashes below are SHA-256. Keep upstream files out of Git.

* [Dexed](luthier2-sources.md#dexed) 6b85c8e3f81e, GPLv3 project,
  directory `source/msfa`, attack 2 blocks, feedback shift 2.
  Archive `be2a963f3f269f86e79615df4008e96bc5c2708773fc9bd17cce0e90020b3851`.
  Output `1c3859d127c47a20baee2b25b4f35dd996549a5d6d33bbd204232d4366cc6e6e`.
* [Android](luthier2-sources.md#music-synthesizer-for-android) f67d41d313b7,
  Apache-2.0, directory `app/src/main/jni`, attack 4 blocks, feedback shift 4.
  Archive `d3b8692598c9f22de6c9326942aaeafaa0bc93095c6d46d59dc89591e12e4f48`.
  Output `7123acec8b51fb7132e1f33d1c7377669e0071f442801851d098de80e15e4c3f`.

On Linux with GCC 14.2 set D to each directory, A to its attack and S to
its shift. Compile the unmodified scalar sources.

```sh
g++ -O2 -std=c++17 -I"$D" -DATTACK="$A" -DFB_SETTING="$S" measure.cc \
    "$D/fm_op_kernel.cc" "$D/sin.cc" -o host
./host > first.raw
./host > second.raw
cmp first.raw second.raw
```

Each pair matched byte for byte. Decode little-endian signed 32-bit
integers divided by 2²⁴. Apply the frozen projection to the first 512
samples and last 512 separately. Only the window measurements are kept.
