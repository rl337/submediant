# Experimental physical-description auto-modeler

## Ownership and scope

The request owns declared normalized geometry, frequency anchors and acoustic
priors. The offline Config-injected modeler owns beam compilation and calibration.
The portable sonic model owns concrete responses; its renderer uses existing
Submediant components. This first contract supports free-free undercut bars only.

## AMO-01 — Strict physical hypothesis

Requests MUST be bounded, versioned non-executable JSON with unknown-key and
duplicate-key rejection. Geometry MUST come from the request, carry explicit
fraction units and evidence classification, and remain separate from effective
acoustic coefficients. Unknown dimensions/materials MUST remain null. Unsupported
families, relations, dimensional scaling and derived frequencies MUST fail
explicitly. Declared fundamentals MUST NOT be described as dimensional predictions.
Prior compilation MUST require explicit excitation, amplitude and decay values.

## AMO-02 — Bounded calibration and evidence

References MUST have complete requested-pitch coverage, source/terms/processing
provenance and verified hashes. Decode size, channels, rate and frame count MUST
be bounded before allocation. Fitting MUST count actual residual/render calls,
including numerical-Jacobian work, and support cancellation. It MUST record starts,
convergence, bound contacts, baseline/fitted level, absolute/relative band and
temporal diagnostics. Non-improving or non-converged solutions MUST retain the
exact prior with explicit status. Failed runs MUST NOT have a completion marker.
Previously examined recordings and per-note calibration MUST remain in-sample;
two-second measurements MUST NOT validate longer generated tails.

## AMO-03 — Portable output

Compiled models MUST contain bounded concrete responses, declared runtime version,
evidence qualification and stable content identity. They MUST NOT contain source
recordings or depend on a corpus, FEM solve or optimization execution at playback.
The report MUST bind source/code/environment and model identity; a noncircular
completion envelope MUST bind model and report hashes. Reloading MUST reproduce
audio exactly, and unavailable pitches MUST fail rather than extrapolate silently.
Native equipment and VM promotion require separate integration validation.

## AMO-04 — Cross-pitch diagnostics and musical probes

Cross-pitch calibration MUST declare its training/prediction pitches, shared
geometry, measured frequency anchors, starts, actual-render budgets and selection
rule before fitting. Previously explored data MUST NOT become an independent
holdout by relabeling it. A register law MUST be bounded across its entire declared
range; constant-law embedding MUST preserve the constant response exactly.
Prediction results MUST NOT silently select new geometry or retune the law.
Unfitted-mode searches MUST retain missing, ambiguous and shared-peak matches,
and MUST NOT infer mode identity or falsification from an unobserved peak alone.

An opt-in sonic score renderer MUST use explicit musical notes, reject unsupported
gestures/pitches before DSP, preflight total preparation/placement work and preserve
complete natural tails on repeated strikes. It MUST limit attacks to two distinct
bars per frame independently of ringing count. Comparisons MUST use identical
score/velocity/master gain without normalization and check full-mix headroom.
Source measures, octave changes and authored endings MUST be documented.

## Acceptance

`tests/test_bar_auto_modeler.py`, the fresh-process runtime probe, and
`auto-modeler validate/compile/fit/render` through `scripts/instrument_study.py`.
Cross-pitch and performance anchors: `tests/test_register_bar_model.py`,
`tests/test_sonic_score.py`, `tests/test_marimba_validation.py`, and
`marimba-validation fit/evaluate/resonances/arrange/render`.
See [tool guide](../guides/auto-modeler.md) and
[equipment workflow](../../.cursor/skills/equipment-studio-development/SKILL.md).
