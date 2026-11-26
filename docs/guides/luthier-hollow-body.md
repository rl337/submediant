# Hollow-body and recording-space hypotheses

This opt-in Luthier experiment investigates the perceived solid-versus-hollow
difference in the violin comparison. It separates direct pitched-signal balance,
an uncoupled resonator, a coupled-coordinate body proxy, early reflections and a
diffuse recording-space tail. Accepted instruments remain unchanged.

## Reproduce

```sh
python3 scripts/instrument_study.py luthier hollow-body --help
python3 scripts/instrument_study.py luthier hollow-body register build/luthier-body-response-v2 build/luthier-hollow-body-new
python3 scripts/instrument_study.py luthier hollow-body run build/luthier-hollow-body-new
python3 scripts/instrument_study.py luthier hollow-body audit build/luthier-hollow-body-new
python3 scripts/instrument_study.py luthier hollow-report build/luthier-hollow-body-new build/luthier-hollow-report-new
```

Use new output directories. `fit` and `evaluate` are also separate subcommands.
Registration freezes the source archive, inputs, grids, objective, controls,
budgets and selection policy. Completed artifacts are audited against their
archived implementation. No command promotes or commits an instrument.

The initial results are in `build/luthier-hollow-body-v1`; continuous phrase
auditions are in `build/luthier-hollow-report-v1`. The latter uses the first six
seconds of the source excerpt by position, including both fitting and evaluation
notes for listening. These clips are not separate validation data. They reuse
the parent audition gains, with a common five-millisecond end fade and no further
normalization. The original evaluation-note comparisons and full phrase WAVs are
also retained.

## What the body proxy represents

[Woodhouse's discussion of violin signature modes](https://euphonics.org/5-3-signature-modes-and-formants/)
describes A0 as an air resonance modified by flexible plates, with plate motion
and f-hole airflow contributing with different phase. It also describes coupled
top-and-back body modes. That motivates this test, but does not identify the
recorded violin's dimensions, modes, or radiation pattern.

The diagnostic uses two mass-normalized generalized coordinates, described as
plate-like and air-like. With angular frequencies wp and wa, the stiffness is
`[[wp², -k*wp*wa], [-k*wp*wa, wa²]]`. Both damping coefficients are
`2*ln(1000)/T60`; the plate-like coordinate is driven by `wp²*input`. The output
proxy is `(-r*plate_velocity + air_velocity)/wp`.

This is a stable coupled oscillator, not a calibrated far-field pressure model.
The parameters are hypotheses. T60 specifies uncoupled damping, not the assembled
system's measured decay. Peak normalization permits shape comparisons but removes
absolute radiation-efficiency information. Raw peaks, normalization, discrete
poles and fitted signed gains are recorded. The bilinear digital implementation
is tested against the continuous transfer function at prewarped frequencies.

At zero coupling the air coordinate is unexcited, so the response simplifies
exactly to one driven mode. Six deduplicated uncoupled shapes are compared with
72 coupled shapes; the larger coupled search does not establish a physical cause.
An equivalent general transfer filter remains an alternative explanation.

`HollowBodyOptions`, `CavityProxy`, `HollowBodyFactory` and
`HollowBodyRuntimeConfig` provide typed, identity-pinned opt-in playback. Returning
the body output plus `(direct_gain - 1)*pitched` changes the graph's final direct
coefficient without changing production routing. The cavity contribution also
receives only the pitched stem. Contact noise is unchanged. Room processing is a
separate external hypothesis, never folded into the instrument's parent hierarchy.

## Frozen comparison

The baseline is the richer response from the previous experiment. Its old body,
source and performance parameters remain fixed. The same fourteen fitting notes
and ten disjoint evaluation notes come from one previously examined URMP violin
recording. This is conditional development evaluation, not fresh validation.

- Direct coefficients: 1, 0.75, 0.5, 0.25, 0.
- Plate-like frequencies: 420, 500, 580 Hz; air-like: 240, 280, 320 Hz.
- Coupling: 0 for the control, 0.2 or 0.4 for coupled shapes.
- Uncoupled damping settings: 40 or 120 ms; plate radiation weights: 0.25 or 0.75.
- Signed cavity correction gains: ±0.25, ±0.5, ±1.
- Early-reflection delays: 12, 19, 31, 43, 59, 73, 89 ms. Tap-weight decay
  settings: 0.08, 0.2, 0.4 seconds; these are not actual room-tail lengths.
- Diffuse control: one fixed seeded, low-pass-filtered noise IR, zero before
  30 ms and truncated at 600 ms, with 0.3-second amplitude weighting.
- Room mix: 0.1, 0.25, 0.5, plus the unchanged baseline.

Every search retains a neutral candidate. The uncoupled search includes the
best direct-only result; the coupled search includes the best uncoupled result.
Reports distinguish search class from selected mechanism. An independently
preregistered diagnostic preset is retained for listening and is never a winner
selected from evaluation.

The fitting objective is equal-note mean full-spectrum squared Hellinger distance,
using 2048-sample symmetric Hann windows with 240-sample hops fully inside each
note. No per-note gain fitting or complexity penalty is applied. Whole-phrase
filter state is preserved before extracting note windows. Complex FFTs are added
before computing power. All selections are frozen before evaluation.

The run used 2358 objective calls and 82 new hypothesis shapes. The recorded shape
count describes the new grid; inherited baseline preparation is separate. The
pitched-path transfer cap is four. Body peaks use dense grids and local refinement.
For room FIRs, a frequency-grid derivative bound accounts for peaks between FFT
samples; the resulting IR bound is combined with the measured baseline peak.
Neither is a mechanical-passivity or mixed-output-energy claim.

## Findings

Primary reference-percentile magnitude error on the ten evaluation notes was:

- Baseline: **46.2613%**.
- Direct balance: **46.0597%**.
- Uncoupled: **46.1629%**.
- Coupled: **55.0366%**.
- Early reflections: **46.8220%**.
- Diffuse tail: **45.7864%**.

These level-sensitive errors include within-band discrepancy and model-only
energy over DC–Nyquist. Every candidate uses the same reference-only edges per
note. The requested eleven bands resolve to fewer bands where quantiles cannot
be separated. Raw level differences remain visible; only listening is RMS matched.

Full-spectrum shape distance (0–100, lower is better) was respectively **30.6812,
30.5079, 30.5505, 31.4695, 29.9381, 30.5281**. Its normalization removes overall
level, so it is distinct from the primary percentile magnitude metric.

The coupled winner trained well (26.2429 versus baseline 27.5377) but generalized
worse. It selected direct coefficient 0.5, plate-like 580 Hz, air-like 320 Hz,
coupling 0.4, damping setting 120 ms, radiation weight 0.75 and gain +1. Several
parameters are on the registered boundaries. No grid expansion was performed.
This result does not support replacing the current violin with that proxy and
does not show that a real violin lacks important cavity behavior.

Direct-only selected 0.75. It improved shape error on seven notes, but only
slightly in aggregate. Since the contact path remains fixed, reducing direct
pitched signal also increases the relative contact contribution. Pre-room
direct/body and direct/contact power ratios are published; correlated branch
powers are not fractions of final mixed energy.

Early reflections selected the 0.4-second tap-weight setting and mix 0.5. They
improved shape distance on seven notes and harmonic-motion RMSE from **0.032559
to 0.030585**, but worsened the primary level-sensitive error. The diffuse tail
selected mix 0.25, slightly improving percentile error while worsening harmonic-
motion RMSE to **0.033107**. There is no consistent overall winner across metrics.

Only notes 32, 35 and 69 support the harmonic-motion diagnostic. This small sample
cannot establish a general mechanism. The recording has no sufficiently long
inter-note gap for the registered decay observation after edge guards, so no
measured body/room decay is inferred. No model was promoted.

The evidence supports retaining recording-space controls in further comparisons.
It does not identify room acoustics as the cause of the perceived hollowness.
Longer sustained notes, clearer releases and another recording would help separate
these explanations. Listen to the continuous phrases before changing the model.

## Validation and limitations

All seven evaluated native body candidates, including the fixed diagnostic,
match their cached waveforms within 1.7e-15 and reproduce exactly with 137-frame
studio blocks. Contact output is unchanged. External room convolution repeats
exactly on those replays; it is not claimed as a native room implementation.

Tests cover continuous/discrete transfer agreement, normalized peaks, stable
poles, zero-coupling invariance, signed/non-unit-direct state, full impulse decay,
native/cache equivalence, strict options, room timing and peak bounds. The full
suite passed 825 tests with four skips. Targeted Luthier checks also cover the
final reporting commands.

The inherited license record identifies CC0-1.0 in official URMP deposit metadata.
The user-supplied local archive matches the published layout but was not byte-
verified against the published archive. Instrument identity, physical dimensions,
microphone position, room, bow and rosin remain uncertain. The existing low modes
already approximate some body response; this additive experiment does not prove
an entire physical subsystem was absent.
