# Model-owned bowed pressure response

Pressure is evaluated inside bowed excitation, before body resonance. Previously
it multiplied tonal and contact excitation by the same `(pressure / .6)**.55`
factor. A constant pressure change therefore behaved like gain in a fresh linear
render. It was not a final mixer operation, but it could not independently change
attack, harmonic balance or the ratio of contact noise to tone.

`PressureBowedModel` now stores a typed `PressureResponse` alongside the frozen
contact model. One injected `PressureExcitation` evaluator serves its harmonic
and contact factories. The performance still supplies `BowTechnique.pressure`;
the instrument model determines its response. Existing packaged instruments are
not replaced by this experimental candidate.

## Model controls and equations

Let `p` be the existing pressure input clipped to .05–1, and
`r = p / reference_pressure`. Model JSON contains:

```json
{
  "reference_pressure": 0.6,
  "attack_seconds": 0.026,
  "attack_exponent": -0.5,
  "sustain_exponent_delta": 0.0,
  "color_slope": 4.0,
  "contact_exponent_delta": 1.0
}
```

This is the illustrative authored response, not measured bow-force calibration.
Each family owns its own values even when the initial hypotheses share numbers.
The effective laws are:

- Attack time `tau = attack_seconds * r**attack_exponent`; the independent attack
  envelope is `(-expm1(-note_age / tau))**2`.
- Additional sustain multiplier `r**sustain_exponent_delta`.
- Additional harmonic color `color_slope * log2(r)`, using the existing authored
  color units and final [-12,12] saturation.
- Additional contact multiplier `r**contact_exponent_delta`, independent of tone.

The legacy pressure factor remains included **exactly once**. Exponents named
`delta` add to that response; they are not replacement total exponents. The first
trial leaves sustain delta zero so overall sustain response is unchanged while
attack and texture can vary. Global output gain and authored amplitude remain
separate. Existing body resonance receives the resulting excitation and retains
its stored energy through note changes and releases.

The fully neutral response has attack time .026 and every slope/delta/exponent
zero. It follows the old numerical path explicitly. For the illustrative response,
pressure .6 also follows that exact path. A deliberately changed reference attack
time changes the sound even at reference pressure. Pizzicato bypasses this response.

Bounds are checked across the full clipped pressure range. Because these laws are
monotonic, endpoint validation bounds all supported values: effective attack time
3–250 ms, additional sustain multiplier .1–4 and contact multiplier 0–8. Color
delta is bounded separately, and actual harmonic color still saturates. Pressure
is normalized performance data, **not Newtons**. There is no bow-speed input or
nonlinear stick-slip solver in this candidate.

## Ownership, continuity and limitations

`PressureBowedConfig` selects the native studio factories; `PressureStudyConfig`
is the offline composition root. Both use constructor injection. Old source
implementations delegate through a small excitation-span hook without changing
their calculations. A contact-model factory that does not support this extension
rejects the new model instead of ignoring its parameters.

The outgoing contact snapshot freezes its attack/base contribution, including
any pressure-shaped attack. During handoff, the outgoing note's current editorial
pressure supplies sustain/contact multipliers once. The new note is evaluated
independently. Harmonic continuity interpolates coefficients that already contain
the pressure response; it does not apply that response again to stored values.

The attack law is an age-based envelope evaluated using current pressure. It does
not integrate physical contact state. Constant-pressure probes demonstrate
pressure-conditioned attack timing, not physical accuracy during rapid changes of
pressure. Editorial pressure tests verify calculation and partition behavior,
not perceptual realism of abrupt control changes.

## Run and tune the experiment

```sh
python3 scripts/instrument_study.py bowed-pressure run build/urmp-expression-v2 build/bowed-pressure-v1
python3 scripts/instrument_study.py bowed-pressure summary build/bowed-pressure-v1
python3 scripts/instrument_study.py bowed-pressure audit build/bowed-pressure-v1
python3 scripts/instrument_study.py check --pattern test_bowed_pressure.py
```

To test another response, copy `response.json`, edit its explicit values, then
pass `--response path/to/response.json` with a new output directory. The strict
parser rejects unknown fields, missing fields and invalid/nonfinite coefficients.
`models.json` contains complete serialized unparented candidates; playback does
not require the recordings or fitting machinery to execute.

The command freezes seeds, response, code and protocol before rendering. It builds
neutral, attack-only, color-only, contact-only and combined arms. A nonzero sustain
delta adds a separate sustain arm. Every arm plays pressures .3, .6 and .9 at one
fixed pitch per family. This is an implementation experiment, not sample fitting,
model promotion or evidence that pressure uniquely caused a recorded bite event.

## Completed initial experiment

`build/bowed-pressure-v1` contains 15 model snapshots and 45 complete renders.
All 45 matched independent 137-frame compiled-studio replay exactly. Every model
was serialized and reloaded before its probes; all 15 also passed a fresh-process
repeat-render check with file access and offline compilation blocked during playback.
The artifact/input audit passed.

In the combined illustrative response, pressures .3/.6/.9 produce attack times
36.77/26.00/21.23 ms and additional contact multipliers .5/1/1.5. Additional sustain
multipliers are all 1. Their color deltas are approximately -4/0/+2.34 authored
units. Raw RMS/peaks, tail peaks, gains, effective color and saturation flags are
retained per probe. Neutral settings preserve the former equal-level spectrum;
contact and color arms demonstrate independent changes to it.

`<family>/pressure-comparison.wav` plays low, reference and high pressure, each
**neutral response then combined response**. One constant gain per clip matches
sustained RMS to a common target, followed by one common montage headroom gain.
This isolates texture for listening; the full raw WAVs retain actual level changes
and four-second tails. The reference-pressure pair is intentionally identical.

For violin, the level-matched sustained energy share above 3 kHz changes from
about .00309 at low pressure to .00981 at high pressure in the combined arm.
The neutral arm stays around .00644 at every pressure. Contact-only changes leave
the tonal source exact. These findings establish control behavior, not a match to
human recordings. Use the [bite diagnostics](bow-bite-analysis.md) to evaluate
future coefficients against observed texture while retaining the identifiability
limits.

Seven focused tests cover neutral/reference/old-model and pizzicato parity,
contact-only isolation, attack/color behavior, amplitude/zero behavior, strict
serialization, response extrema, real Config substitution, frozen attack/live
handoff factors, interrupted slurs/crossings and exact block/native-studio replay.

The full repository run passed 733 tests with four skips. The final additional
frozen-attack/live-handoff assertion was then added and all seven focused pressure
tests passed together. No production code changed after the full-suite run or
frozen experiment. Existing instrument behavior remains unchanged.

## Listening follow-up: isolate contact and color

The first audition was reported as difficult to distinguish. Treat the preceding
pressure sweep as verified control wiring, not perceptual acceptance. The reusable
follow-up command is:

```sh
python3 scripts/instrument_study.py bowed-pressure audition build/bowed-pressure-v1 build/bowed-pressure-listening-v1
python3 scripts/instrument_study.py bowed-pressure audit build/bowed-pressure-listening-v1
```

It plays one longer six-note phrase with repeated attacks and a sustained note.
Each comparison is current sound followed by the named alternative, with the same
notes, pressure .9, one whole-phrase active-RMS matching gain per arm, and common
headroom. It retains the original pressure response, adds an explicitly exaggerated
fourfold contact-only test, and isolates a color-only response using slope8.
Models, raw full tails, diagnostics and source are frozen in a new output directory.
No response coefficients are fitted or selected from listening.

Across these three phrases, current contact RMS is about 32.54 dB below the tonal
source. The original combined pressure response brings it only to approximately
29.2–29.5 dB below tone. The fourfold contact test brings it to 20.50 dB below tone,
a 12.04 dB increase in the contact/tone ratio. This is a diagnostic of the existing
noise layer's audible contribution, not a calibrated model of physical bite.
Color-only output retains exact contact PCM; contact-only output retains exact
tonal PCM and multiplies contact PCM by exactly four. Independent 137-frame studio
replays are exact for all 12 renders, and full tails remain below the declared
1e-8 cutoff. Seven pressure tests still pass.

The three comparison files per family are `previous_pressure-comparison.wav`,
`contact_4x-comparison.wav`, and `color_only-comparison.wav`. Difference RMS is
reported as a signal measurement, not an audibility score. Determining whether the
noise texture resembles the recorded bow bite still requires listening; increasing
its strength alone does not establish the missing physical mechanism.
