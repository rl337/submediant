# Frozen effective profiles to modal recipes

The bridge is an offline compiler and numerical transfer experiment. It does
not promote fitted coefficients to measured physical properties or change the
authored xylophone, expression policy, or existing instrument defaults.

## FMB-01: Evidence ownership

The study MUST verify the expected frozen document digest and every archived
source/protocol digest before executing the archived renderer in a separate
interpreter. It MUST retain all three candidates and their exact parameters.
It MUST NOT open corpus audio, refit, recompute held-out acoustic scores, or
modify the original experiment. Current compiler identities MUST remain
separate from archived experiment identities.

## FMB-02: Explicit lowering

The compiler MUST be constructor-injected through Config hooks and return typed
immutable recipes and lowering provenance. It MUST preserve tuning, beam-mode
indices, strike-position weights, gains, decay constants, mallet level/tilt and
the existing Nyquist fade/pruning. Unsupported gain/headroom MUST fail.

The existing-operations approximation MUST disclose contact-alpha quantization,
the finite low-pass horizon including the one-millisecond impulse buffer,
integer residual plateau, per-mode millisecond horizons, and gainMilli release
staircases applied after convolution. These MUST NOT be described as the original
normalized contact pulse or taper-before-convolution model.

Version 2 MUST use constant internal modal gain four and final `gainMilli=250`,
never a per-profile or per-note normalization. Scaled coefficients and every
intermediate mode/mix MUST remain representable and unclipped. Source-profile
identity MUST remain separate from compiler policy and executable recipe identity.
Parameter-value identity alone MUST NOT be described as complete evidence
identity; study reports MUST retain the frozen study digest and candidate name
alongside the parameter values.

## FMB-03: Independent comparison

Each case MUST compare the archived study renderer, a floating-point backend
approximation using emitted coefficients/horizons/envelope controls, and the
actual integer VM. Comparisons MUST preserve onset, gain and the 24 kHz clock;
only zero padding to complete supports is allowed. Full-tail waveform error,
level, pole/decay error and contact area/residual MUST be reported separately.
Near-silent error denominators MUST fail explicitly.

Eleven absolute and eleven relative band shares MUST use the existing 500 ms
feature protocol with one nominal tuned anchor shared by both synthetic signals.
This MUST be labeled synthetic transfer, not the original recording comparison.
Uncovered relative energy MUST remain visible. High-register pruning probes
without common ratio bandwidth MUST be separate from the core acceptance domain.

## FMB-04: Acceptance and reproducibility

Before measurement, freeze per-case engineering limits: relative waveform L2
at most 1%, peak absolute error at most 16 PCM units, absolute level difference
at most 0.1 dB, each band-bank L1 difference at most 0.5 percentage points,
per-mode pole difference at most 0.1 cent and relative T60 difference at most
0.1%. Every core case (MIDI 65–83, both mallets, all three candidates) MUST pass
for core acceptance. These limits MUST NOT imply perceptual equivalence.

Failed results MUST remain preserved. Algorithm revisions MUST have new
identities and reports; thresholds MUST NOT be loosened to accommodate results.
Integer recipes MUST be pinned and replayable through ordinary opt-in Studio
execution, with resource preflight and intermediate saturation checks. Existing
single, album and Log Cabin pins MUST remain unchanged. Generated evidence and
auditions MUST stay under ignored build paths.

## Acceptance anchors

- `tests/test_fitted_mallet_bridge.py`: ordinary replay, injection, preserved
  candidate relationships, pruning, immutable output and headroom rejection.
- `python3 scripts/instrument_study.py bridge compare`: archived synthetic oracle
  versus compiled effective profiles, without accessing reference recordings.
- `python3 scripts/instrument_study.py bridge check`: serialized sequence replay.

Workflow: [Wiggle conformance](../../.cursor/skills/wiggle-conformance/SKILL.md).
