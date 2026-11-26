# Bowed tremolo-copy audition

This experiment implements an additive copy requested after the Gaussian contact
candidate sounded like unrelated static. The original pitched string drive stays
intact. A copy at **20% amplitude** (80% reduction, approximately −14 dB) receives
fast tremolo and mixes back before body resonance. Existing contact noise is
unchanged. It does not duplicate the final recording or modulate stored body tails.

The opt-in model uses:

`output = original + original * 0.2 * gate * (0.5 + 0.5*cos(2*pi*rate*time))`

A complete peak/trough/peak cycle is one smooth pulse. At full gate the combined
source factor ranges from 1 to 1.2, averaging 1.1. The steady control adds
`original * 0.1 * gate`, matching that cycle mean. This is an authored amplitude
modulation hypothesis, not a solved contact impulse or recovered bow force.

The gate is the existing frozen reference-derived contact curve above neutral,
clipped to [0,1]. Five-ms smooth edges use the whole shared gesture, so slurred
notes do not restart the gate. Oscillator phase uses absolute frames; the pulse
acts on each string's currently combined pitched drive after coefficient morph.
Stored harmonic coefficients remain unmodulated. Pizzicato and neutral contact
bypass the addition. Ordinary instrument semantics and models remain unchanged.

Run through the existing command bootstrap:

```
python3 scripts/instrument_study.py bowed-pulse audition build/bowed-texture-v1 build/bowed-pulse-v1
python3 scripts/instrument_study.py bowed-pulse audit build/bowed-pulse-v1
```

Use a new output directory on subsequent runs. Source, input-parent hashes,
independent full model snapshots, frozen controls and raw audio are retained.
This first audition freezes three authored rates—60, 120 and 200 cycles/second—
plus the steady control for each of violin, viola and cello. No optimizer runs;
none of the twelve snapshots is selected or promoted automatically.

`FAMILY/comparison.wav` plays reference, original tagged model, 60 Hz, 120 Hz,
then 200 Hz on the same validation excerpts as the prior study.
`FAMILY/control-RATE.wav` plays original, mean-equivalent steady copy, tremolo copy.
Individual full-phrase and excerpt WAVs are also available. All arms use the same
inherited model gain and a common peak-headroom factor; there is no per-arm RMS
normalization. Raw full-prefix float files preserve native levels.

The shared timbre diagnostics and prior conditional texture objective are reported
for every arm. These excerpts have already been examined and use target-derived
performance controls, so the scores are descriptive, not unseen validation or
perceptual acceptance. Bow, rosin, pressure and recording chain remain unknown.
The URMP provenance/license qualifications are inherited unchanged.

Rate is bounded at 200 Hz, keeping the simple stationary carrier-plus-single-
sideband below Nyquist with the existing harmonic taper. A synthetic probe confirms
only the expected carrier and sidebands for 440 Hz and 11.6 kHz carriers at 200 Hz
modulation. Finite gates, piecewise control changes and pitch motion broaden the
spectrum; this is not a proof of alias-free playback. Shared upper-band diagnostics
remain available, and a future sharper/higher-rate mechanism would need a separate
alias assessment or oversampled path.

Tests check the exact additive formula, neutral and pizzicato invariance, unchanged
contact stems, shared slur/crossing clocks, block partitions, strict schema and
actual injected evaluator substitution. Each rendered candidate is compared with
native 137-frame studio playback and checked for finite output and negligible
terminal tail. `tests/runtime_bowed_pulse_probe.py` verifies fresh-process replay
of all twelve snapshots without corpus access or compilation.

## Registered gain/rate/curve grid

The next study, `build/bowed-pulse-grid-v1`, tests copy gains 0, .1, .2, .35 and .5;
rates 40, 80, 120, 160 and 200 Hz; and gate boosts 1, 3 and 6. Zero gain is counted
once, giving 61 unique candidates per family and 183 total. The shaped gate is
`B*g/(1+(B-1)*g)` before the shared gesture edge. It preserves zero and one while
raising intermediate values. The exact B=1 branch preserves old waveforms. Older
pulse JSON may omit `gate_boost`; loading supplies one. This does not promise old
canonical serialization/identity, and archived artifacts remain untouched.

Commands:

```
python3 scripts/instrument_study.py bowed-pulse-grid register build/bowed-texture-v1 build/bowed-pulse-grid-v1
python3 scripts/instrument_study.py bowed-pulse-grid fit build/bowed-pulse-grid-v1
python3 scripts/instrument_study.py bowed-pulse-grid evaluate build/bowed-pulse-grid-v1
python3 scripts/instrument_study.py bowed-pulse-grid audit build/bowed-pulse-grid-v1
```

The first minimum in fixed loop order wins ties. Selection uses only the registered
fitting notes and existing harmonic/low-bite guards. All family selections freeze
before retrospective validation. No validation reselection occurs. A gain-zero
selection would mean no added pulse; its rate/boost would be inactive.

For each rate/boost, native gain .5 minus baseline creates an affine full-graph
basis. Raw waveform and complex FFT contributions combine before power. Native
intermediate gains .2/.35 are checked at rate/boost 40/1, 120/3 and 200/6. Selected
waveforms and recomputed training objectives are checked separately; cache tolerance
is 2e-14 and objective tolerance 1e-9. Delivered audio uses fresh native rendering,
not subtraction/recombination. Each selected, previous and mean-control render
matches independent native137-frame studio playback exactly.

All three independent fits select the upper edges: .5 gain, 200 Hz, boost6.
Training losses baseline→selected are violin .835339→.807338, viola
.863595→.650859, cello .930240→.751423. Every registered training candidate passes
the declared guards. This is a best tested boundary point, not an established
optimum or a learned common bow law. Do not automatically extend rate beyond the
current sideband assumptions.

Separate-note losses baseline→selected are violin .818163→.759091 (7.22% lower),
viola .903907→.593499 (34.34% lower), cello .646993→.486514 (24.80% lower).
The corresponding steady-mean controls score .812006, .905914 and .636714, so the
periodic modulation supplies most of the combined-error reduction. All selected
validation guards pass. These are already examined recordings, with only10/7/4
validation notes and2.473/2.048/2.060 unique seconds respectively.

The tradeoff is material: harmonic-region error increases from .016780 to .030730
for violin, .014638 to .033191 for viola, and .004541 to .012343 for cello. All are
within the declared tolerance, but passing the guard does not mean unchanged
harmonic fidelity. Most total improvement is in broad-band balance; intermittency
improves only slightly. The pulse may compensate for frozen source/body deficiencies.
Do not describe this score as independent evidence of physically correct bite.

`scripts/bowed_pulse_grid_report.py report SOURCE NEW-REPORT` creates full fitting
heatmaps and listening sweeps without reselection. Mix sweeps keep selected rate/
boost and play original,10%,20%,35%,50%. Rate sweeps keep selected gain/boost and
play original,40,80,120,160,200Hz. Main selected comparisons play recording,
original,previous20% pulse,selected pulse. Common-gain audio remains primary;
explicitly named RMS-matched comparisons and a steady-mean control remain separate.
Source archives and completed manifests preserve the reports.

Full suite:755 tests passed, four skipped. Subsequent focused pulse/voicing tests:
12 passed. All27 serialized sweep snapshots replay in a fresh process without
corpus access or compilation. Selected native/cache waveform errors are below
4.4e-19. Existing instrument defaults are unchanged.

## Violin resonance diagnostic

The report-only `scripts/bowed_voicing_study.py analyze PARENT NEW-REPORT` command
compares sustained interiors using4096-frame Hann windows,1024-frame hops and50ms
note-edge margins. Published reference F0 and the model's actual bend/vibrato
trajectory define separate harmonic neighborhoods. Overlapping masks merge for
total coverage; individual ambiguous harmonic measurements are null. First16,
higher-harmonic-only and off-harmonic shares remain separate, all normalized to
80–8000Hz energy. Per-harmonic support counts are explicit. Absolute-frequency
bands support a source-versus-body investigation across changing notes.

`build/bowed-voicing-v1` contains18 eligible notes,96 overlapping windows and6.4
unique seconds; the notes are mainly MIDI72/76, not broad-register coverage.
The note-balanced fundamental share is38.31% in the reference versus57.74% in the
model. Harmonics3–7 are weaker in the model. The1.897–3.374kHz energy share is28.79%
versus13.03%; the deficit appears on16 of18 eligible notes. Off-harmonic energy is
1.91% versus0.25%, a1.66-percentage-point difference, not proof of another voice.
The clearest evidence is missing harmonic richness, with source and body causes
still confounded. Previous-note tails, modulation and recording conditions remain
possible contributors to residual energy.

The diagnostic exports actual pitched/body/contact stems and verifies their sum
against native output. Their active RMS values are .016385/.001290/.000518 after
the same output gain. These correlated stem amplitudes are not acoustic-energy
percentages. The current body feed low-passes at1kHz and its highest violin mode is
about1.92kHz after scale. Those are plausible constraints to test, not proof that
the body caused the missing upper-mid energy.

The next controlled experiment should vary source harmonic balance and body
response independently, retaining fixed pulse controls and per-recording models.
It should include a body-only, source-only and combined comparison, rather than
adding a second oscillator on the basis of a perceived second voice. The current
work adds diagnostics and pulse candidates; it does not replace the violin body.
