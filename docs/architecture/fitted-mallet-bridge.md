# Play frozen mallet profiles through the recipe VM

The fitted-profile bridge compiles each of the three frozen mallet candidates
into ordinary pinned sequences for `studios/modal.studio.json`. It uses existing
operations only: impulse, low-pass contact approximation, parallel modal filters,
per-mode release envelopes, mix and a final fixed gain. The authored Log Cabin
voice and all existing instruments retain their parameters and behavior.

## Commands and artifacts

```sh
python3 scripts/instrument_study.py bridge compare
python3 scripts/instrument_study.py bridge check
python3 scripts/instrument_study.py check --pattern 'test_fitted*.py'
```

`compare` requires the retained local `build/mallet-transfer-v2` freeze and its
verified `frozen-source` archive. It needs no reference recordings, network,
optimizer or FFmpeg. It refuses to overwrite an existing comparison directory.
Use `check` to replay the already generated evidence. Missing research evidence
is an explicit error; the compiler and synthetic unit tests still work without it.

The output is `build/fitted-mallet-bridge-v2/`: `protocol.json`, `report.json`,
`profiles.json`, the archived-renderer synthetic waveforms in `oracle.npz`, and
126 independently pinned sequences under `sequences/`. Auditions pair hardrubber
then rosewood at MIDI 65, 72, 79 and 83, in fixed 1.5-second slots. Each candidate
has a VM WAV and an `.oracle.wav` companion, at their original model levels.
They are synthesized responses, not copies of dataset recordings.

For example, replay `sequences/empirical-tilt-72-hardrubber.json` with the ordinary
audio CLI and `--studio studios/modal.studio.json`. The embedded graph and WAV
digest are sufficient; playback does not need the fitted-model Python compiler.

The programmatic entry point is
`compile_fitted_hit(ResponseParameters(...), pitch, mallet)`, returning immutable
lowering provenance, typed `SongData`, PCM and WAV bytes. The lowering's
`source_profile_identity` hashes parameter values; it does not identify an
entire calibrated study. The comparison report additionally records the frozen
study digest and candidate identity, and `profiles.json` binds that digest to
all three parameter sets. Compiler identity remains separate. `FittedMalletBridgeConfig`
exposes compiler and recipe-renderer hooks; unsupported coefficients, resource
budgets and intermediate clipping fail before an accepted result is returned.

## What the comparison establishes

All **114 core cases** pass the predeclared numerical limits: three frozen
candidates, both mallets, MIDI 65–83. Worst-case values across that domain are:

- Full-support relative waveform L2 error: **0.684%**, limit 1%.
- Peak absolute difference: **2.62 PCM units**, limit 16.
- Level difference: **0.0238 dB**, limit 0.1 dB.
- Absolute-band share L1 difference: **0.229 percentage points**, limit 0.5.
- Note-relative-band share L1 difference: **0.259 percentage points**, limit 0.5.
- Pole-frequency error: **0.000064 cents**; relative T60 error below **0.000048%**.

Every comparison preserves onset, sample clock and model level. Waveform metrics
include full tails, padding the shorter signal with zeros. Spectral diagnostics
use the existing 500 ms, eleven-absolute-band and eleven-relative-band protocol,
with the same nominal tuned fundamental for both synthetic signals. This is not
the recorded-reference anchor or a new acoustic score. Coverage is reported.

Three paths separate sources of error: the verified archived renderer; a double-
precision approximation using emitted Q30 coefficients, contact alpha, horizons
and gainMilli envelope staircase; and actual integer VM execution. Their pairwise
differences distinguish structural approximation from execution quantization.

## Preserved failure and precision correction

Version 1 is retained under `build/fitted-mallet-bridge-v1`, including its report,
sequences and source archive. It passed 113 of 114 core cases. Empirical tilt at
MIDI 65 with rosewood had 1.0153% waveform error, mostly integer-boundary losses;
its structural approximation error was only 0.0643%.

Version 2 uses a **constant internal gain of four**, followed by `gainMilli=250`
after mixing. This reduces losses at intermediate PCM boundaries. It does not
change the VM state format, fit parameters, per-note normalization, or acceptance
limits. Scaled coefficients and all intermediate modal/mix outputs must remain
representable and unclipped; final attenuation never excuses clipping upstream.
The comparison is a numerical regression against a known oracle, not a new
predictive holdout.

## Limits that remain

Nine of twelve additional pruning probes at MIDI 96 and 108 pass the evaluated
waveform, level and pole/decay limits. Spectral gates are omitted for these
out-of-domain probes, so this is not full core-gate acceptance. All three
hardrubber profiles at MIDI 108 fail the 1% relative
L2 limit, at 1.315–1.380%; peak error is below 1.20 PCM units. Independently
truncating the ideal oracle to integer PCM gives 1.350–1.415% error there; nearest-
integer rounding gives 0.724–0.759%. This implicates the current truncation policy
at very low signal levels, not an unavoidable limit of every 16-bit renderer.
The failed probes remain failures, outside the validated core domain. The full
relative bank would exceed Nyquist at MIDI 108; it remains feasible at MIDI 96.
Absolute-Hz analysis is defined at both. The current stress report omits these
spectral checks by scope, rather than because all are technically unavailable.

The low-pass contact approximation is not the normalized finite pulse from the
study. Its quantized alpha and integer residual plateau change pulse area; the
report records both. Millisecond horizons and post-convolution release envelopes
also differ from the study's individually tapered finite kernels. Numerical
acceptance bounds these differences over the tested domain; it does not make the
two algorithms identical or establish perceptual equivalence.

The original acoustic result remains unchanged: empirical tilt's held-out mean
loss was about 0.422 versus contact pulse's 0.431 and level-only's 0.574. Unknown
geometry, strike force, capture conditions and dataset licensing qualifications
remain unresolved. The bridge transfers effective coefficients; it does not
identify measured mechanics or validate a generalized physical instrument model.

Contract: [FMB-01–04](../requirements/fitted-mallet-bridge.md).
