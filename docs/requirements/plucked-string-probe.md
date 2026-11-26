# Experimental ukulele string probe

The physical request owns authored open-string tuning, normalized pluck and
observation positions, and effective damping priors. The offline compiler owns
the ideal-string projection. A separate concrete model owns portable responses;
the renderer executes them with existing Submediant graph primitives.

## PLK-01 — Honest initial conditions

The first slice MUST model four declared open strings, triangular initial
displacement and zero initial velocity. Frequencies MUST be identified as damped
equal-tempered anchors, not predictions from measured dimensions. Unknown length,
tension and linear density MUST remain null. Pluck and observation coordinates
MUST be normalized fractions and MUST NOT imply microphone position. The result
MUST be labelled sonified displacement, not acoustic ukulele radiation. A graph
impulse MUST be described as selection of an initial-value response, not a
physical force impulse. Body coupling, bridge reaction, frets, string stiffness
and fitted velocity-dependent timbre are outside this initial contract.

## PLK-02 — Bounded independent execution

Requests and models MUST use strict bounded versioned JSON with duplicate and
unknown-key rejection. Signed modal coefficients, fixed output scale, damping,
Nyquist pruning, finite support and taper policy MUST remain explicit. No
per-response normalization is permitted. Model content, request, compiler and
actual renderer identities MUST be recorded. Reload MUST reproduce samples.
The effective damping law MUST bound its slope to 0–0.2 and identify T60 as
an exponential-envelope parameter, not a measured mixed-waveform decay.
Unavailable strings MUST fail; playback MUST NOT access a corpus or run a fit.

Config MUST own compiler, renderer and preparation options. Whole-inventory
kernel-frame and work limits MUST be checked before DSP; work estimates MUST NOT
be presented as allocator ceilings. Auditions MUST preflight duration and event
counts, use identical events/gain across conditions and preserve finite tails.
Offline arrays do not establish native block-execution readiness. This slice
MUST NOT alter existing string/mallet behavior or register a native ukulele.
The separate native force/body stage is governed by
[UKU-01–05](ukulele-equipment.md); it does not change this displacement probe.

## PLK-03 — Evidence and experiments

Tests MUST verify the initial triangular coefficients independently, release from
rest, harmonic ratios, observation/pluck nodes, symmetry, signed summation,
decay, pruning, strict interchange, bounded rejection and real injected overrides.
Position comparisons MUST distinguish equal peak displacement from equal energy.
Analysis MAY reuse eleven absolute bands and pitch-relative bands, but MUST
include coverage and measurement windows. It MUST NOT present exploratory
diagnostics as fitting validation. Physical measurements, dataset licensing and
the absence of reference recordings MUST remain explicit.

Acceptance: `tests/test_plucked_string_model.py` and
`python3 scripts/instrument_study.py ukulele validate/compile/audition`.
See [the guide](../guides/ukulele-string-probe.md) and
[equipment workflow](../../.cursor/skills/equipment-studio-development/SKILL.md).
