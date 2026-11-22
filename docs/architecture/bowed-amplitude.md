# Bow amplitude and sustained-note shaping

The sustained arco source originally rose in 26 ms, then stayed essentially at
one level until a short final fade. Velocity changed the scale of the whole note;
phrase pressure was insufficient to give each stroke its own volume shape.
An isolated 2.5-second note changed only +0.016 dB between its early and late windows.
That confirms the reported constant-fill behavior independently of tone color.

`BowAmplitudeShape` now owns 2–16 immutable ranged `AmplitudePoint` values.
Positions and levels span 0–1 with strict ordering/precision. These are relative
**amplitude multipliers**, not physical energy or Newtons. Shapes are owned by
`BowedInterpretationOptions`, with optional explicit `BowTechnique.amplitude`
data in the score. The injected performer compiles `ResolvedBowAmplitude` with
one absolute clock per explicit shared stroke. Pitch changes and crossings do
not restart it. One explicit shape governs the whole stroke, identical overrides
agree, and conflicting overrides fail. Parts/instrument instances resolve locally.

The waveform component receives numeric controls, interpolates only its current
block and applies the multiplier once to pitched sound and bow bite together.
Passive body/room state is not gated. Pizzicato retains its fitted decay. Source
phase, editorial scope and outgoing handoff controls retain their prior rules.
The initial authored fallback rises, settles and tapers; it is not a universal
cello law. Per-score curves can crescendo late, fade strongly or sustain. The
same isolated note now settles by 5.87 dB. Short and long strokes are both tested;
relative timing is intentional and explicit shapes can specify different timing.

## Original examples and verification

The original **Grain and Ember** cello étude and synthetic held-note probes
exercise amplitude shaping without a third-party performance dependency.
All presets, control curves and acceptance fixtures for this feature are
independently authored. Normal rendering and verification need no downloaded
recording or source-specific reconstruction tools.

From the repository root:

```sh
python -m submediant audio examples/performance/grain-and-ember.song.json build/bowed-amplitude/study.wav --studio studios/cello-room.equipment.json --binding examples/performance/grain-and-ember.binding.json --video build/bowed-amplitude/study.mp4 --fps 12
python scripts/check_bowed_amplitude.py
python scripts/check_cello_study.py --output-dir build/bowed-amplitude/video
```

The amplitude checker compares the original étude at unchanged gain with flat
and shaped controls, verifies the historical flat-waveform pin, and measures
isolated-note settling. The video checker verifies actual observations, rests,
body tails, complete decoded ALAC PCM, frame timing and audible AAC playback.
Generated media and verification reports remain under ignored build storage.

## Listening reference

[Nicholas Yee's Paint It Black cello performance](https://www.youtube.com/watch?v=sbgpF7gb9ds)
was a listening reference in the discussion that motivated this work. It is
acknowledged here only; the repository contains no reconstruction, derived
performance dataset, or verification dependency on that performance.

## Validation

All 296 tests pass, including 24 focused bowed tests. Review found no remaining
runtime issues. Added coverage includes strict shapes, part-local reused stroke
IDs, unequal-duration slurs/crossings sharing clocks, explicit/conflicting shapes,
short/long strokes, zero strength and unchanged pizzicato. Existing partition,
editorial-scope, modulation, passive-body and dependency-injection tests remain.

The explicit flat setting reproduces the complete previous Grain and Ember WAV
**byte for byte**, SHA-256
`739a4562336fc6dfe8cea14b7e5de48f4cb0c4931d8ef7440feaf0df7cc96304`.
The pre-change pin, source digests and environment are preserved in
`tests/fixtures/cello-amplitude-baseline.json`; the slow checker protects it.
Bowed factory/performer identities advance to v2. The original spectral-color
comparison uses an explicit flat probe to keep dynamics separate from that fit.

Contract: [BOW-05](../requirements/bowed-performance.md).


## Spectral energy composition

Use eleven analysis bands to inspect how energy is distributed over a composition,
independently of note volume. These are analysis bands, not synthesis controls.

```sh
.venv/bin/python scripts/analyze_band_shares.py song.wav --output-dir build/bands --display-hop .2
```

The input must be 24 kHz signed-16 PCM WAV. Convert other recordings explicitly:
`ffmpeg -i input.wav -ar 24000 -c:a pcm_s16le build/analysis.wav`.
Mono and stereo are supported; stereo channel powers are averaged without phase
cancellation. The JSON records eleven fractional shares per time bin, their
centers/supports, the effective display aggregation, and a power-weighted summary.
Multiply shares by 100 to display percentages. Silent/quiet display bins are null,
not zero-percent distributions. Quiet energy still contributes to the summary.

The default uses centered 2,048-sample Hann windows (85.3 ms) every 10 ms and
log-frequency triangular crossovers. Weights partition all FFT power from DC to
12 kHz after per-window mean removal. Endpoint bands have shoulders. Unequal band
widths mean the result is integrated energy, not spectral density. Register,
arrangement, and recording affect this distribution alongside timbre; comparisons
require the same analysis protocol. The summary is a window-energy estimate.

`check_bowed_amplitude.py` also writes these diagnostics for the original flat
and shaped composition. The analyzer streams bounded waveform chunks and bounds
retained feature records; it does not change synthesis or require reference media.

For pitch- and note-phase-controlled comparisons, use the
[register-matched spectral technique](register-matched-spectral-comparison.md).

For actual pitched/body/bite powers, coherent cross terms and control-response
probes, see [bowed layer balance](bowed-layer-balance.md).
