# RE53 · Does a longer calibration isolate a flute return?

## Registration at 391d71b

A flute designer wants to time the first sound returning toward the
player as breath starts. If a search ends at its strongest sample, that
sample could still be on the rising edge of a later wave. The timing
would then be misleading as a predictor of the note's onset.

Repeat [RE52](luthier2-air-retries.md) on the eight development attacks
only. Predict that a separately measured differential return will have
the same timing at early and late excitation, travel toward the player
across two observed faces and leave at least one usable reading in every
aim × ramp group within the original 288 samples. No forecasts or held
attacks. A missing or mismatched capture stops scoring.

* Freeze RE52 at the original face four cells toward the foot. Keep aims
  0 and 100 µm, seeds 17 and 29, ramps 8 and 32 ms, one 6 mm edge at 500 Pa
  target and all holes open. Preserve the [XA37](luthier2-jet-search.md)
  grid, 48 kHz clock, first 256 jet samples and delays 0–32. Require
  .70 correlation, .05 separation at four samples, .20 energy separation
  at 200 Hz, all edge exclusions and the named warnings. Require 12/12
  clear controls with exact delays and under 20 Hz pitch error and 0/60
  adverse accepted with seeds 41 and 53. Verify both baseline and trial.
* On fresh copies of each development attack, calibrate for 384 samples.
  Keep the unperturbed copy and add either +.1 or −.1 m/s at sample 48
  or 176 of a separate copy. At faces +4 and +6 isolate the incoming
  pressure in Pa with [the curvature separator](../../src/submediant/pressure_analysis.py).
  Check against the independent host calculation within 1e−10 Pa.
  Require identical pre-pulse histories, repeatable captures and exact
  recovery of the +4 original 288-frame positive-pulse records.
* Difference each pulse with its unperturbed copy. For each polarity
  and their central difference require a nonzero, unique interior peak of
  absolute response over 0–96 and 0–192 frames after injection. Require
  those six peak times to agree within one frame at each face and start
  time. With .975 Courant, a returning wave should cross face +6 before
  +4 by roughly two samples. Require one through three samples for each
  central difference in both brackets. The peak of a driven simulation
  includes the exciter and bore. It does not measure jet speed directly.
* Use only the first 288 unperturbed frames at the new face +6 for the
  candidate. Require the two long-bracket central peaks there and the
  selected lag all strictly inside 0–32 and within one sample, plus all
  quality and directional checks. Keep the early and late clocks, two
  independent seeds per cell and all four coverage gates. No delay fitting
  or picking the better face after observing the calibration.

## Result

**RE53 refuted for usable timing.** Neither receiver qualified any of
eight pairs. The late differential return had the expected direction in
all eight attacks. Its strongest peak arrived too late to serve as a
0–32 sample reference. The early disturbance in the slow ramp still
peaked at the end of both calibration windows. The global maximum in a
changing feedback loop cannot yet be treated as first arrival.

Every baseline and trial control retained its named decision. All 12
clear delays were exact and worst frequency error was 6 Hz. All 60
adverse cases were rejected. Host and injected incoming pressure agreed
within 8.89e−16 Pa. All pre-pulse, paired-prefix and byte repeat checks
passed. The table compares the original and candidate face on the same
unperturbed history. Lag is the selected correlation offset in frames.

| Aim µm | Seed | Ramp ms | Lag +4 → +6 | Signed correlation +4 → +6 |
|---:|---:|---:|---:|---:|
| 0 | 17 | 8 | 0 → 0 | .06729 → .05198 |
| 0 | 17 | 32 | 4 → 0 | −.03669 → −.03139 |
| 0 | 29 | 8 | 0 → 0 | .33789 → .29751 |
| 0 | 29 | 32 | 0 → 0 | .34092 → .32020 |
| 100 | 17 | 8 | 0 → 0 | .06719 → .05182 |
| 100 | 17 | 32 | 4 → 0 | −.03675 → −.03146 |
| 100 | 29 | 8 | 0 → 0 | .33779 → .29732 |
| 100 | 29 | 32 | 0 → 0 | .34090 → .32016 |

The next table compares the old positive-pulse maximum with the central
difference of opposite pulses. Entries are lags from injection in frames.
At 48 kHz one frame is 20.83 µs. Bracket endpoints are censored.
Both signs and the central difference agreed to within a frame.

| Ramp ms | Injection frame | Old +4 through 32 | +4 through 96 / 192 | +6 through 96 / 192 |
|---:|---:|---:|---:|---:|
| 8 | 48 | 32 | 96 / 143 | 96 / 141 |
| 32 | 48 | 32 | 96 / 192 | 96 / 192 |
| 8 | 176 | 21 | 65–66 / 65–66 | 63 / 63 |
| 32 | 176 | 28 | 69 / 69 | 67 / 67 |

For the 8 ms late pulse, +4 reached 65 only for aim 100 and seed 29
in the negative and central traces. Every other late lag was invariant.
The +6 late peaks were 1.313 or 1.396 ms after injection. The old
32-frame search ended at .667 ms. Lengthening only calibration leaves
all four development groups at 0/2 accepted, even before considering the
pulse constraint. Each new unperturbed maximum is at the zero-lag edge
and below .70. Both forecasts remain sealed.

A further study should isolate the first return from subsequent loops.
Prescribe an outgoing pulse in a known lossless path with feedback held
fixed. Check its arrival and direction at both faces, including a path
too long for the causal support. Only then apply the estimator to the
loaded attacks with the original rejection and coverage tests. Avoid
shifting the observation clock based on the largest peak in a long run.

## Replay

Use the [one-off driver at d72ebf9](https://github.com/rl337/submediant/blob/d72ebf9/scripts/b34_jet.py)
with full Git history and a fresh output directory. The [frozen protocol](https://github.com/rl337/submediant/commit/fbe66cb)
precedes the new captures. Use Linux x86-64, GCC 14.2.0 and Python 3.13
with the CI dependencies. Set PJ to an absolute path to the
[Apache-2.0 Pajupilli checkout](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L733-L817).
The driver checks each source blob against tree
`bcbf236fb7e3707d3dd756aec377a2cac14a2cf2`. The original flute.cc SHA-256
is `818f2a8ebf65de6202f2678851bc17ac6ec47b4c63455baf83ce4e67697e5c20`.
Each probe is run twice with identical output. Upstream code and generated
pressure histories stay local. Run the following from the checkout root.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1
d=build/luthier2/jet34-replay
python scripts/b34_jet.py "$d" baseline
python scripts/b34_jet.py "$d" trial
python scripts/b34_jet.py "$d" audit
python -m unittest test_jet_timing test_jet_quality test_jet_search test_pressure_analysis test_wind_feedback
```

Local SHA-256 of the paired JSON captures follow. The separate audit
reproduced the trial measurements exactly. All 12 focused tests passed.

| Capture | SHA-256 |
|---|---|
| RE52 baseline | `7631e21c5c0b576fa727ff8029b8504da777eab808daa5764146024a72e580e3` |
| Extended face +4 | `e7a97bbd4d644d727d5ba737a73fff4434d5c72523d611ce5ceeebbc441b1b3b` |
| Extended face +6 | `b5df573d877796416e8d137d9122ab7b2bdd94caee5cba6333aa527f440da7bf` |
